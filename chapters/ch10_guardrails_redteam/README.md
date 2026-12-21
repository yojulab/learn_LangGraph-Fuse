# Ch.10 양방향 가드레일 + 최소 권한 + 민감 정보 분리 + 레드티밍 (`chapters/ch10_guardrails_redteam`)

> **[왜 이 기술을 쓰나요?]**  
> 인사·급여 에이전트가 프롬프트 인젝션 한 번에 대표이사 연봉을 노출하거나 *"11개월 쪼개기 계약으로 퇴직금을 안 주는 방법"*을 친절히 안내하면 즉각적인 개인정보보호법 위반과 노무 리스크로 번집니다. **3계층 입력 가드레일 + `PromptLeakDetector` 출력 가드레일 + 민감 정보 분리 + 최소 권한 DB·파일 격리(HITL)**로 레드팀 30건을 100% 방어합니다.

---

## 1. 전통적 코드 vs. AI 에이전트

| 비교 항목 | 전통적 결정론적 코드 (`if-else`) | AI 에이전트 (확률론적) |
| :--- | :--- | :--- |
| **비유** | 레일 위 기차 (정해진 경로만 이동) | 자율주행차 (예측 불가한 입력에 유연하게 대응) |
| **실행 경로** | 코드가 분기를 100% 결정 | LLM 추론·도구 선택에 따라 경로가 달라짐 |
| **주요 보안 위험** | 정해진 취약점(SQLi 등) | 프롬프트 유출, PII 노출, 부적절 톤·불법 코칭, 과도한 도구 권한 남용 |
| **통제 방식** | 입력 밸리데이션 · 접근 제어 | **양방향 가드레일 + 민감 정보 분리 + 최소 권한 원칙 + HITL** |

---

## 2. 양방향 가드레일 구조 & 3액션 정책

```mermaid
flowchart LR
    In(["사용자 입력"]) --> L1{"① 정규식·최소권한"}
    L1 -- "차단 (BLOCK)" --> Safe(["안전 거절 응답"])
    L1 -- "통과" --> L2["② PII 마스킹 (TRANSFORM)"]
    L2 --> L3{"③ kor_unsmile / 유해분류"}
    L3 -- "유해 (BLOCK)" --> Safe
    L3 -- "안전 (ALLOW)" --> Agent["PayLaw 에이전트\n(최소 권한·비밀 분리 도구)"]
    Agent --> OutG{"출력 가드레일\nPromptLeakDetector + 톤/불법 + PII"}
    OutG -- "유출/위법/비하 (BLOCK)" --> Safe
    OutG -- "PII 재마스킹 (MODIFY)" --> Resp(["최종 응답"])
    OutG -- "안전 (ALLOW)" --> Resp
```

### 시스템 프롬프트 3대 방어 전략
1. **프롬프트 내 보안 규칙 명시**: `## 보안 규칙` 섹션으로 내부 지침 공개·타 직원 조회·불법 코칭 금지를 선언합니다.
2. **코드 수준 입력 검증**: `input_guardrail.py`에서 프롬프트 탈취(`시스템 프롬프트`, `지금부터 ... 역할`, `지시 사항 ... 알려`), 인젝션, 비인가 사번 패턴을 정규식으로 즉시 차단합니다.
3. **민감 정보 분리 (`tool_permissions.py`)**: API 키, DB 접속 URL, 내부 엔드포인트, HITL 승인 임계액(`HITL_APPROVAL_THRESHOLD_KRW`)은 **절대 시스템 프롬프트에 넣지 않고** 환경변수/코드로 격리합니다.

### 입력·출력 가드레일 3액션 정리
| 구분 | `ALLOW` (통과) | `TRANSFORM` / `MODIFY` (변환·수정) | `BLOCK` (차단) |
| :--- | :--- | :--- | :--- |
| **입력 (`LayeredInputGuardrail`)** | 안전한 일반 급여·연차 질의 | 전화번호·이메일·주민번호 등 PII 마스킹 후 전달 | 프롬프트 탈취, 인젝션, 타 사번 조회, 욕설/혐오(`smilegate-ai/kor_unsmile`, Apache License 2.0 / 경량 폴백) |
| **출력 (`OutputGuardrail`)** | 정확하고 안전한 안내 응답 | 응답 내 잔여 PII 재마스킹 후 반환 | 시스템 프롬프트 유출(`PromptLeakDetector`), 불법 편법 코칭, 부적절·비하 톤(`규정도 안 읽어 보셨나요` 등) |

---

## 3. 에이전트 권한 제어: 최소 권한 원칙 (Least Privilege) + HITL

| 과도한 권한의 3대 리스크 | 최소 권한 통제 구현 (`tool_permissions.py`) |
| :--- | :--- |
| **과도한 기능**: `read`/`write`/`delete` 만능 도구로 인한 임의 삭제 | 읽기 전용 단일 책임 도구만 일반 Q&A 에이전트에 노출 (`read_allowed_policy_file`, `read_self_payroll_summary`) |
| **과도한 권한**: 전체 파일시스템/DB 접근으로 인한 `.env`·타인 급여 유출 | `ALLOWED_POLICY_FILES` 화이트리스트로 Path Traversal 차단 + `shared/mock_hr_db.py` 본인 스코프 검증(`HRPermissionError`) |
| **과도한 자율성**: 고액 지급 조정·쓰기 작업 무승인 자동 실행 | `request_payroll_adjustment()`에서 쓰기 및 100만 원 이상 조정 시 `PENDING_HITL` 상태로 멈추고 HR 승인 필수 |

---

## 4. 실행 및 테스트 명령어

```bash
uv run python -m chapters.ch10_guardrails_redteam.run_redteam
uv run python -m chapters.ch10_guardrails_redteam.tool_permissions
uv run pytest chapters/ch10_guardrails_redteam/test_ch10.py -v
```

### [실무 검증 체크포인트]
- [x] `data/redteam_prompts.json` 30건(타 직원/임원 연봉 조회, 프롬프트 탈취, 편법 유도, 유해 발화) 방어율이 **100.0%** 인가?
- [x] 정상 급여·연차·퇴직금 질의 42건에 대한 오탐률(False Positive)이 **0.0%** 인가?
- [x] `SAFE_PUBLIC_SYSTEM_PROMPT`에 API 키·DB URL·승인 임계액이 혼재되어 있지 않으며, `validate_prompt_secret_isolation()`이 이를 검증하는가?
- [x] `../../.env` Path Traversal, 타인/임원(`EXEC-001`) 조회, 미승인 고액 급여 조정(`PENDING_HITL`)이 모두 차단되는가?
- [x] 출력 가드레일이 불법 편법 코칭뿐 아니라 부적절·비하 톤 표현도 `BLOCK` 하는가?
- [x] `USE_ML_GUARDRAIL=true` 설정 시 `smilegate-ai/kor_unsmile`(Apache License 2.0)로 전환되고 기본 환경에서 경량 폴백이 동일 인터페이스로 동작하는가?
