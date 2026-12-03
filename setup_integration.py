"""Install runtime dependencies and pull local models."""
import argparse,subprocess,sys,shutil
p=argparse.ArgumentParser(); p.add_argument('--pull-models',action='store_true'); a=p.parse_args()
subprocess.run([sys.executable,'-m','pip','install','-r','requirements-integration.txt'],check=True)
if a.pull_models:
    if not shutil.which('ollama'): raise SystemExit('Install/start Ollama first: https://ollama.com/download')
    for model in ['qwen2.5:3b','llama3.2:3b','nomic-embed-text','bespoke-minicheck']:
        subprocess.run(['ollama','pull',model],check=True)
