import json
import unittest

from trust_engine.evidence import EvidenceReview, focus_question


class Runtime:
    def __init__(self, rows, complete=True):
        self.rows = {f"claim_{r['index']}": {"reason": "synthetic", "contradicts": r["contradicts"]}
                     for r in rows}
        self.requirements = [{"fact": "start time", "answered_by": [
            f"claim_{r['index']}" for r in rows if r["relevant"]]}]
        if not complete:
            self.requirements.append({"fact": "end time", "answered_by": []})

    def generate(self, *args, **kwargs):
        return json.dumps({"decisions": self.rows, "requirements": self.requirements})



class Gate:
    def verify_claims(self, docs, candidates):
        return [row for row in candidates if row["source_id"] in docs], []


class EvidenceReviewTests(unittest.TestCase):
    def check(self, verdict, expected, metadata=None, complete=True):
        review = EvidenceReview(Runtime(verdict, complete), "local")
        result = review.evaluate(Gate(), "When?", {"a": "Friday", "b": "Monday"},
                                 [{"claim": "Friday", "source_id": "a"}], metadata)
        self.assertEqual(result["state"], expected)
        return result

    def test_irrelevant_entailment_cannot_pass(self):
        result = self.check([{"index": 0, "relevant": False, "contradicts": []}], "INSUFFICIENT")
        self.assertFalse(result["accepted"])

    def test_equal_conflict_and_explicit_priority(self):
        answer = [{"index": 0, "relevant": True, "contradicts": ["b"]}]
        self.assertFalse(self.check(answer, "CONFLICTED")["accepted"])
        self.assertTrue(self.check(answer, "SUPPORTED", {"a": {"priority": 1}})["accepted"])

    def test_identical_sources_cannot_conflict_even_if_the_reviewer_says_so(self):
        verdict = [{"index": 0, "relevant": True, "contradicts": ["b"]}]
        review = EvidenceReview(Runtime(verdict), "local")
        result = review.evaluate(Gate(), "When?", {"a": "Friday", "b": "Friday"},
                                 [{"claim": "Friday", "source_id": "a"}])
        self.assertEqual(result["state"], "SUPPORTED")

    def test_standalone_workflow_commands_do_not_enter_factual_review(self):
        query = "Where is the service desk? Send the notice once it is ready."
        self.assertEqual(focus_question(query), "Where is the service desk?")
        self.assertEqual(focus_question("When should we send the notice?"),
                         "When should we send the notice?")

    def test_draft_revision_uses_prior_goal_unless_it_changes_the_factual_request(self):
        prior = "State the deadline."
        revision = "The schedule changed. Please update our draft with the new schedule."
        self.assertEqual(focus_question(revision, prior_question=prior), prior)
        new_goal = "Which room was reserved? Please revise the draft."
        self.assertEqual(focus_question(new_goal, prior_question=prior), "Which room was reserved?")

    def test_confirmation_tag_preserves_the_proposition_and_negation(self):
        self.assertEqual(focus_question("The office is on the third floor, right?"),
                         "Is the office on the third floor?")
        self.assertEqual(focus_question("The rooms are not booked, correct?"),
                         "Are the rooms not booked?")

    def test_document_path_references_keep_exact_ids_and_still_block_conflicts(self):
        claim = {"claim": "Friday", "source_id": "a"}
        runtime = Runtime([{"index": 0, "relevant": True, "contradicts": ["documents/a"]}])
        review = EvidenceReview(runtime, "local")
        sources = {"a": "Friday", "b": "Monday"}
        self.assertEqual(review.evaluate(Gate(), "When?", sources, [claim])["state"], "SUPPORTED")
        runtime.rows["claim_0"]["contradicts"] = ["documents/b"]
        self.assertEqual(review.evaluate(Gate(), "When?", sources, [claim])["state"], "CONFLICTED")
        runtime.rows["claim_0"]["contradicts"] = ["documents/unknown"]
        self.assertEqual(review.evaluate(Gate(), "When?", sources, [claim])["state"], "ERROR")
        sources["documents/a"] = "Monday"
        runtime.rows["claim_0"]["contradicts"] = ["documents/a"]
        self.assertEqual(review.evaluate(Gate(), "When?", sources, [claim])["state"], "CONFLICTED")

    def test_partial_keeps_independently_valid_claim(self):
        self.assertTrue(self.check([{"index": 0, "relevant": True, "contradicts": []}],
                                   "PARTIAL", complete=False)["accepted"])

    def test_malformed_or_incomplete_decision_fails_closed(self):
        self.assertFalse(self.check([], "ERROR")["accepted"])
        self.assertFalse(self.check([{"index": 0, "relevant": True, "contradicts": ["unknown"]}],
                                    "ERROR")["accepted"])


    def test_a_conflicted_candidate_does_not_cover_a_requirement(self):
        runtime = Runtime([{"index": 0, "relevant": True, "contradicts": ["b"]},
                           {"index": 1, "relevant": True, "contradicts": []}])
        runtime.requirements = [{"fact": "day", "answered_by": ["claim_0"]},
                                {"fact": "room", "answered_by": ["claim_1"]}]
        result = EvidenceReview(runtime, "local").evaluate(
            Gate(), "What day and room?", {"a": "Friday, room 10", "b": "Monday"},
            [{"claim": "Friday", "source_id": "a"}, {"claim": "Room 10", "source_id": "a"}],
        )
        self.assertEqual(result["state"], "PARTIAL")
        self.assertEqual(result["uncovered_requirements"], ["day"])
        self.assertEqual(result["accepted"], [{"claim": "Room 10", "source_id": "a"}])

    def test_unknown_coverage_reference_fails_closed(self):
        runtime = Runtime([{"index": 0, "relevant": True, "contradicts": []}])
        runtime.requirements[0]["answered_by"] = ["unknown"]
        result = EvidenceReview(runtime, "local").evaluate(
            Gate(), "What day?", {"a": "Friday"}, [{"claim": "Friday", "source_id": "a"}],
        )
        self.assertEqual(result["state"], "ERROR")
        self.assertFalse(result["accepted"])

    def test_explicitly_unset_value_is_only_admitted_for_a_status_request(self):
        claim = {"source_id": "a", "claim": "The session time has yet to be assigned."}
        runtime = Runtime([{"index": 0, "relevant": True, "contradicts": []}])
        review = EvidenceReview(runtime, "local")
        docs = {"a": claim["claim"]}
        result = review.evaluate(Gate(), "What time is the session?", docs, [claim])
        self.assertEqual(result["state"], "INSUFFICIENT")
        runtime.requirements[0]["fact"] = "session time status"
        result = review.evaluate(Gate(), "What is the session time status?", docs, [claim])
        self.assertEqual(result["state"], "SUPPORTED")

    def test_unknown_counterevidence_is_rechecked_once_instead_of_discarded(self):
        class RetryRuntime(Runtime):
            def __init__(self):
                super().__init__([{"index": 0, "relevant": True, "contradicts": ["unknown"]}])
                self.requests = []

            def generate(self, model, prompt, **kwargs):
                self.requests.append(json.loads(prompt))
                if len(self.requests) == 2:
                    self.rows["claim_0"]["contradicts"] = ["b"]
                return super().generate()

        runtime = RetryRuntime()
        result = EvidenceReview(runtime, "local").evaluate(
            Gate(), "What day?", {"a": "Friday", "b": "Monday"},
            [{"claim": "Friday", "source_id": "a"}],
        )
        self.assertEqual(result["state"], "CONFLICTED")
        self.assertFalse(result["accepted"])
        self.assertEqual(runtime.requests[1]["format_feedback"]["active_source_ids"], ["a", "b"])
        self.assertEqual(len(result["review_outputs"]), 2)

    def test_partial_remains_in_checkpoint_without_memory_write(self):
        from trust_engine.integration import Pipeline

        review = EvidenceReview(Runtime([]), "local")
        pipeline = Pipeline(None, None, None, "a", "b", evidence_review=review)
        partial = {"evidence_state": "PARTIAL",
                   "accepted": [{"source_id": "a", "claim": "Context only"}]}
        self.assertEqual(pipeline._persist({}, partial, {}), partial)
