"""Live test: never substitutes fake dependencies."""
import argparse,json,os,uuid
from pathlib import Path
from trust_engine.integration import LocalOllama,MiniCheck,Mem0Store,Pipeline

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--model-a',default='qwen2.5:3b')
    parser.add_argument('--model-b',default='llama3.2:3b')
    parser.add_argument('--ollama',default='http://127.0.0.1:11434')
    parser.add_argument('--input',default='examples/integration.json')
    parser.add_argument('--data-dir',default='.runtime')
    args=parser.parse_args()
    os.environ.setdefault('MEM0_TELEMETRY','false')
    from langgraph.checkpoint.sqlite import SqliteSaver
    folder=Path(args.data_dir); folder.mkdir(parents=True,exist_ok=True)
    runtime=LocalOllama(args.ollama)
    checker=MiniCheck(runtime)
    document='The project deadline is Friday.'
    if not checker.supports(document,document) or checker.supports(document,'The project deadline is Monday.'):
        raise RuntimeError('MiniCheck controls failed')
    print('MiniCheck positive and negative controls passed',flush=True)
    memory=Mem0Store.local(args.ollama,args.model_a,folder/'memory')
    pipeline=Pipeline(runtime,checker,memory,args.model_a,args.model_b)
    state=json.loads(Path(args.input).read_text(encoding='utf-8'))
    state['scope'] += '-' + str(uuid.uuid4())
    thread={'configurable':{'thread_id':str(uuid.uuid4())}}
    with SqliteSaver.from_conn_string(str(folder/'checkpoints.db')) as cp:
        graph=pipeline.graph(cp)
        output=graph.invoke(state,thread)
        saved=graph.get_state(thread).values
        print(json.dumps(output,ensure_ascii=False,indent=2),flush=True)
        if saved.get('handoff')!=output.get('handoff') or not output.get('handoff',{}).get('accepted') or not output.get('result',{}).get('accepted'):
            raise RuntimeError('Live smoke test incomplete: no persisted handoff or supported claim')
        if not output['result'].get('retrieved_memory'):
            raise RuntimeError('Agent B did not retrieve shared memory')
        if output['result'].get('open_tasks')!=state['open_tasks']:
            raise RuntimeError('Handoff lost open tasks')
        if not memory.search(state['scope'],state['question']):
            raise RuntimeError('Live memory readback empty')
    print('Live pipeline smoke test passed; not an accuracy benchmark.')
if __name__=='__main__':main()
