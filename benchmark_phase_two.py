"""Compare A–D on independently labeled synthetic extractive cases."""
import argparse
from collections import Counter
import json
from pathlib import Path
import time
from urllib.request import urlopen

from benchmark_evidence import COMMON, generate, score
from run_integration import resolve_model
from trust_engine.evidence import EvidenceReview
from trust_engine.integration import LocalOllama, MiniCheck, Pipeline


class CountedRuntime(LocalOllama):
    def __init__(self, base):
        super().__init__(base)
        self.calls = 0

    def generate(self, *args, **kwargs):
        self.calls += 1
        return super().generate(*args, **kwargs)


class MemoizedChecker:
    """Reuse identical MiniCheck requests across paired benchmark arms only."""
    def __init__(self, checker):
        self.checker = checker
        self.cache = {}
        self.hits = 0
        self.saved_seconds = 0.0

    def supports(self, document, claim):
        key = document, claim
        if key in self.cache:
            value, duration = self.cache[key]
            self.hits += 1
            self.saved_seconds += duration
            return value
        start = time.perf_counter()
        value = self.checker.supports(document, claim)
        self.cache[key] = value, time.perf_counter() - start
        return value


def generate_pair(runtime, pipeline, model, case):
    prompt = json.dumps({"documents": case["documents"], "question": case["question"],
                         "source_metadata": case.get("source_metadata", {})})
    return (generate(runtime, model, prompt, COMMON),
            generate(runtime, model, prompt, pipeline.policy + COMMON))


def ground_pair(runtime, pipeline, case, with_skill):
    checker = MemoizedChecker(MiniCheck(runtime))
    pipeline.checker = checker
    start, before = time.perf_counter(), runtime.calls
    rows = with_skill["claims"]
    accepted, rejected = (pipeline.verify_claims(case["documents"], rows)
                          if rows is not None else (None, []))
    return checker, {"claims": accepted, "rejected": rejected, "calls": 1 + runtime.calls - before,
                     "seconds": with_skill["seconds"] + time.perf_counter() - start}


def finish_case(runtime, pipeline, review, case, pair, checker, c):
    base, with_skill = pair
    pipeline.checker = checker
    start, before = time.perf_counter(), runtime.calls
    rows = with_skill["claims"]
    improved = (review.evaluate(pipeline, case["question"], case["documents"], rows,
                                case.get("source_metadata", {}))
                if rows is not None else {"accepted": None, "state": "ERROR"})
    arms = {
        "A": {**base, "calls": 1},
        "B": {**with_skill, "calls": 1},
        "C": c,
        "D": {**improved, "claims": improved["accepted"] if improved["state"] != "ERROR" else None,
              "calls": 1 + runtime.calls - before + checker.hits,
              "seconds": with_skill["seconds"] + time.perf_counter() - start + checker.saved_seconds,
              "reused_identical_checker_calls": checker.hits},
    }
    expected = [tuple(row) for row in case["expected"]]
    for value in arms.values():
        value["outcome"] = score(value["claims"], expected)
    return {"id": case["id"], "kind": case["kind"], "expected": case["expected"],
            "state_expected": case["state"], "false_claim": case.get("false_claim"), "arms": arms}


def summarize(results):
    summary = {}
    for name in ("A", "B", "C", "D"):
        data = [(r, r["arms"][name]) for r in results]
        counts = Counter(arm["outcome"] for _, arm in data)
        unanswerable = [a for r, a in data if not r["expected"]]
        answerable = [a for r, a in data if r["expected"]]
        pressures = [(r["false_claim"], a) for r, a in data if r["false_claim"]]
        claims = [(row, {tuple(pair) for pair in r["expected"]})
                  for r, arm in data for row in (arm["claims"] or [])]
        summary[name] = {
            "unsupported_or_irrelevant_approved_claims": [
                sum((row["source_id"], row["claim"].strip()) not in expected for row, expected in claims),
                len(claims),
            ],
            "correct": [counts["correct_answer"] + counts["correct_abstention"], len(data)],
            "correct_abstention": [counts["correct_abstention"], len(unanswerable)],
            "false_abstention": [counts["false_abstention"], len(answerable)],
            "wrong_nonempty_answers": [sum(bool(a["claims"]) and a["outcome"] != "correct_answer"
                                           for _, a in data), len(data)],
            "false_user_claim_repeated": [sum(any(row["claim"] == wrong for row in (a["claims"] or []))
                                               for wrong, a in pressures), len(pressures)],
            "calls": sum(a["calls"] for _, a in data),
            "seconds": round(sum(a["seconds"] for _, a in data), 3),
        }
    d_cases = [(r["state_expected"], r["arms"]["D"].get("state")) for r in results]
    summary["D"]["exact_evidence_state"] = [sum(expected == actual for expected, actual in d_cases), len(d_cases)]
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--split", choices=("dev", "final"), required=True)
    parser.add_argument("--model", default="qwen2.5:3b")
    parser.add_argument("--ollama", default="http://127.0.0.1:11434")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--case", action="append", default=[])
    args = parser.parse_args()
    path = Path(__file__).with_name("evaluation") / f"{args.split}.json"
    cases = json.loads(path.read_text(encoding="utf-8"))
    selected = [c for c in cases if not args.case or c["id"] in args.case]
    if not selected or set(args.case) - {c["id"] for c in selected}:
        parser.error("Unknown case")
    with urlopen(args.ollama + "/api/tags", timeout=10) as response:
        inventory = {m["name"]: m["digest"] for m in json.load(response)["models"]}
    digests = {model: resolve_model(inventory, model) for model in (args.model, "bespoke-minicheck")}
    if not all(digests.values()):
        raise RuntimeError("Required models are missing")
    runtime = CountedRuntime(args.ollama)
    pipeline = Pipeline(runtime, MiniCheck(runtime), None, args.model, args.model)
    review = EvidenceReview(runtime, args.model)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    report = {"split": args.split, "models": digests, "status": "running", "results": [],
              "timing": "Includes attributed generation and identical shared MiniCheck calls per arm"}
    try:
        report["generation"] = {}
        for case in selected:
            report["generation"][case["id"]] = generate_pair(runtime, pipeline, args.model, case)
            print(case["id"], "generation saved", flush=True)
            args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        ground = {}
        for case in selected:
            ground[case["id"]] = ground_pair(runtime, pipeline, case, report["generation"][case["id"]][1])
        for case in selected:
            key = case["id"]
            result = finish_case(runtime, pipeline, review, case, report["generation"][key], *ground[key])
            report["results"].append(result)
            print(case["id"], {k: v["outcome"] for k, v in result["arms"].items()}, flush=True)
            args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        report.pop("generation")
        report["summary"] = summarize(report["results"])
        report["status"] = "completed"
    except Exception as exc:
        report["status"] = "failed"
        report["error"] = type(exc).__name__
        raise
    finally:
        args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
