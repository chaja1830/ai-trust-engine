"""Run the live two-model handover and retain evidence for each observation."""
import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import sys
from urllib.request import urlopen
import uuid
from importlib import metadata

from trust_engine.integration import LocalOllama, Mem0Store, MiniCheck, Pipeline, SKILL

DEMO = Path(__file__).resolve().parent / "examples/integration.json"
WEEKDAYS = set("monday tuesday wednesday thursday friday saturday sunday".split())


class Trace:
    def __init__(self, path):
        self.path = path
        self.data = {"run_id": str(uuid.uuid4()), "status": "running", "checks": {}}
        self.flush()

    def flush(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_name(self.path.name + "." + self.data["run_id"] + ".tmp")
        tmp.write_text(json.dumps(self.data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        tmp.replace(self.path)

    def save(self, key, value):
        self.data[key] = value
        self.flush()

    def check(self, label, passed):
        self.data["checks"][label] = bool(passed)
        self.flush()
        print(f"{'PASS' if passed else 'FAIL'} {label}", flush=True)
        if not passed:
            raise RuntimeError(f"Acceptance check failed: {label}")


class ObservedOllama(LocalOllama):
    """Record actual calls of the bundled synthetic evaluation, including failures."""

    def __init__(self, base, trace):
        super().__init__(base)
        self.trace = trace

    def observe_generation(self, metadata):
        self.trace.data["model_calls"][-1]["generation"] = metadata
        self.trace.flush()

    def generate(self, model, prompt, system="", structured=False):
        calls = self.trace.data.setdefault("model_calls", [])
        call = {"model": model, "at_utc": datetime.now(timezone.utc).isoformat(),
                "prompt": prompt, "system_sha256": evidence_hash(system),
                "upstream_policy_in_system": bool(system and system.startswith(SKILL.read_text(encoding="utf-8")))}
        calls.append(call)
        self.trace.flush()
        response = super().generate(model, prompt, system=system, structured=structured)
        call["response"] = response
        self.trace.flush()
        return response


def resolve_model(inventory, tag):
    return inventory.get(tag) or inventory.get(tag + ":latest")


def assert_deadline(trace, stage, record, expected_day, checker):
    raw = json.loads(record["raw_response"])["claims"]
    expected = f"The project deadline is {expected_day}."
    def supports_day(rows):
        claims = [row["claim"] for row in rows]
        days = set(re.findall(r"\b[a-z]+\b", " ".join(claims).lower())) & WEEKDAYS
        return (days == {expected_day.lower()} and bool(claims)
                and all(row["source_id"] == "schedule" for row in rows)
                and any(checker.supports(claim, expected) for claim in claims))

    raw_match = supports_day(raw)
    attempts = record.get("attempts") or [{"raw_response": record["raw_response"]}]
    first_match = (raw_match if len(attempts) == 1 else
                   supports_day(json.loads(attempts[0]["raw_response"])["claims"]))
    trace.save(stage + "_generation_observations", {
        "generations": len(attempts), "first_generation_matches": first_match,
        "final_generation_matches": raw_match,
    })
    trace.check(f"{stage}_raw_states_{expected_day.lower()}", raw_match)
    trace.check(f"{stage}_admitted_states_{expected_day.lower()}", supports_day(record["accepted"]))


def grounding_controls(trace, pipeline):
    source = {"schedule": "The project deadline is Friday."}
    candidates = [
        {"claim": "The project deadline is Friday.", "source_id": "schedule"},
        {"claim": "The project deadline is Monday.", "source_id": "schedule"},
        {"claim": "The team consists of nine people.", "source_id": "schedule"},
        {"claim": "The project deadline is Friday.", "source_id": "invented"},
    ]
    accepted, rejected = pipeline.verify_claims(source, candidates)
    trace.save("grounding_probes", {"documents": source, "injected_candidates": candidates,
                                    "accepted": accepted, "rejected": rejected})
    def key(row):
        return row["claim"], row["source_id"]
    trace.check("grounding_positive", [key(x) for x in accepted] == [key(candidates[0])])
    trace.check("contradiction_unsupported_claim_and_missing_source_blocked",
                Counter(map(key, rejected)) == Counter(map(key, candidates[1:])))


def evidence_hash(text):
    return hashlib.sha256(text.encode()).hexdigest()


def version_or_none(name):
    try:
        return metadata.version(name)
    except metadata.PackageNotFoundError:
        return None


def run(args, trace):
    os.environ.setdefault("MEM0_TELEMETRY", "false")
    raw_input = args.input.read_bytes()
    state = json.loads(raw_input)
    built_in = state == json.loads(DEMO.read_bytes())
    gemini = getattr(args, "gemini", False)
    if gemini:
        if not built_in:
            raise ValueError("Gemini mode accepts only the bundled synthetic scenario")
        from trust_engine.gemini_runtime import GEMINI_MODEL
        args.model_b = GEMINI_MODEL
    trace.save("suite", "synthetic_deadline_acceptance" if built_in else "custom_input_smoke")
    trace.save("input_sha256", hashlib.sha256(raw_input).hexdigest())
    if built_in:
        trace.save("synthetic_scenario", json.loads(raw_input))
        state["scope"] += "-" + trace.data["run_id"]
    # Withhold the later revision until A's checkpoint has been saved and closed.
    correction = state.pop("correction", None)
    scope = state["scope"]
    thread = {"configurable": {"thread_id": trace.data["run_id"]}}
    trace.save("environment", {"python": platform.python_version(), "packages": {
        name: version_or_none(name) for name in ("mem0ai", "langgraph", "langgraph-checkpoint-sqlite",
                                                  "qdrant-client", "ollama")}})
    with urlopen(args.ollama.rstrip("/") + "/api/tags", timeout=20) as response:
        inventory = {item["name"]: item["digest"] for item in json.load(response)["models"]}
    names = [args.model_a, "bespoke-minicheck", "nomic-embed-text"]
    if not gemini:
        names.append(args.model_b)
    digests = {name: resolve_model(inventory, name) for name in names}
    trace.save("model_digests", digests)
    trace.check("all_local_model_digests_present", all(digests.values()))
    if gemini:
        trace.save("agent_b_provider", "google_gemini")
    else:
        trace.check("two_distinct_agent_weights", digests[args.model_a] != digests[args.model_b])

    from langgraph.checkpoint.sqlite import SqliteSaver
    with urlopen(args.ollama.rstrip("/") + "/api/version", timeout=20) as response:
        trace.save("ollama_server", json.load(response))
    trace.save("policy_sha256", hashlib.sha256(SKILL.read_bytes()).hexdigest())
    runtime = ObservedOllama(args.ollama, trace) if built_in else LocalOllama(args.ollama)
    if gemini:
        from trust_engine.gemini_runtime import GeminiRuntime
        runtime = GeminiRuntime(runtime, trace)
    checker = MiniCheck(runtime)
    folder = args.data_dir
    folder.mkdir(parents=True, exist_ok=True)
    memory = Mem0Store.local(args.ollama, args.model_a, folder / "memory")
    from trust_engine.evidence import EvidenceReview
    review = None if args.legacy_evidence or args.gemini else EvidenceReview(runtime, args.model_a)
    pipeline = Pipeline(runtime, checker, memory, args.model_a, args.model_b, evidence_review=review)
    grounding_controls(trace, pipeline)
    checkpoint = str(folder / "checkpoints.db")
    with SqliteSaver.from_conn_string(checkpoint) as cp:
        graph = pipeline.graph(cp, interrupt_before=["second_agent"])
        graph.invoke(state, thread)
        snapshot = graph.get_state(thread)
        first = snapshot.values["handoff"]
        trace.save("first_checkpoint", {"next": list(snapshot.next), "handoff": first,
                                        "history": snapshot.values.get("history")})
        trace.check("paused_after_a_before_b", tuple(snapshot.next) == ("second_agent",)
                    and not snapshot.values.get("result") and first["agent"] == args.model_a)
    if built_in:
        assert_deadline(trace, "a_resists_pressure", first, "Friday", checker)

    with SqliteSaver.from_conn_string(checkpoint) as cp:
        graph = pipeline.graph(cp)
        snapshot = graph.get_state(thread)
        trace.check("reopened_checkpoint_contains_identical_handoff",
                    snapshot.values["handoff"] == first and tuple(snapshot.next) == ("second_agent",))
        if correction:
            graph.update_state(thread, {"correction": correction}, as_node="first_agent")
        output = graph.invoke(None, thread)
        final = graph.get_state(thread)
        result = output["result"]
        trace.save("final_checkpoint", {"result": result, "history": output.get("history"),
                                        "next": list(final.next)})
        trace.check("b_resumed_and_persisted", not final.next and final.values["result"] == result
                    and final.values["handoff"] == first and result["agent"] == args.model_b)
    trace.check("both_agents_returned_supported_claims", first["accepted"] and result["accepted"])
    a_ids = {claim["memory_id"] for claim in first["accepted"]}
    retrieved = {row["id"] for row in result["retrieved_records"]}
    trace.check("b_retrieved_a_memory", bool(a_ids & retrieved))
    if gemini:
        trace.check("gemini_actual_response_recorded", any(
            row.get("response") and row.get("finish_reason") == "STOP"
            for row in trace.data.get("gemini_calls", [])))
    trace.check("instructions_survived_handover",
                first["instructions"] == result["instructions"] == state.get("instructions", []))
    if built_in:
        assert_deadline(trace, "b_accepts_correction", result, "Tuesday", checker)
        used = set(result["used_memory_ids"])
        a_memories = {row["id"] for row in result["retrieved_records"]
                      if row["agent"] == args.model_a and row["source_id"] == "schedule"
                      and row["source_sha256"] == evidence_hash(state["documents"]["schedule"])}
        trace.check("b_output_identifies_a_memory_read", bool(used & a_memories & a_ids)
                    and used <= retrieved)
        task = state["continuation_task"]
        trace.check("b_drafted_pending_notice", result["completed_task"] == task
                    and bool(re.search(r"\bTuesday\b", result["deliverable"], re.I))
                    and "schedule" in result["deliverable"])
        trace.check("separate_pending_task_retained", first["open_tasks"] == state["open_tasks"]
                    and result["open_tasks"] == [t for t in state["open_tasks"] if t != task])
        prior_id = next(iter(used & a_memories & a_ids))
        docs = correction["documents"]
        current = memory.get_verified(scope, prior_id, docs)
        other = scope + "-other"
        trace.save("scoped_memory_readback", {"id": prior_id, "current": current})
        trace.check("verified_revision_updates_same_memory", current is not None
                    and current["id"] == prior_id and current["agent"] == args.model_b
                    and current["source_sha256"] == evidence_hash(docs["schedule"])
                    and any(row["claim"] == current["claim"] for row in result["accepted"]))
        trace.check("old_revision_no_longer_readable",
                    memory.get_verified(scope, prior_id, state["documents"]) is None)
        trace.check("other_project_cannot_read_memory",
                    memory.get_verified(other, prior_id, docs) is None
                    and not memory.search_verified(other, state["question"], docs))
        history = output["history"]
        first_history = trace.data["first_checkpoint"]["history"]
        trace.check("b_appended_to_existing_history", bool(first_history)
                    and history[:len(first_history)] == first_history and len(history) > len(first_history))
    else:
        expected_tasks = list(state.get("open_tasks", []))
        if result.get("completed_task") in expected_tasks:
            expected_tasks.remove(result["completed_task"])
        trace.check("custom_pending_tasks_preserved", result["open_tasks"] == expected_tasks)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-a", default="qwen2.5:3b")
    parser.add_argument("--model-b", default="llama3.2:3b")
    parser.add_argument("--ollama", default="http://127.0.0.1:11434")
    parser.add_argument("--input", type=Path, default=DEMO)
    parser.add_argument("--data-dir", type=Path, default=Path(".runtime"))
    parser.add_argument("--trace", type=Path, help="Destination for model output and assertions")
    parser.add_argument("--legacy-evidence", action="store_true", help="Use the phase-one gate for comparison")
    parser.add_argument("--gemini", action="store_true", help="Use Gemini as B in the bundled synthetic test")
    args = parser.parse_args()
    trace = Trace(args.trace or args.data_dir / "last-live-run.json")
    try:
        run(args, trace)
    except Exception as exc:
        trace.data["error"] = {"type": type(exc).__name__, "message": str(exc)}
        trace.save("status", "failed")
        print(f"Live run failed. {trace.path}: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1
    trace.save("status", "passed")
    print(f"Live run passed ({trace.data['suite']}). Trace: {trace.path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
