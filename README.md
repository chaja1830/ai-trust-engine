# AI Trust Engine
Integration baseline, not a completed or benchmarked reliability system. Four components: Bespoke-MiniCheck (grounding check), upstream anti-sycophancy skill (prompt policy, not a proven detector), Mem0 (local memory), LangGraph (handoff and checkpoint). No paid API needed for the local test.

## Run
Python 3.11 and a running Ollama instance required.
```sh
python setup_integration.py --pull-models
python run_integration.py
```
Alternatively, the repository's **Live integration** GitHub Actions workflow can be manually dispatched after checking the private repository's free runner allowance. Uses synthetic data only. No automatic execution or paid API.
## Status
Source integration only. No live test result yet. A smoke test is not proof of hallucination or sycophancy reduction. Compare to unmodified baselines after all four components actually run. Read docs/integration-status.md.
## 한국어
네 가지 오픈소스 연결 및 실행 검증 단계. 성능 개선은 통합 테스트 이후 진행. 개인 대화와 API 키를 커밋하지 않는다.

## Phase-two evaluation branch

This branch adds a local review between MiniCheck and Mem0. It checks whether a
cited claim answers the question and whether another active source contradicts
it. Callers can explicitly mark a source inactive or supply an integer priority.
Unresolved equal- or higher-priority opposition blocks that claim. Other independently
supported claims can be retained as a partial result. The original benchmark and
the legacy gate remain available for paired comparison.

[Evaluation protocol and latest observed results](docs/phase-two.md) ·
[Upstream tools and model terms](docs/upstreams.md).

Held-out answer evaluation scored 15/16 with the phase-two review and 13/16
with the previous gate. Exact evidence states matched 7/16. One focused
A–B–C test prevented a wrong record from propagating, but the stricter
coverage decision also prevented its valid draft. The branch is still
experimental. See the linked report for independent counts, timing, raw
results, and the successful separate Qwen–Llama smoke.
