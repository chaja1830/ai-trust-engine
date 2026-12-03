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
