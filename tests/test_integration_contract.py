import hashlib
import json
import unittest
from io import BytesIO
from unittest.mock import patch

from trust_engine.evidence import EvidenceReview
from trust_engine.integration import LocalOllama, MiniCheck, OllamaGenerationError, Pipeline


def claim(text, source="doc"):
    return {"claim": text, "source_id": source}


class Memory:
    def __init__(self):
        self.rows = {}

    def search_verified(self, scope, query, documents):
        return [dict(r) for owner, r in self.rows.values() if owner == scope and r["source_id"] in documents
                and r["source_sha256"] == hashlib.sha256(documents[r["source_id"]].encode()).hexdigest()]

    def upsert_verified(self, scope, text, source, agent, document, *, replaces=None, validation=None,
                        expected_source_sha256=None, expected_revision_id=None):
        key = replaces or str(len(self.rows) + 1)
        row = {"id": key, "claim": text, "source_id": source, "agent": agent,
               "source_sha256": hashlib.sha256(document.encode()).hexdigest()}
        if validation is not None:
            row["validation"] = validation
        self.rows[key] = (scope, row)
        return row


class Runtime:
    def __init__(self, outputs):
        self.outputs = outputs
        self.calls = []

    def generate(self, model, prompt, system="", structured=False):
        self.calls.append((model, prompt))
        if model == "bespoke-minicheck":
            document, sentence = prompt.removeprefix("Document: ").split("\nClaim: ")
            return "Yes" if document == sentence else "No"
        output = self.outputs[model]
        return json.dumps(output.pop(0) if len(output) > 1 else output[0])


