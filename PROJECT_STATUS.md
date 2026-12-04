# AI TRUST ENGINE 개발 현황

기존 기술로 해결 가능한 문제는 재사용한다. 검증되지 않은 답변이 공유 기억에 저장되고, 다음 AI의 업무로 전파되는 문제를 줄이는 데 개발을 집중한다.

프로젝트는 비상업용으로만 운영한다. 외부 코드, 모델, 데이터는 각각의 사용 및 재배포 조건을 따른다.

## 작업 시작 전

- 작업 대상은 [개선 브랜치와 PR #1](https://github.com/chaja1830/ai-trust-engine/pull/1)이다. 최신 HEAD와 Actions 실행 SHA를 확인한다. 먼저 이 문서와 관련 원본 로그를 읽고, 대상 기능이 이미 해결됐는지 소스로 확인한다.
- 기존 코드와 실행 기록을 보존한다. 새 구조는 실제 결함을 재현하고 기술 비교를 마친 뒤 검토한다. 모의 테스트, 실제 모델 실행, 독립 성능 평가를 구분한다. 평가용 데이터와 채점 기준은 실행 전에 고정한다.
- 사용자 승인 없이 main에 병합하거나 유료 API를 호출하지 않는다. Claude API를 전제로 작업하지 않는다. Gemini API는 기본 비활성화 상태다. 사용자 대화, 실제 업무 데이터, 토큰, 실행 환경 비밀정보는 저장소에 기록하지 않는다.
- 결과를 공유할 때 구현 SHA, 실행 모델 및 명령, 원본 로그, 실패와 미확인 사항을 남긴다. 초안 작성과 외부 제출을 구분한다.

## 현재 구현

| 기술 | 역할과 선정 이유 | 확인된 한계 |
| --- | --- | --- |
| Bespoke-MiniCheck 7B | Ollama에서 제공된 문서와 주장 사이의 근거 일치를 검사한다. 기존 검증기와 재현 기록을 유지한다. | 실제 세계의 참·거짓이나 질문 관련성은 별도 판단이 필요하다. 가중치 CC BY-NC 4.0. |
| Anti-Sycophancy 2.0.0 | [mskadu의 MIT 스킬](https://github.com/mskadu/opencode-agent-skills/tree/main/skills/anti-sycophancy)을 생성 모델의 시스템 메시지에 적용한다. | 프롬프트 정책이다. 일반적인 동조 감소는 입증되지 않았다. |
| Mem0 2.2.1 및 로컬 Qdrant 1.20.0 | 검증된 주장을 프로젝트 범위와 출처 정보로 저장·검색한다. 기존 메모리 ID 유지와 문서 갱신에 활용한다. | 같은 출처가 여러 사실을 포함할 때 정확한 갱신 대상을 찾는 정책은 추가 검증이 필요하다. |
| LangGraph 1.2.25 및 SQLite 체크포인터 3.1.3 | 실행 상태, 지시사항, 미완료 업무를 보존하고 후속 노드를 재개한다. | 외부 제출 완료는 저장된 상태명만으로 증명할 수 없다. |
| 엔진의 근거 검증 정책 | 질문 관련성, 유효 출처, 충돌 및 우선순위, 확인된 요구사항을 검토한다. 기술 오류를 구분하고 검증 실패 기억을 격리한다. | 독립 평가, 한국어, 다중 사실 갱신, 배포 환경 검증이 남아 있다. |

[정확한 패키지 및 모델 버전과 라이선스](docs/upstreams.md) · [기존 통합 상태](docs/integration-status.md) · [공개 이력 점검](docs/public-repository-audit.md)

## 확인한 실행 기록

P1 코드 기준은 [0145b7e](https://github.com/chaja1830/ai-trust-engine/commit/0145b7e6c67bd9b7fdc9064c1745912f7072445a)이다. 이 조사에서 확인한 직전 브랜치 HEAD는 [ac7fbcc](https://github.com/chaja1830/ai-trust-engine/commit/ac7fbcc88526f038a1bd983963a697f6bdc79229)이다. 이전 기록은 [교차 검토 후속 결과](docs/cross-review-status.md)에 실렸다.

| 검증 | 결과 | 원본 |
| --- | --- | --- |
| 기존 합성 답변 회귀 | 기본 7/16, Anti-Sycophancy 12/16, MiniCheck 추가 13/16, 개선 엔진 16/16. 개선 엔진은 보류 6/6, 오승인 0/10, 정확한 상태 분류 15/16. f10은 올바르게 보류했으나 사유 상태가 예상과 달랐다. | [전체 답변](docs/evidence/cross-review-answer-full.json), [f4·f15](docs/evidence/cross-review-f4-f15.json) |
| 기존 합성 인계 회귀 | 개선 엔진 6/6 완료, 부적절한 기억 전달 0/6. 과거 짝지은 비교에서 기존 방식 6/6 완료, 부적절한 기억 전달 3/6. | [h3–h5](docs/evidence/cross-review-handover-h3-h5.json), [h6–h8](docs/evidence/cross-review-handover-h6-h8.json), [비교 기록](docs/workflow-review-fix.md) |
| 실제 로컬 통합 및 컨텍스트 | Qwen → Llama 21/21. 실제 Ollama에서 긴 입력 거부와 출력 길이 제한 탐지 확인. | [통합 로그](docs/evidence/cross-review-smoke.json), [컨텍스트 로그](docs/evidence/cross-review-context.json) |
| 호출과 시간 | 답변 회귀에서 MiniCheck 적용 방식 30회·131.4초, 개선 엔진 43회·267.4초. 계측된 모델 호출 시간 합계다. | [전체 답변](docs/evidence/cross-review-answer-full.json) |
| 이번 문서 검토 | 기존 단위 테스트 41/41. 신규 실모델 실행, 공개 데이터셋 실행 또는 성능 측정은 하지 않았다. | `python -m unittest discover -s tests -q` |

위 합성 사례는 기존 회귀로 유지한다. 독립 홀드아웃의 일반화 성능은 미확인이다. 개선 브랜치의 [이전 Actions 실행](https://github.com/chaja1830/ai-trust-engine/actions/runs/47263374817)은 취소됐으며 위 로컬 로그와 별개다.

## 외부 AI 연동 상태

| 대상 | 엔진 실행과 개발 작업 |
| --- | --- |
| GPT / ChatGPT | 프로젝트 검토와 개발에 사용됐다. OpenAI API 런타임 연결과 ChatGPT 앱의 공유 기억 연동은 미구현이다. |
| Claude | 사용자 제공 교차 검토 자료를 분석했다. Claude API 런타임은 미구현이다. |
| Gemini | 선택형 API 런타임이 있다. [기존 Qwen → Gemini 재실행 성공](https://github.com/chaja1830/ai-trust-engine/actions/runs/47190725130/job/144794230206)은 이전 구현 SHA의 결과다. P1 최신 코드로 API를 재검증하지 않았다. |
| 로컬 모델 | Qwen → Llama 실제 실행 기록이 있다. Codex·Claude Code·Gemini CLI 시작 지침에서 이 문서를 안내한다. 소비자 앱에 문서나 기억이 자동 동기화되는 기능은 없다. |

## 다음 작업

1. **P0 공개 조건.** 현재 범위의 코드·Actions 로그·공개 평가 자료 점검과 검증 환경 의존성 58개의 라이선스 출처 확인을 기록했다. 프로젝트 소스 재사용 허용 범위와 라이선스 선택은 사용자 결정이 필요하다. [P0 점검 결과](docs/public-repository-audit.md#p0-current-branch-review)
2. **P1 회귀 보존.** 기존 16개 답변과 6개 인계 기록은 비교 기준으로 유지한다.
3. **P2 기억 갱신.** 같은 출처의 별개 사실이 이전 ID를 덮는 문제를 실제 로컬 모델과 Mem0로 재현하고 수정했다. 수정 뒤 별개 사실은 새 ID, 동일 사실 정정은 기존 ID를 받았다. 오래된 근거의 현재 조회 제외와 외부 제출 대기 유지도 확인했다. 단위 44/44, 로컬 통합 21/21, 기존 인계 회귀 6/6을 통과했다. PARTIAL 저장 정책, 다중 사실 자동 갱신, 절제 실험은 남아 있다. [코드·실행 기록](docs/p2-memory-revisions.md)
4. **P3 독립 평가.** 공개 평가의 라이선스와 데이터 중복을 확인한 뒤 근거 일치, 한·영 답변 가능성, 사용자 압박을 평가한다. 기억 갱신, 인계, 완료 오판은 고정한 프로젝트 전용 사례로 검증한다.
5. **P4 비용 계측.** 단계별 시간과 호출을 우선 분리한다. 기존 품질 회귀와 정상 기억 보존을 유지할 수 있을 때만 중복 호출이나 모델 교체를 검토한다.
6. **P5 외부 연결.** 실제 독립 프로세스나 외부 도구의 요구가 생기면 MCP와 A2A의 적용 범위를 검토한다. Claude·Gemini API 사용과 과금은 별도 승인 조건을 따른다.

[기존 기술 비교, 스킬 사용 및 단계별 판정 기준](docs/technology-review.md)
