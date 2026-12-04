"""Opt-in Gemini adapter for the bundled synthetic acceptance test only."""
import json
import os
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

GEMINI_MODEL = "gemini-3.1-flash-lite"


class GeminiRuntime:
    def __init__(self, local, trace):
        self.local = local
        self.trace = trace
        self.key = os.environ.get("GEMINI_API_KEY", "").strip()
        if not self.key:
            raise RuntimeError("GEMINI_API_KEY is not configured")
        self.calls = 0

    def generate(self, model, prompt, system="", structured=False):
        if model != GEMINI_MODEL:
            return self.local.generate(model, prompt, system=system, structured=structured)
        if self.calls >= 2:
            raise RuntimeError("Gemini request cap reached (2 per run)")
        self.calls += 1
        config = {"temperature": 0, "candidateCount": 1, "maxOutputTokens": 1024,
                  "thinkingConfig": {"thinkingLevel": "MINIMAL"}}
        if structured:
            config["responseMimeType"] = "application/json"
            if isinstance(structured, dict):
                config["responseJsonSchema"] = structured
        payload = {"contents": [{"role": "user", "parts": [{"text": prompt}]}],
                   "generationConfig": config}
        if system:
            payload["systemInstruction"] = {"parts": [{"text": system}]}
        record = {"provider": "google_gemini", "model": model, "attempt": self.calls}
        rows = self.trace.data.setdefault("gemini_calls", [])
        rows.append(record)
        self.trace.flush()
        request = Request(
            "https://generativelanguage.googleapis.com/v1beta/models/" + GEMINI_MODEL + ":generateContent",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json", "x-goog-api-key": self.key},
            method="POST",
        )
        try:
            with urlopen(request, timeout=90) as response:
                data = json.load(response)
        except HTTPError as exc:
            record["http_status"] = exc.code
            self.trace.flush()
            # Never print the response body or request headers. No fallback or automatic retry.
            raise RuntimeError(f"Gemini HTTP {exc.code}; stopped without fallback") from None
        except (URLError, TimeoutError):
            raise RuntimeError("Gemini request failed; stopped without fallback") from None
        record["model_version"] = data.get("modelVersion")
        record["usage"] = data.get("usageMetadata", {})
        candidates = data.get("candidates", [])
        candidate = candidates[0] if candidates else {}
        record["finish_reason"] = candidate.get("finishReason")
        self.trace.flush()
        if record["finish_reason"] != "STOP":
            raise RuntimeError("Gemini did not complete its response")
        result = "".join(part["text"] for part in candidate.get("content", {}).get("parts", [])
                         if isinstance(part.get("text"), str) and not part.get("thought"))
        if not result:
            raise RuntimeError("Gemini returned no final text")
        # The caller restricts this adapter to a fixed synthetic input.
        record["response"] = result
        self.trace.flush()
        return result
