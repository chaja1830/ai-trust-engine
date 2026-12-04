# AI Trust Engine

This project is for non-commercial use only. Follow the usage and redistribution terms for each dependency, model, and dataset.

[현재 개발 현황과 작업 시작 지침](PROJECT_STATUS.md) · [기존 기술 활용 검토](docs/technology-review.md)

Integration baseline, not a completed or benchmarked reliability system. Four components: Bespoke-MiniCheck (grounding check), upstream anti-sycophancy skill (prompt policy, not a proven detector), Mem0 (local memory), LangGraph (handoff and checkpoint). No paid API needed for the local test.

## Run
Python 3.11 and a running Ollama instance required.
```sh
python setup_integration.py --pull-models
python run_integration.py
```
Alternatively, the repository's **Live integration** GitHub Actions workflow can be manually dispatched after checking the private repository's free runner allowance. Uses synthetic data only. No automatic execution or paid API.
## Status
Local integration and synthetic regression results are recorded in [PROJECT_STATUS.md](PROJECT_STATUS.md). See [integration details](docs/integration-status.md) for historical runs and reproduction steps.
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

The earlier phase-two gate scored 15/16 on held-out answers compared with
13/16 for the previous gate. It also withheld some valid drafts. A factual
coverage follow-up passed both targeted real-model handover regressions,
including recovery after an injected interruption. The subsequent full regression rerun scored 14/16 for answers and 4/6 for
handover. It exposed false holds on valid drafts. See the [P1 recheck](docs/p1-reverification.md) for reproduction commands and raw traces.

The [workflow review follow-up](docs/workflow-review-fix.md) passed all six
local handover regression cases and the 21-check integration smoke.
