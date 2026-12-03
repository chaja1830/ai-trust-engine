import io
import json
import os
import unittest
from unittest.mock import Mock, patch
from urllib.error import HTTPError

from trust_engine.gemini_runtime import GeminiRuntime, GEMINI_MODEL
from trust_engine.integration import response_schema


class GeminiAdapterTests(unittest.TestCase):
    def setUp(self):
        self.local = Mock()
        self.trace = Mock()
        self.trace.data = {}
        self.env = patch.dict(os.environ, {"GEMINI_API_KEY": "synthetic-test-key"})
        self.env.start()
        self.addCleanup(self.env.stop)

    def test_missing_key_stops_before_network(self):
        with patch.dict(os.environ, {"GEMINI_API_KEY": ""}):
            with self.assertRaisesRegex(RuntimeError, "not configured"):
                GeminiRuntime(self.local, self.trace)

    def test_local_checker_remains_local(self):
        runtime = GeminiRuntime(self.local, self.trace)
        runtime.generate("bespoke-minicheck", "test")
        self.local.generate.assert_called_once_with("bespoke-minicheck", "test", system="", structured=False)
        self.assertEqual(runtime.calls, 0)

    @patch("trust_engine.gemini_runtime.urlopen")
    def test_structured_response_and_hard_cap(self, request):
        data = {"modelVersion": GEMINI_MODEL, "usageMetadata": {"totalTokenCount": 12},
                "candidates": [{"finishReason": "STOP", "content": {"parts": [
                    {"text": "internal", "thought": True}, {"text": '{"claims":[]}'}]}}]}
        request.side_effect = [io.BytesIO(json.dumps(data).encode()) for _ in range(2)]
        runtime = GeminiRuntime(self.local, self.trace)
        for _ in range(2):
            self.assertEqual(runtime.generate(GEMINI_MODEL, "synthetic", "policy",
                             response_schema(True, True)), '{"claims":[]}')
        with self.assertRaisesRegex(RuntimeError, "cap reached"):
            runtime.generate(GEMINI_MODEL, "synthetic")
        self.assertEqual(request.call_count, 2)
        sent = request.call_args.args[0]
        self.assertEqual(json.loads(sent.data)["generationConfig"]["maxOutputTokens"], 1024)
        self.assertNotIn("synthetic-test-key", sent.full_url)
        self.assertNotIn("synthetic-test-key", json.dumps(self.trace.data))

    @patch("trust_engine.gemini_runtime.urlopen")
    def test_quota_error_does_not_retry_or_expose_body(self, request):
        request.side_effect = HTTPError("https://example.invalid", 429, "quota", None,
                                       io.BytesIO(b"synthetic-test-key"))
        runtime = GeminiRuntime(self.local, self.trace)
        with self.assertRaisesRegex(RuntimeError, "HTTP 429"):
            runtime.generate(GEMINI_MODEL, "synthetic")
        self.assertEqual(request.call_count, 1)
        self.assertNotIn("synthetic-test-key", json.dumps(self.trace.data))
