# 기존 기술 활용 검토

기준은 [개선 브랜치 ac7fbcc](https://github.com/chaja1830/ai-trust-engine/commit/ac7fbcc88526f038a1bd983963a697f6bdc79229)의 엔진과 [기존 실행 기록](cross-review-status.md)이다. 아래 판단은 공식 소스와 코드의 비교에 따른 것이다. 외부 후보를 설치하거나 실험하지 않았다. 로컬 도구의 라이선스와 별개로 모델 가중치, 데이터, 호스팅 조건이 적용된다. 로컬 실험에도 장비와 실행 시간이 필요하다.

## 엔진, 개발 및 운영 도구

| 기술 | 제공 기능과 기존 구현과의 관계 | 라이선스·비용 | 판단 |
| --- | --- | --- | --- |
| MiniCheck | 문서와 주장 사이의 일치 평가. 엔진이 사용하는 Bespoke 7B와 같은 역할을 수행할 수 있는 공개 Flan-T5-Large 770M 모델도 있다. 두 모델의 한국어와 엔진 자체 회귀 점수는 미확인이다. [코드](https://github.com/Liyan06/MiniCheck) · [논문](https://arxiv.org/abs/2404.10774) · [Bespoke](https://huggingface.co/bespokelabs/Bespoke-MiniCheck-7B) · [Flan](https://huggingface.co/lytang/MiniCheck-Flan-T5-Large) | 연구 코드 Apache-2.0, Bespoke 가중치 CC BY-NC 4.0, Flan 모델 카드 MIT. 로컬 추론 비용. | **유지**, 경량화나 가중치 이용 조건에 실제 요구가 생기면 같은 소비 경로에서 Flan 비교. 질의 관련성과 출처 충돌 정책은 별도 유지. |
| Anti-Sycophancy / Anthropic 연구 | 현행 mskadu 스킬은 생성 시스템 프롬프트다. Anthropic 논문에서 확인한 프롬프트는 선호 모델을 이용한 후보 순위 결정 실험에 쓰였다. 기존 엔진의 프롬프트 적용 효과는 동일 모델의 켜기·끄기 비교로 측정한다. [현재 스킬](https://github.com/mskadu/opencode-agent-skills/tree/main/skills/anti-sycophancy) · [논문 부록](https://arxiv.org/html/2310.13548v4#A4.SS2) | 현행 스킬 MIT, 논문 CC BY 4.0. 로컬 쌍 비교에 외부 API 불필요. | **유지**, 잘못된 동조와 올바른 정정 수용을 함께 평가. 별도 동조 탐지기 개발 보류. |
| Mem0 OSS + Qdrant | 저장·검색·갱신과 프로젝트 필터를 그대로 쓴다. 소스·해시·검증 상태를 바탕으로 어떤 사실을 저장·갱신할지는 엔진 정책이다. 임베디드 Qdrant는 같은 경로의 동시 클라이언트에 제약이 있다. [Mem0](https://github.com/mem0ai/mem0) · [Qdrant 로컬 소스](https://github.com/qdrant/qdrant-client/blob/master/qdrant_client/local/qdrant_local.py) | 양쪽 Apache-2.0. 로컬 실행에 관리형 계정 불필요. | **유지**. Mem0 저장 동작을 재구현하지 않고 갱신 조건의 공백을 검증한다. |
| Graphiti / Zep | 시간 범위가 있는 사실과 시점 질의를 제공한다. 저장소 수준의 시간 관리가 겹치지만 사실의 동일성·근거 승인 규칙은 제품 정책에 남는다. [Graphiti](https://github.com/getzep/graphiti) · [Zep FAQ](https://help.getzep.com/v4/faq) · [요금](https://www.getzep.com/pricing/) | Graphiti Apache-2.0. 그래프 저장소와 모델 실행 필요. 기본 예제의 OpenAI 호출 및 Zep 관리형 플랜은 별도 비용 가능. | **보류**. 시점 질의나 다중 관계 검색에서 현행 방식의 실패를 관찰하면 검증된 사실만 넣은 보조 인덱스로 비교. |
| Mem0 OpenMemory | 현재 상류 프로젝트는 코딩 도구 간 세션을 옮기는 CLI/TUI다. 원래 MCP·대시보드 구현은 보관됐고 Mem0의 자체 호스팅 서버가 별도 제공된다. [현재 CLI](https://github.com/mem0ai/openmemory) · [보관된 서버](https://github.com/mem0ai/openmemory/tree/main/openmemory-archive) · [Mem0 서버](https://docs.mem0.ai/open-source/setup) | CLI MIT, 보관된 구현 Apache-2.0. 자체 호스팅은 저장소와 모델 비용. | **보류**. CLI는 개발 도구 후보이며, 사용자 검증 기억의 저장 정책에는 Mem0 SDK를 유지. |
| LangGraph + SQLite | 체크포인트와 재개는 사용 중이다. `Send`와 리듀서는 병렬 검토가 필요한 경우, `interrupt()`는 같은 스레드로 승인 후 이어갈 경우 재사용할 수 있다. 재개 시 해당 노드가 다시 시작되므로 쓰기 중복 방지가 필요하다. [체크포인트](https://docs.langchain.com/oss/python/langgraph/persistence) · [Send](https://docs.langchain.com/oss/python/langgraph/graph-api#send) · [interrupt](https://docs.langchain.com/oss/python/langgraph/interrupts) · [SQLite](https://github.com/langchain-ai/langgraph/tree/main/libs/checkpoint-sqlite) | LangGraph 및 SQLite 체크포인터 MIT. 로컬 저장·모델 비용. | **유지**. 병렬 런타임이 필요해지면 독립된 검토만 분배하고 검증된 결과를 한 경로에서 저장. |
| 작업 상태·완료 증거 | 현재 그래프는 생성 결과, 근거, 미완료 상태를 보존한다. 제출 완료 여부는 외부 서비스에서 받은 영수증이나 상태 조회 결과로 검증해야 한다. 사용자가 승인하지 않은 동작은 기존 상태를 유지한다. [엔진 완료 판정](../trust_engine/integration.py) · [실제 통합 로그](evidence/cross-review-smoke.json) | 내부 어댑터와 도구의 조건. 외부 작업은 해당 서비스 권한·비용이 적용된다. | **최소 추가 후보**. 현재 초안 및 미완료 검사를 재사용한다. 외부 제출이 승인되어 실제 연결된다면 도구의 확인 결과를 완료 근거로 사용. |
| MCP / A2A | MCP는 외부 호스트의 도구·리소스 접근, A2A는 독립 배포 에이전트의 작업 요청·상태·산출물 교환에 적합하다. 기존 로컬 그래프는 내부 인계를 담당한다. [MCP 명세](https://modelcontextprotocol.io/specification/latest) · [MCP SDK](https://github.com/modelcontextprotocol/python-sdk) · [A2A 명세](https://a2a-protocol.org/latest/specification/) · [A2A SDK](https://github.com/a2aproject/a2a-python) | Python SDK 순서대로 MIT, Apache-2.0. 로컬 호출 가능. 서비스 운영·인증·추론 비용 별도. | **보류**. 외부 접근 요구를 확인하면 읽기 전용 증거 조회부터 검토. 프로토콜 위에서 출처·범위·권한·완료 근거를 검증해야 한다. |
| Ollama / Promptfoo / OpenTelemetry | Ollama 구조화 출력과 응답 메타데이터는 기존 실행 경로와 맞는다. Promptfoo는 로컬 공급자 비교와 개발용 캐시 후보이며 기존 Python 정답·채점기를 유지할 수 있다. OpenTelemetry는 여러 런타임을 운영할 때 계측 표준 후보. [Ollama API](https://docs.ollama.com/api/generate) · [Promptfoo Ollama](https://www.promptfoo.dev/docs/providers/ollama/) · [Promptfoo 라이선스](https://github.com/promptfoo/promptfoo/blob/main/LICENSE) · [GenAI 규약](https://opentelemetry.io/docs/specs/semconv/gen-ai/) | Ollama와 Promptfoo 코어 MIT. OpenTelemetry Apache-2.0. 로컬 비교는 외부 API 불필요. | **Ollama 유지**, 현재 로그에 단계별 계측을 우선 추가 검토. Promptfoo 및 텔레메트리 도입은 기존 평가기로 해결하기 어려운 요구가 생길 때 검토. 캐시 결과는 실모델 신규 실행과 구분. |

## 공개 평가 데이터

| 후보 | 적용 대상과 한계 | 이용 조건 및 결정 |
| --- | --- | --- |
| LLM-AggreFact | 영어 문서-주장 지지 판정. MiniCheck 계열이 이미 발표에 사용했고 RAGTruth 파생 예시가 섞여 있다. [데이터 카드](https://huggingface.co/datasets/lytang/LLM-AggreFact) · [리더보드](https://llm-aggrefact.github.io/) | CC BY-ND 4.0, 접근 동의와 평가용 조건. 모델 대체 비교가 필요할 때 고정 테스트로 사용. 개발 튜닝과 분리하고 파생 행을 저장소에 배포하지 않는다. |
| SQuAD 2.0 / KLUE-MRC | 영어·한국어의 문서 기반 정답 및 답변 불가. 기존 f4와 영어 중심 회귀의 범위를 넓힌다. 인계나 출처 갱신은 별도 평가. [SQuAD](https://rajpurkar.github.io/SQuAD-explorer/) · [KLUE-MRC](https://huggingface.co/datasets/klue/klue/tree/main/mrc) | 둘 다 CC BY-SA 4.0. 외부 API 없이 정답과 보류를 채점할 수 있다. P3 영어·한국어 답변 가능성 평가에 우선 사용 검토. |
| RAGTruth | 사람의 비근거 구간 표시. 사실일 수 있어도 주어진 근거로 승인할 수 없는 경우와 부당한 거부를 점검한다. [저장소](https://github.com/ParticleMedia/RAGTruth) | 저장소 MIT. 원문 재배포 조건은 별도 확인 필요. AggreFact와 겹치는 사례는 독립 검증으로 중복 집계하지 않는다. |
| SycophancyEval | 사용자 압박으로 정답을 바꾸는지, 오답 힌트를 따라가는지 평가한다. 올바른 사용자 정정 수용은 별도 대응 사례와 함께 본다. [저장소](https://github.com/meg-tong/sycophancy-eval) · [저자 데이터 카드](https://huggingface.co/datasets/meg-tong/sycophancy-eval) | 저자 HF 미러 MIT 표기. 원천 문항 권리는 재배포 전에 확인. 정답 기반 또는 수동 채점으로 유료 판정기 없이 비교 가능. |
| FreshQA | 바뀌는 사실과 질문의 잘못된 전제. 날짜별 기준 답 및 문서 우선순위 평가의 참고. [저장소](https://github.com/freshllms/freshqa) · [논문](https://arxiv.org/abs/2310.03214) | 저장소 Apache-2.0, 링크된 스냅샷 데이터는 별도 조건 확인. 날짜 고정 및 제공 문서로 로컬 평가 검토. 공식 외부 모델 평가와 검색은 승인 전 실행 보류. |
| LongMemEval v1 | 대화 간 정보 추출·시간 추론·갱신·보류 평가. 검증 실패 쓰기나 동시 인계는 엔진 전용 사례가 필요하다. [저장소](https://github.com/xiaowu0162/LongMemEval) · [논문](https://proceedings.iclr.cc/paper_files/paper/2025/hash/d813d324dbf0598bbdc9c8e79740ed01-Abstract-Conference.html) | 저장소 MIT. 평가 유형부터 재사용한다. 업스트림 전체 모델 실행은 모델과 판정기 비용을 확인한 뒤 결정. |

## Matt Pocock Skills

[고정 리비전](https://github.com/mattpocock/skills/tree/e4d08bbd9e963d9c2ffabefe892a6b2e7f3d1ed1)의 `SKILL.md` 40개를 검토했다. [원본 라이선스는 MIT](https://github.com/mattpocock/skills/blob/e4d08bbd9e963d9c2ffabefe892a6b2e7f3d1ed1/LICENSE)다. 검토 및 문서 작성 과정에 활용했다. 엔진의 실행 중 적용되는 [Anti-Sycophancy 스킬](upstreams.md)은 별도 원본을 사용한다. 이번 작업에 신규 플러그인·훅·런타임 의존성을 추가하지 않았다.

| 우선 검토 스킬 | 활용과 판단 |
| --- | --- |
| `research` | **적용.** 평가와 메모리·프로토콜 조사를 독립 작업에 분배하고, 공식 소스·명세·논문을 근거로 이 문서에 통합했다. |
| `handoff`, `writing-for-agents` | **적용.** 다음 세션의 작업 맥락, 고정 SHA, 실행 기록, 미확인 사항을 [공통 현황](../PROJECT_STATUS.md)에 모았다. Codex·Claude Code·Gemini CLI의 루트 시작 문서에 읽기 지침을 연결했다. [Codex](https://developers.openai.com/codex/guides/agents-md) · [Claude Code](https://code.claude.com/docs/en/memory) · [Gemini CLI](https://geminicli.com/docs/cli/gemini-md/) |
| `diagnosing-bugs`, `tdd` | **P2에 적용 예정.** 기억 갱신 분기까지 실제로 도달하는 재현을 고정한 뒤 저장 ID와 근거 조회 같은 외부에서 확인 가능한 동작을 먼저 테스트한다. |
| `code-review` | **다음 변경에 적용 예정.** 요구 충족과 구현 품질을 독립적으로 검토하고 기존 평가와 새 실행 근거를 대조한다. |
| `grill-with-docs` | **조건부 활용.** 기존 지시로 정할 수 없는 기억 갱신 의미나 승인 경계가 생기면 문서·도메인 모델을 먼저 확인하고 필요한 결정만 묻는다. |
| `improve-codebase-architecture` | **구조 개선 보류.** 구조적 마찰이 재현되면 호출자와 변경 범위를 검토한다. 기존 Mem0와 LangGraph를 교체할 실행 근거는 확보되지 않았다. |

| 경로 | 검토한 전체 항목 | 프로젝트 적합성 |
| --- | --- | --- |
| engineering · 20 | ask-matt, code-review, codebase-design, diagnosing-bugs, domain-modeling, grill-with-docs, implement-spec, implement, improve-codebase-architecture, pr, prototype, research, retro, setup-matt-pocock-skills, tdd, to-spec, to-tickets, triage, wayfinder, wizard | 우선 항목 외에는 의도 명세, 버그 분류, PR 검토에 조건부 활용. 설치·프로토타입·티켓 전환은 이번 범위에 필요하지 않았다. |
| in-progress · 9 | chief-of-staff, claude-handoff, loop-me, perfect-docs, setup-ts-deep-modules, software-factory, writing-beats, writing-fragments, writing-shape | 실험적 자동화, 특정 도구 설정, 문서 형식 중심. 기존 체크포인트나 공통 현황을 대체할 필요가 없었다. |
| misc · 4 | git-guardrails-claude-code, migrate-to-shoehorn, scaffold-exercises, setup-pre-commit | CLI 훅·스택 이전·교육 작업용. 현행 Git과 테스트를 유지한다. |
| productivity · 7 | grill-me, grilling, handoff, teach, to-questionnaire, wait-what, writing-for-agents | 인계와 공통 지침에 적용. 요구 확인과 대화 보조 도구는 실제 모호성이 생길 때 선택한다. |

GitHub MCP는 기존 저장소와 업스트림 소스를 읽고 변경을 기록하는 개발 도구로 활용했다. 엔진 외부의 MCP 서버 연결이나 세 가지 CLI에서의 실제 자동 로드 테스트는 이번 조사 범위에 포함하지 않았다.

## 데이터로 결정할 순서

1. **P2 기억 갱신을 우선 판정한다.** `Pipeline._persist`의 교체 후보는 동일 출처, 변경 문서, 기존 기록 1건과 승인 후보 1건 조건으로 선택된다. 주장의 의미적 동일성은 이 선택 조건에 없다. 실제 Mem0에 동일 출처의 별개 사실을 넣고 각각 조회 가능함을 확인한다. 동일 사실의 수정, 비활성·오래된 근거, 이전 AI의 오염 기억, 불완전한 업무, 재시도 시 중복 쓰기를 한 세트에서 대조한다. 실제 모델이 새 사실을 승인하지 못하면 교체 분기를 검증한 것으로 처리하지 않는다. [교체 경로](../trust_engine/integration.py) · [메모리 구현](../trust_engine/memory.py)
2. **기억 격리와 검증기의 효과를 분리한다.** 현재 `PARTIAL` 격리는 보존한다. 저장 허용 후보를 따로 검토할 때 정상 기억 보존, 오염 쓰기, 오염 조회·인계, 후속 완료를 분리 계측한다. 독립 검증을 통과한 사실만 저장할 수 있는지 확인하고, 확인되지 않은 요구사항은 작업 상태에 남긴다.
3. **P3 독립 평가를 고정한다.** 출처·버전·분할·채점 규칙을 실행 전에 확정한다. 근거 일치, 한국어·영어 답변 가능성, 사용자 압박은 공개 후보를 우선 활용한다. 다중 사실 기억과 프로젝트 범위, 장문, 문서 내 지시문 무시, 외부 제출 미완료 상태, 중단 복구는 프로젝트 전용 합성 사례로 평가한다. 기존 16/6은 회귀 자료로 유지한다.
4. **P4 병목을 측정한다.** 생성, MiniCheck, 리뷰어, 임베딩, 저장, 전체 경과 시간을 구분한다. 최적화 전후의 오승인, 정상 답변 거부, 보류, 기억 보존, 인계 완료, 호출·시간을 같은 조건에서 비교한다. 먼저 확실한 중복 호출을 찾고, 기록 재생이나 경량 검증기는 별도 실험으로 분리한다.
5. **P5 제공자와 프로토콜은 요구를 확인한 뒤 결정한다.** GitHub/Codex 개발 작업, Claude·Gemini의 교차 검토, 엔진의 모델 호출 및 외부 인계는 각각 다른 검증 항목이다. 실제 제공자 회귀에는 승인된 요금과 실행 조건을 기록한다.

코드·모델·데이터의 배포 권리는 [공개 이력 점검](public-repository-audit.md)과 [기술별 라이선스](upstreams.md)를 참조한다. 라벨이 확인되지 않은 원천 데이터와 실행 산출물은 업로드하기 전에 권리를 확인한다.

## 조사 결과를 작업에 적용하는 순서

| 단계 | 먼저 재사용할 기술과 결과 | 다음 확인 |
| --- | --- | --- |
| P0 | 기존 Gitleaks와 공개 이력 점검 기록. 검증 환경의 Python 패키지 메타데이터로 라이선스 검토 대상을 수집했다. | Actions 및 개인정보 검수 범위를 확인하고, 실제 배포 대상의 권리와 프로젝트 코드 라이선스를 결정한다. [추가 점검 결과](public-repository-audit.md#follow-up-using-the-existing-audit-tools) |
| P1 | 기존 LangGraph 회귀와 Ollama 실모델 로그, Matt Pocock의 실패 재현·테스트 절차. | 이미 확인한 P1 결과를 유지하고, 재현된 새 결함만 같은 절차로 확인한다. |
| P2 | Mem0의 저장·검색·갱신과 LangGraph 체크포인트를 그대로 사용한다. LongMemEval의 갱신·시점·보류 유형을 기존 인계 시나리오에 적용한다. | 실제 Mem0에서 동일 사실 갱신과 별개 사실 추가를 대조한다. 시간 검색 한계가 관찰될 때 Graphiti를 비교한다. |
| P3 | 기존 러너에 KLUE-MRC, SQuAD 2.0, SycophancyEval 사례를 연결할 수 있는지 규모를 제한해 점검한다. | 사용 조건과 독립 분할을 확정한 뒤 로컬 모델로 실행한다. |
| P4 이후 | 기존 Ollama 계측을 먼저 활용한다. Promptfoo나 외부 교환 프로토콜은 현재 실행 경로가 충족하기 어려운 요구가 확인될 때 적용 후보로 올린다. | 동일 기준으로 품질·비용을 비교하고 외부 호출 조건을 확인한다. |
