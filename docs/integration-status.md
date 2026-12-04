# Integration status — 2026-12-03
The previous local v0.0.2 passed nine unit/mock tests. This repository snapshot contains the integration code, with an additional explicit agent-B memory readback check. The updated snapshot has not yet been executed. Direct GitHub downloads fail in the build environment (DNS). No real model execution recorded yet.
## Upstream
- https://github.com/mskadu/opencode-agent-skills — anti-sycophancy skill and MIT license, upstream blob 000bd564efc953a0409b465ca17b1c5d9e7c20d8.
- https://ollama.com/library/bespoke-minicheck — model weights separately downloaded; review model terms.
- https://github.com/mem0ai/mem0 — memory engine.
- https://github.com/langchain-ai/langgraph — workflow/checkpoint.
No upstream model weights distributed. Review all dependency licenses before public release.
## Acceptance
Real MiniCheck positive and negative controls; local Mem0 write and read; anti-sycophancy policy supplied to both live models (effect not yet measured); real LangGraph checkpoint and handoff; second model reads first model's memory; open tasks preserved. All must pass. No performance claims. Record pip freeze and model digests.

## Phase-two evaluation

See [phase-two.md](phase-two.md) for the analysis of the historical runs,
the comparison protocol and the current experimental results. The previous
eight-case benchmark remains unchanged. The phase-two branch has a local
relevance and conflict review and an explicit validation record for memory
admission. These changes are experimental until their final held-out and
handover comparisons have completed.

The phase-two local smoke passed all 21 live checks. The 16-case final answer
comparison improved from 13/16 to 15/16, and the revised gate cost 43 attributed
inference calls versus 30. These counts exclude Mem0 embedding requests. The earlier
h3 A–B–C retest blocked the pre-correction memory and kept the draft pending
because the reviewer mislabeled the correct answer PARTIAL. The factual coverage follow-up passed h3 and h8 with real local models. The [full P1 regression rerun](p1-reverification.md) on the existing final
fixtures is complete. It found additional valid-draft failures.
