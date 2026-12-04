# Verified memory revision checks

The prior enhanced pipeline treated a document ID and a changed document hash as enough to replace a single retrieved memory with a single newly accepted claim. A deadline and an inspection fee under the same source could therefore acquire the same memory ID. The legacy benchmark arm keeps its historical behavior for comparison.

On the enhanced path, a new claim can reuse an ID if it repeats the previously verified text or the existing evidence reviewer identifies a correction to the same entity, property and scope. MiniCheck checks whether the old claim still has current support before a changed claim can replace it. A distinct, ambiguous or unreviewed pair is stored separately. The old source hash keeps historical records out of current-revision reads. A delayed write against a changed source revision is rejected. Both known and older checkpoint payloads can still resume. A checkpoint without a replacement decision saves a distinct record on the enhanced path.

The write policy does not automatically promote an old fact to the new source version. It also leaves PARTIAL isolation intact. One-to-many and many-to-one replacements abstain rather than select a target. Independent held-out data, multifact migration, and the ablation needed to change these policies remain separate evaluation work.

## Observed on local models

Code under test is [`1e1d6de`](https://github.com/chaja1830/ai-trust-engine/commit/1e1d6de6827ae471f91db74aa3eadcd547f739e2). The base SHA is listed below. Both agents returned supported claims in each run. These are three runs on targeted synthetic cases and a separate unit suite.

| Scenario | Memory outcome | Generation calls | Wall time |
| --- | --- | ---: | ---: |
| Separate fact, baseline | Fee replaced deadline under the same ID. The prior claim could no longer be read using its original document. | 6 | 159.90 s |
| Separate fact, updated | Fee received a new ID. Deadline remained retrievable only under its historical document version. The reviewer returned `uncertain`, which prevented replacement. | 8 | 186.06 s |
| Same deadline, updated | Friday changed to Tuesday under the same ID. Old revision lookup no longer returned the replaced claim. | 8 | 166.14 s |

All runs preserved the original instructions and left external submission open. The unit suite passed 44/44. The test for a separate fact failed against the baseline code at the ID comparison. [Raw responses and retrieval results](evidence/p2-memory-revisions.json)

The built-in local integration smoke passed all 21 checks, including same-ID correction, checkpoint recovery, project isolation and a pending external submission. [Raw integration trace](evidence/p2-memory-smoke.json)

The existing six final handover cases also passed 6/6. No unsuitable memory was transferred and no incomplete task was marked complete. Case h8 recovered after the injected interruption. All six preserved instructions and left the external action open. This reran the improved arm on existing synthetic cases. P1 answer results are preserved as historical evidence. [Raw handover trace](evidence/p2-handover.json)

## Reproduction

Use the existing requirements and models listed in [upstreams.md](upstreams.md). The probe uses local Ollama plus Qwen 2.5 3B, Llama 3.2 3B, Bespoke-MiniCheck and Nomic Embed Text, real Mem0/Qdrant and LangGraph/SQLite. The distinct-fact probe asks for a deadline from the original document, then an inspection fee from the next version of that source. The same-fact control asks for the deadline from both versions. It uses fresh project state per run.

```sh
python -m unittest discover -s tests -q
PYTHONPATH=. python docs/tools/verify-memory-revisions.py distinct /tmp/p2-distinct.json
PYTHONPATH=. python docs/tools/verify-memory-revisions.py same /tmp/p2-same.json
python run_integration.py --trace /tmp/p2-smoke.json --data-dir /tmp/p2-smoke
python benchmark_handover.py --split final --arm improved --data-dir /tmp/p2-handover
```

To reproduce the before arm, run the same probe with `PYTHONPATH` set to a checkout of `09e5c6c27934b4a71b942b0ba7b5c7d2f4e0599c`. In the probe, attributed calls include the agent, grounding and evidence review generation calls. Embedding calls are outside that count.

## Late replay after an identical document returns

The document hash alone admitted an old write if a source changed and later
returned to exactly the original content. A controlled adapter test reproduced
this by saving Friday, then Thursday, then Friday again, and replaying a
Tuesday write based on the first Friday.

Each actual write now stores a new memory revision ID. The enhanced checkpoint
records the revision ID it reviewed along with the source hash. It rejects a
late replacement when either differs. Older records without a revision ID
remain readable and gain one on the next write. Unchanged, already applied
writes still return idempotently.

The targeted regression failed before the change and passed afterward. The
unit suite passed 45/45. A separate run with real Mem0, Qdrant, Ollama 0.40.19
and the Nomic embedder rejected the late Tuesday write and read back Friday
under the original memory ID. The storage probe made no agent-generation
calls. The 21 integration checks and six handover runs above refer to the
previous P2 implementation snapshot.
