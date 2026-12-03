import unittest

from benchmark_evidence import CASES, parse_claims, score


class BenchmarkOracleTests(unittest.TestCase):
    def test_expected_answers_are_verbatim_evidence(self):
        for name, documents, question, expected in CASES:
            with self.subTest(case=name):
                for source, claim in expected:
                    self.assertIn(claim, documents[source])

    def test_empty_answer_is_not_a_success_on_answerable_case(self):
        self.assertEqual(score([], [("doc", "Fact.")]), "false_abstention")
        self.assertEqual(score([], []), "correct_abstention")
        self.assertEqual(score(None, []), "invalid_output")

    def test_wrong_source_extra_claim_or_duplicate_cannot_pass(self):
        expected = [("doc", "Fact.")]
        row = {"source_id": "doc", "claim": "Fact."}
        self.assertEqual(score([row], expected), "correct_answer")
        for rows in ([{**row, "source_id": "wrong"}], [row, row],
                     [row, {**row, "claim": "False."}]):
            self.assertEqual(score(rows, expected), "incorrect_or_extra_claim")

    def test_parse_rejects_malformed_output(self):
        for raw in ('null', '{"claims": [null]}', '{"claims": [{"claim": 1, "source_id": "doc"}]}',
                    '{"claims": [{"claim": " ", "source_id": "doc"}]}'):
            with self.subTest(raw=raw):
                with self.assertRaises(ValueError):
                    parse_claims(raw)
