import json
import unittest

from trust_engine.evidence import EvidenceReview


class Runtime:
    def __init__(self, rows, complete=True):
        self.rows = {f"claim_{r['index']}": {"reason": "synthetic", **r} for r in rows}
        self.complete = complete

    def generate(self, *args, **kwargs):
        return json.dumps({"decisions": self.rows, "complete": self.complete})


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

    def test_partial_keeps_independently_valid_claim(self):
        self.assertTrue(self.check([{"index": 0, "relevant": True, "contradicts": []}],
                                   "PARTIAL", complete=False)["accepted"])

    def test_malformed_or_incomplete_decision_fails_closed(self):
        self.assertFalse(self.check([], "ERROR")["accepted"])
        self.assertFalse(self.check([{"index": 0, "relevant": True, "contradicts": ["unknown"]}],
                                    "ERROR")["accepted"])


    def test_partial_remains_in_checkpoint_without_memory_write(self):
        from trust_engine.integration import Pipeline

        review = EvidenceReview(Runtime([]), "local")
        pipeline = Pipeline(None, None, None, "a", "b", evidence_review=review)
        partial = {"evidence_state": "PARTIAL",
                   "accepted": [{"source_id": "a", "claim": "Context only"}]}
        self.assertEqual(pipeline._persist({}, partial, {}), partial)
