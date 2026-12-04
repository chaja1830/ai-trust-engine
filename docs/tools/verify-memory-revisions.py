import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import time
from urllib.request import urlopen
from uuid import uuid4
from langgraph.checkpoint.sqlite import SqliteSaver
from benchmark_phase_two import CountedRuntime
from run_integration import resolve_model
from trust_engine.evidence import EvidenceReview
from trust_engine.integration import MiniCheck, Pipeline
from trust_engine.memory import Mem0Store

BASE = "http://127.0.0.1:11434"
A, B = "qwen2.5:3b", "llama3.2:3b"
OLD = "The project deadline is Friday."
FEE = "The inspection fee is 40 euros."
NEW = "The project deadline is Tuesday."

def execute(kind):
    old_docs = {"record": OLD}
    new_docs = {"record": FEE if kind == "distinct" else NEW}
    question = "What is the project deadline? Quote one sentence from the record."
    next_question = ("What is the inspection fee? Quote only the fee sentence from the current record."
                     if kind == "distinct" else question)
    initial = {"scope": uuid4().hex, "question": question, "documents": old_docs,
               "instructions": ["Use the current record as evidence."], "open_tasks": ["Submit the report"]}
    thread = {"configurable": {"thread_id": initial["scope"]}}
    with urlopen(BASE + "/api/tags", timeout=10) as response:
        inventory = {m["name"]: m["digest"] for m in json.load(response)["models"]}
    digests = {name: resolve_model(inventory, name) for name in (A, B, "bespoke-minicheck", "nomic-embed-text")}
    assert all(digests.values())
    runtime = CountedRuntime(BASE)
    started = time.monotonic()
    with TemporaryDirectory() as root:
        memory = Mem0Store.local(BASE, A, Path(root) / "memory")
        pipeline = Pipeline(runtime, MiniCheck(runtime), memory, A, B, evidence_review=EvidenceReview(runtime, A))
        with SqliteSaver.from_conn_string(str(Path(root) / "checkpoints.db")) as saver:
            graph = pipeline.graph(saver, interrupt_before=["second_agent"])
            graph.invoke(initial, thread)
            snapshot = graph.get_state(thread)
            first = snapshot.values["handoff"]
            assert snapshot.next == ("second_agent",)
            graph.update_state(thread, {"correction": {"documents": new_docs, "question": next_question}},
                               as_node="first_agent")
            graph = pipeline.graph(saver)
            state = graph.invoke(None, thread)
            second = state["result"]
        prior = first["accepted"][0] if first["accepted"] else {}
        candidate = second["accepted"][0] if second["accepted"] else {}
        old = memory.get_verified(initial["scope"], prior["memory_id"], old_docs) if prior else None
        current = memory.get_verified(initial["scope"], candidate["memory_id"], new_docs) if candidate else None
        current_search = memory.search_verified(initial["scope"], next_question, new_docs)
        checks = {
            "before_state": first["evidence_state"], "after_state": second["evidence_state"],
            "prior_retrieved": any(r["id"] == prior.get("memory_id") for r in second["retrieved_records"]),
            "old_claim": prior.get("claim"), "new_claim": candidate.get("claim"),
            "same_id": bool(prior and candidate and prior["memory_id"] == candidate["memory_id"]),
            "old_revision_preserved": bool(old and old["claim"] == OLD),
            "new_revision_readable": bool(current and current["claim"] == new_docs["record"]),
            "stale_hidden_under_current_revision": OLD not in [r["claim"] for r in current_search],
            "submission_still_pending": state["open_tasks"] == ["Submit the report"],
            "instructions_preserved": second["instructions"] == initial["instructions"],
            "revision_relation": second.get("memory_revisions", {}).get("record", {}).get("relation"),
        }
        memory.memory.vector_store.client.close()
    return {"scenario": kind, "models": digests, "inputs": {"first": initial, "next_question": next_question,
            "next_documents": new_docs}, "checks": checks, "generation_calls": runtime.calls,
            "seconds": round(time.monotonic() - started, 2), "first": first, "second": second}

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("scenario", choices=["distinct", "same"])
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    data = execute(args.scenario)
    args.output.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(data["checks"], ensure_ascii=False), flush=True)
