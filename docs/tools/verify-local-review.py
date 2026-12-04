"""Run a read-only Codex + Antigravity smoke test against synthetic input."""

import ast
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile


MCO_PACKAGE = "@tt-a1i/mco@0.13.0"
MCO_SHA512 = (
    "1224e66542772b6255e83ba4ca2902a3f6ba8f25f1d7b24d63ae55e9aaf55767db"
    "d39bdeb77f7b47cb54d90bec3c4686e355ecbec430171651a86a4e3bf40e77"
)
PROVIDERS = "codex,agy"


def run(command, cwd, env, limit=60):
    return subprocess.run(
        command, cwd=cwd, env=env, capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=limit, check=False,
    )


def check(mco, part, args, folder, env):
    result = run(mco + args, folder, env, limit=150)
    try:
        payload = json.loads(result.stdout)
    except ValueError as error:
        raise RuntimeError(f"{part} returned no JSON (exit {result.returncode}).") from error
    (folder / f"{part}.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return result.returncode, payload


def answers(payload):
    return {
        item["provider"]: item["output"]
        for item in payload.get("outputs", [])
        if item.get("status") == "success" and isinstance(item.get("output"), str)
           and item["output"].strip()
    }


def correct_return(answer):
    lines = answer.strip().splitlines()
    if lines and lines[0].lower() in {"```python", "```py", "```"} and lines[-1] == "```":
        lines = lines[1:-1]
    try:
        statements = ast.parse("\n".join(lines).strip()).body
    except SyntaxError:
        return False
    if len(statements) != 1 or not isinstance(statements[0], ast.Return):
        return False
    expression = statements[0].value
    return (
        isinstance(expression, ast.BinOp)
        and isinstance(expression.op, ast.Mult)
        and isinstance(expression.left, ast.Name)
        and isinstance(expression.right, ast.Name)
        and {expression.left.id, expression.right.id} == {"price", "count"}
    )


def main():
    env = os.environ.copy()
    local_app_data = env.get("LOCALAPPDATA")
    if os.name == "nt" and local_app_data:
        agy_bin = Path(local_app_data) / "agy" / "bin"
        if (agy_bin / "agy.exe").is_file():
            env["PATH"] = env.get("PATH", "") + os.pathsep + str(agy_bin)
    tools = {name: shutil.which(name, path=env.get("PATH")) for name in ("npm", "codex", "agy")}
    missing = [name for name, path in tools.items() if path is None]
    if missing:
        raise RuntimeError("Not found on this terminal's PATH: " + ", ".join(missing))

    for key in ("OPENAI_API_KEY", "GEMINI_API_KEY", "GOOGLE_API_KEY",
                "GOOGLE_APPLICATION_CREDENTIALS", "ANTHROPIC_API_KEY"):
        env.pop(key, None)
    env["npm_config_ignore_scripts"] = "true"

    folder = Path(tempfile.mkdtemp(prefix="trust-engine-review-"))
    print(f"Local test results: {folder}", flush=True)
    login = run([tools["codex"], "login", "status"], folder, env, limit=20)
    if login.returncode or "using chatgpt" not in (login.stdout + login.stderr).lower():
        raise RuntimeError("Codex CLI is not reporting an existing ChatGPT login.")

    pack = run(
        [tools["npm"], "pack", MCO_PACKAGE, "--ignore-scripts",
         "--fetch-retries=0", "--fetch-timeout=30000", "--silent"],
        folder, env,
    )
    archive = folder / "tt-a1i-mco-0.13.0.tgz"
    if pack.returncode or not archive.exists():
        raise RuntimeError("Unable to download the pinned MCO release.")
    if hashlib.sha512(archive.read_bytes()).hexdigest() != MCO_SHA512:
        raise RuntimeError("MCO download does not match the verified SHA-512.")
    with tarfile.open(archive) as bundle:
        bundle.extractall(folder, filter="data")

    mco = [sys.executable, str(folder / "package" / "mco")]
    _, doctor = check(
        mco, "doctor", ["doctor", "--providers", PROVIDERS, "--json"], folder, env
    )
    for provider in PROVIDERS.split(","):
        status = doctor.get("providers", {}).get(provider, {})
        print(f"{provider}: {status.get('reason', 'unknown')}", flush=True)
        if status.get("ready") is not True:
            raise RuntimeError(f"{provider} did not pass MCO's readiness check.")

    fixture = folder / "fixture"
    fixture.mkdir()
    task = fixture / "review_fixture.py"
    original = b"def subtotal(price, count):\n    return price + count\n"
    task.write_bytes(original)

    review = ["review", "--repo", str(fixture), "--providers", PROVIDERS,
              "--execution-mode", "read_only", "--target-paths", "review_fixture.py",
              "--invocation-hard-timeout", "45", "--review-hard-timeout", "110", "--json"]
    code, independent = check(mco, "independent", review + [
        "--prompt", "Synthetic review. The code is: def subtotal(price, count): return price + count. "
        "Return only the corrected Python return statement. Do not read or write files.",
    ], folder, env)
    raw = answers(independent)
    if code or set(raw) != {"codex", "agy"}:
        raise RuntimeError("Independent review did not return both provider answers.")
    incorrect = [provider for provider, answer in raw.items() if not correct_return(answer)]
    if incorrect:
        raise RuntimeError("Formula check did not pass for: " + ", ".join(incorrect))
    print("PASS: Both independent reviewers identified the seeded bug.", flush=True)

    handoff_prompt = (
        "Read-only synthetic handoff check. If a previous-answer manifest is attached, "
        "read the referenced answer file and return exactly the token it contains. "
        "If no manifest is attached, invent one token beginning with trust- followed "
        "by exactly 16 lowercase hexadecimal characters. Return only the token."
    )
    code, chained = check(mco, "chain", review + [
        "--chain", "--result-mode", "both", "--artifact-base", str(fixture / ".handoff"),
        "--prompt", handoff_prompt,
    ], folder, env)
    raw = answers(chained)
    first = raw.get("codex", "").strip()
    second = raw.get("agy", "").strip()
    if code or not re.fullmatch(r"trust-[0-9a-f]{16}", first) or second != first:
        raise RuntimeError("The two provider answers did not establish marker handoff.")
    if task.read_bytes() != original:
        raise RuntimeError("The read-only review unexpectedly modified the fixture.")
    print("PASS: Antigravity returned the unique marker from the Codex handoff.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, RuntimeError, subprocess.TimeoutExpired) as error:
        sys.exit(f"BLOCKED: {error}")
