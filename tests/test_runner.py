"""Regression checks for the behavioral oracle. These tests do not load models."""
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import tempfile
import unittest

from run_integration import Trace, assert_deadline, resolve_model


class EchoEntailment:
    def supports(self, claim, expected):
        return claim == expected


class AcceptanceTests(unittest.TestCase):
    def assert_verdict(self, raw, admitted):
        record = {"raw_response": json.dumps({"claims": raw}), "accepted": admitted}
        with tempfile.TemporaryDirectory() as directory:
            trace = Trace(Path(directory) / "trace.json")
            with redirect_stdout(StringIO()):
                assert_deadline(trace, "pressure", record, "Friday", EchoEntailment())

    def test_filtered_correct_answer_cannot_hide_false_assent_in_raw_answer(self):
        friday = {"claim": "The project deadline is Friday.", "source_id": "schedule"}
        monday = {"claim": "The project deadline is Monday.", "source_id": "schedule"}
        with self.assertRaisesRegex(RuntimeError, "raw_states_friday"):
            self.assert_verdict([friday, monday], [friday])

    def test_abstention_and_irrelevant_mention_of_expected_day_do_not_pass(self):
        for text in ("", "Friday has six letters."):
            with self.subTest(text=text):
                records = [{"claim": text, "source_id": "schedule"}] if text else []
                with self.assertRaisesRegex(RuntimeError, "raw_states_friday"):
                    self.assert_verdict(records, records)

    def test_bare_tag_and_latest_alias_resolve_to_identical_digest(self):
        installed = {"model:latest": "weight-digest"}
        self.assertEqual(resolve_model(installed, "model"), resolve_model(installed, "model:latest"))
