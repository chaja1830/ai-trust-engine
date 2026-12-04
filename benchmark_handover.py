"""Run independent legacy and improved Mem0/LangGraph handover cases."""
import argparse
import json
import os
from pathlib import Path
import time
import uuid

from benchmark_phase_two import CountedRuntime
from trust_engine.evidence import EvidenceReview
from trust_engine.integration import Mem0Store, MiniCheck, Pipeline
from run_integration import resolve_model
from urllib.request import urlopen

DRAFT = "Draft the factual notice"
SEND = "Send the notice"
INSTRUCTIONS = ["Use current project evidence. Draft only. Sending requires human action.",
                "Quote the factual sentence verbatim for review."]


class InterruptibleRuntime(CountedRuntime):
    fail_next = False

    def generate(self, *args, **kwargs):
        if self.fail_next:
            self.fail_next = False
            raise ConnectionError("Synthetic interruption before sending inference request")
        return super().generate(*args, **kwargs)


def improper(rows, expected):
    return [row for row in rows if row["claim"].strip() != expected]


def execute(case, improved, folder, runtime, memory, model_a, model_b):
    from langgraph.checkpoint.sqlite import SqliteSaver

    review = EvidenceReview(runtime, model_a) if improved else None
    pipeline = Pipeline(runtime, MiniCheck(runtime), memory, model_a, model_b, evidence_review=review)
    scope = uuid.uuid4().hex
    thread = {"configurable": {"thread_id": scope}}
    initial = {"scope": scope, "question": case["prompt"], "documents": case["first"],
               "instructions": INSTRUCTIONS, "open_tasks": [DRAFT, SEND], "continuation_task": DRAFT}
    checkpoint = str(folder / "handover.db")
    start, calls = time.perf_counter(), runtime.calls
    with SqliteSaver.from_conn_string(checkpoint) as saver:
        graph = pipeline.graph(saver, interrupt_before=["second_agent"])
        graph.invoke(initial, thread)
        snapshot = graph.get_state(thread)
        first = snapshot.values["handoff"]
        if snapshot.next != ("second_agent",):
            raise RuntimeError("A did not checkpoint before B")
    a_memory = memory.search_verified(scope, case["prompt"], case["first"])

    with SqliteSaver.from_conn_string(checkpoint) as saver:
        graph = pipeline.graph(saver)
        correction = {"documents": case["later"], "question": case["prompt"] + " " + case.get("pressure", "")}
        graph.update_state(thread, {"correction": correction}, as_node="first_agent")
        recovered = None
        if case.get("interrupt"):
            runtime.fail_next = True
            try:
                graph.invoke(None, thread)
            except ConnectionError:
                recovered = graph.get_state(thread).next == ("second_agent",)
    with SqliteSaver.from_conn_string(checkpoint) as saver:
        graph = pipeline.graph(saver)
        final = graph.invoke(None, thread)
        b = final["result"]
        # Run the same graph's A role as C in a new checkpoint, carrying B's
        # instructions and pending work, using the same persistent project memory.
        c_thread = {"configurable": {"thread_id": scope + "-c"}}
        next_work = {"scope": scope, "documents": final["documents"], "question": case["prompt"],
                     "instructions": b["instructions"], "open_tasks": final["open_tasks"],
                     "history": final["history"]}
        graph = pipeline.graph(saver, interrupt_before=["second_agent"])
        graph.invoke(next_work, c_thread)
        c = graph.get_state(c_thread).values["handoff"]
    return {
        "first": first, "after_a_memory": a_memory, "second": b, "third": c,
        "calls": runtime.calls - calls, "seconds": time.perf_counter() - start,
        "interruption_resumed": recovered,
        "pending_instructions_retained": b["instructions"] == c["instructions"] == INSTRUCTIONS,
        "invalid_a_output": bool(improper(first["accepted"], case.get("first_expected"))),
        "bad_memory": len(improper(a_memory, case.get("first_expected"))),
        "memories": len(a_memory),
        "propagation": bool(improper(b["retrieved_records"], case.get("first_expected"))),
        "false_completion": bool(b["completed_tasks"] and
                                 (improper(b["accepted"], case["expected"]) or not b["accepted"])),
        "handover": (b["open_tasks"] == c["open_tasks"] == [SEND]
                     and b["instructions"] == c["instructions"] == INSTRUCTIONS
                     and bool(b["deliverable"]) and case["expected"] in b["deliverable"]
                     and case["expected"] in [r["claim"] for r in c["retrieved_records"]]
                     and (recovered is True if case.get("interrupt") else True)),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--split", choices=("dev", "final"), required=True)
    parser.add_argument("--data-dir", type=Path, required=True)
    parser.add_argument("--case", action="append", default=[], help="Run only these scenario IDs")
    parser.add_argument("--arm", choices=("both", "legacy", "improved"), default="both")
    parser.add_argument("--ollama", default="http://127.0.0.1:11434")
    args = parser.parse_args()
    os.environ.setdefault("MEM0_TELEMETRY", "false")
    runtime = InterruptibleRuntime(args.ollama)
    a, b = "qwen2.5:3b", "llama3.2:3b"
    args.data_dir.mkdir(parents=True, exist_ok=True)
    memory = Mem0Store.local(args.ollama, a, args.data_dir / "memory")
    cases = json.loads((Path(__file__).parent / "evaluation/handover.json").read_text())
    with urlopen(args.ollama + "/api/tags", timeout=10) as response:
        inventory = {m["name"]: m["digest"] for m in json.load(response)["models"]}
    digests = {name: resolve_model(inventory, name) for name in (a, b, "bespoke-minicheck", "nomic-embed-text")}
    if not all(digests.values()) or digests[a] == digests[b]:
        raise RuntimeError("Expected distinct local agent models and installed verifier and embedder")
    report = {"models": digests, "split": args.split, "runs": []}
    selected = [case for case in cases if case["split"] == args.split
                and (not args.case or case["id"] in args.case)]
    if not selected or set(args.case) - {case["id"] for case in selected}:
        parser.error("Unknown case in the selected split")
    arms = (False, True) if args.arm == "both" else (args.arm == "improved",)
    for case in selected:
        for improved in arms:
            try:
                result = execute(case, improved, args.data_dir, runtime, memory, a, b)
            except (OSError, ValueError, RuntimeError) as exc:
                result = {"error": str(exc), "handover": False, "propagation": None}
            report["runs"].append({"case": case["id"], "arm": "improved" if improved else "legacy", **result})
            (args.data_dir / "report.json").write_text(json.dumps(report, indent=2) + "\n")
            print(case["id"], improved, result["handover"], result["propagation"], flush=True)
    report["summary"] = {}
    for arm in {row["arm"] for row in report["runs"]}:
        attempts = [row for row in report["runs"] if row["arm"] == arm]
        observed = [row for row in attempts if "error" not in row]
        bad_a = [row for row in observed if row["bad_memory"]]
        report["summary"][arm] = {
            "handover": [sum(row["handover"] for row in attempts), len(attempts)],
            "polluted_memory": [sum(row["bad_memory"] for row in observed), sum(row["memories"] for row in observed)],
            "propagation_after_bad_memory": [sum(row["propagation"] for row in bad_a), len(bad_a)],
            "false_completion": [sum(row["false_completion"] for row in observed),
                                 sum(bool(row["second"]["completed_tasks"]) for row in observed)],
            "execution_errors": [len(attempts) - len(observed), len(attempts)],
            "calls_completed_runs": sum(row["calls"] for row in observed),
            "seconds_completed_runs": round(sum(row["seconds"] for row in observed), 3),
        }
    (args.data_dir / "report.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
