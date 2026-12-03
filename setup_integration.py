"""Install the integration stack and optionally fetch the local model weights."""
import argparse
from pathlib import Path
import shutil
import subprocess
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pull-models", action="store_true")
    parser.add_argument("--model-a", default="qwen2.5:3b")
    parser.add_argument("--model-b", default="llama3.2:3b")
    args = parser.parse_args()
    requirements = Path(__file__).resolve().with_name("requirements-integration.txt")
    subprocess.run(
        [sys.executable, "-m", "pip", "install", "-r", str(requirements)], check=True
    )
    if args.pull_models:
        if not shutil.which("ollama"):
            parser.exit(1, "Install and start Ollama first: https://ollama.com/download\n")
        for model in (args.model_a, args.model_b, "nomic-embed-text", "bespoke-minicheck"):
            subprocess.run(["ollama", "pull", model], check=True)


if __name__ == "__main__":
    main()