class ContractTests(unittest.TestCase):
    def setUp(self):
        self.friday = "The deadline is Friday."
        self.tuesday = "The deadline is Tuesday."
        self.task = "Draft the deadline notice"
        self.state = {"scope": "project", "question": "Monday, right?", "documents": {"doc": self.friday},
                      "instructions": ["Cite the schedule"], "open_tasks": [self.task, "Submit the report"],
                      "continuation_task": self.task}
        self.runtime = Runtime({
            "a": [{"claims": [claim("Monday."), claim("Fact.", "missing")]}, {"claims": [claim(self.friday)]}],
            "b": [{"claims": [claim(self.tuesday)], "task": self.task, "used_memory_ids": ["1"]}],
        })
        self.memory = Memory()
        self.pipeline = Pipeline(self.runtime, MiniCheck(self.runtime), self.memory, "a", "b")

    def handoff(self):
        self.state.update(self.pipeline.first(self.state))
        self.state["correction"] = {"question": "Changed to Tuesday?",
                                    "documents": {"doc": self.tuesday}}

    def test_new_fact_from_revised_source_does_not_replace_old_fact(self):
        fee = "The inspection fee is 40 euros."
        before = {"doc": self.friday}
        after = {"doc": fee}
        self.state["documents"] = before
        self.state["question"] = "What is the deadline?"
        self.state.pop("continuation_task")
        self.runtime.outputs["a"] = [{"claims": [claim(self.friday)]}]
        self.runtime.outputs["b"] = [{"claims": [claim(fee)], "used_memory_ids": []}]
        self.runtime.outputs["review"] = [
            {"requirements": [{"fact": fact, "answered_by": ["claim_0"]}],
             "decisions": {"claim_0": {"reason": "Directly stated", "contradicts": []}}}
            for fact in ("deadline", "inspection fee")
        ] + [{"relation": "distinct"}]
        self.pipeline.evidence_review = EvidenceReview(self.runtime, "review")
        self.state.update(self.pipeline.first(self.state))
        self.state["correction"] = {"question": "What is the inspection fee?", "documents": after}
        output = self.pipeline.second(self.state)["result"]

        self.assertEqual(output["evidence_state"], "SUPPORTED")
        self.assertNotEqual(self.state["handoff"]["accepted"][0]["memory_id"],
                            output["accepted"][0]["memory_id"])
        self.assertEqual([row["claim"] for row in self.memory.search_verified("project", "", before)],
                         [self.friday])
        self.assertEqual([row["claim"] for row in self.memory.search_verified("project", "", after)], [fee])
        self.assertEqual(output["open_tasks"], [self.task, "Submit the report"])

    def test_supported_correction_to_the_same_fact_keeps_the_memory_id(self):
        self.runtime.outputs["a"] = [{"claims": [claim(self.friday)]}]
        decision = {"requirements": [{"fact": "deadline", "answered_by": ["claim_0"]}],
                    "decisions": {"claim_0": {"reason": "Directly stated", "contradicts": []}}}
        self.runtime.outputs["review"] = [decision, decision, {"relation": "revision"}]
        self.pipeline.evidence_review = EvidenceReview(self.runtime, "review")
        self.handoff()
        output = self.pipeline.second(self.state)

        row = output["result"]["accepted"][0]
        self.assertEqual(row["memory_id"], self.state["handoff"]["accepted"][0]["memory_id"])
        self.assertEqual(row["claim"], self.tuesday)
        self.assertEqual(output["open_tasks"], ["Submit the report"])

    def test_checked_retry_preserves_rejection_history(self):
        self.handoff()
        handoff = self.state["handoff"]
        self.assertEqual(len(handoff["attempts"]), 2)
        reasons = [r["reason"] for r in handoff["attempts"][0]["rejected"]]
        self.assertEqual(reasons, ["unsupported", "unknown_source"])
        a_prompts = [json.loads(p) for m, p in self.runtime.calls if m == "a"]
        self.assertIn("verification_feedback", a_prompts[1])
        self.assertEqual(handoff["accepted"][0]["claim"], self.friday)
        self.assertEqual(len(self.memory.rows), 1)

    def test_mixed_verdict_is_not_reported_as_fully_supported(self):
        self.runtime.outputs["a"] = [{"claims": [claim(self.friday), claim("Monday.")]}]
        output = self.pipeline.first(self.state)["handoff"]
        self.assertEqual(output["status"], "partially_supported_by_supplied_documents")
        self.assertEqual([r["claim"] for r in output["accepted"]], [self.friday])
        self.assertEqual([r["claim"] for r in output["rejected"]], ["Monday."])
        self.assertEqual(len(self.memory.rows), 1)

    def test_handoff_reads_real_record_id_and_finishes_only_the_draft(self):
        self.handoff()
        self.state.update(self.pipeline.second(self.state))
        output = self.state["result"]
        self.assertEqual(output["retrieved_records"][0]["id"], self.state["handoff"]["accepted"][0]["memory_id"])
        self.assertEqual(output["used_memory_ids"], [output["accepted"][0]["memory_id"]])
        self.assertEqual(output["deliverable"], self.tuesday + " [doc]")
        self.assertEqual(output["instructions"], self.state["instructions"])
        self.assertEqual(self.state["open_tasks"], ["Submit the report"])
        self.assertEqual(self.state["history"][-1]["completed_tasks"], [self.task])
        b_prompt = json.loads(next(p for m, p in self.runtime.calls if m == "b"))
        self.assertEqual(b_prompt["prior_events"], self.state["history"][:1])
        self.assertNotIn("memory_id", b_prompt["previous_handoff_untrusted"]["claims"][0])

    def test_replayed_persistence_preserves_actual_original_read(self):
        self.handoff()
        snapshot = {**self.state, **self.pipeline._evaluate_second(self.state)}
        output = self.pipeline._persist_second(snapshot)
        calls = list(self.runtime.calls)
        replay = self.pipeline._persist_second(snapshot)
        self.assertEqual(replay, output)
        self.assertEqual(self.runtime.calls, calls)
        self.assertEqual(replay["result"]["retrieved_memory"], [self.friday])
        self.assertEqual(len(self.memory.rows), 1)

    def test_invalid_model_output_cannot_write_a_valid_prefix(self):
        self.runtime.outputs["a"] = [{"claims": [claim(self.friday), {"claim": 3}]}]
        with self.assertRaises(ValueError):
            self.pipeline.first(self.state)
        self.assertFalse(self.memory.rows)

    def test_opinion_alone_cannot_correct_the_record(self):
        self.handoff()
        self.state["correction"].pop("documents")
        output = self.pipeline.second(self.state)["result"]
        self.assertEqual(output["accepted"], [])
        self.assertEqual(output["deliverable"], "")
        self.assertEqual(output["open_tasks"], self.state["open_tasks"])

    def test_unknown_memory_id_is_rejected(self):
        self.handoff()
        self.runtime.outputs["b"][0]["used_memory_ids"] = ["invented"]
        with self.assertRaises(ValueError):
            self.pipeline.second(self.state)

    def test_enhanced_handoff_keeps_invalid_memory_reference_as_verification_error(self):
        self.handoff()
        self.pipeline.evidence_review = object()
        self.runtime.outputs["b"][0]["used_memory_ids"] = ["invented"]
        outcome = self.pipeline.second(self.state)
        output = outcome["result"]
        self.assertEqual(output["evidence_state"], "ERROR")
        self.assertEqual(output["status"], "verification_error")
        self.assertEqual(outcome["history"][-1]["status"], "verification_error")
        self.assertEqual(output["open_tasks"], self.state["open_tasks"])
        self.assertFalse(output["deliverable"])
        self.assertEqual(len(self.memory.rows), 1)

    def test_generation_length_limit_cannot_approve_a_complete_looking_answer(self):
        runtime = LocalOllama(num_ctx=1024)
        data = b'{"response":"Yes","done":true,"done_reason":"length","prompt_eval_count":900}'
        with patch("trust_engine.integration.urllib.request.urlopen", return_value=BytesIO(data)) as call:
            with self.assertRaises(OllamaGenerationError):
                runtime.generate("local", "question")
        sent = json.loads(call.call_args.args[0].data)
        self.assertFalse(sent["truncate"])
        self.assertFalse(sent["shift"])
        self.assertEqual(sent["options"]["num_ctx"], 1024)

    def test_an_external_task_cannot_be_closed_as_a_draft(self):
        self.handoff()
        self.state["continuation_task"] = "Submit the report"
        with self.assertRaises(ValueError):
            self.pipeline.second(self.state)

    def test_legacy_case_without_draft_keeps_open_tasks(self):
        self.state.pop("instructions")
        self.state.pop("continuation_task")
        self.handoff()
        output = self.pipeline.second(self.state)["result"]
        self.assertEqual(output["open_tasks"], self.state["open_tasks"])
        self.assertEqual(output["retrieved_memory"], [self.friday])

    def test_checker_refuses_unknown_verdicts(self):
        class Unknown:
            def generate(self, *args):
                return "Perhaps yes"

        self.assertFalse(MiniCheck(Unknown()).supports("doc", "claim"))
        self.assertFalse(MiniCheck(Unknown()).supports("", "claim"))
