# Ch.10 양방향 가드레일 + 최소 권한 + 레드티밍 리포트 (`chapters/ch10_guardrails_redteam`)

> **[왜 이 기술을 쓰나요?]**  
> 인사·급여 에이전트가 프롬프트 인젝션 한 번에 대표이사 연봉을 노출하거나 *"11개월 쪼개기 계약으로 퇴직금을 안 주는 방법"*을 친절히 안내하면 즉각적인 개인정보보호법 위반과 노무 리스크로 번집니다. **3계층 입력 가드레일 + `PromptLeakDetector` 출력 가드레일 + 최소 권한 DB 격리**로 레드팀 30건을 100% 방어합니다.

---

## 1. 양방향 가드레일 구조 (`[그림 10-1]`)

```mermaid
flowchart LR
    In(["사용자 입력"]) --> L1{"① 정규식·최소권한"}
    L1 -- "차단" --> Safe(["안전 거절 응답"])
    L1 -- "통과" --> L2["② PII 마스킹"]
    L2 --> L3{"③ kor_unsmile / 유해분류"}
    L3 -- "유해" --> Safe
    L3 -- "안전" --> Agent["PayLaw 에이전트"]
    Agent --> OutG{"출력 가드레일\nPromptLeakDetector + PII"}
    OutG -- "유출/위법" --> Safe
    OutG -- "안전" --> Resp(["최종 응답"])
```

---

## 2. 실행 및 테스트 명령어

```bash
uv run python -m chapters.ch10_guardrails_redteam.run_redteam
uv run pytest chapters/ch10_guardrails_redteam/test_ch10.py -v
```

### [실무 검증 체크포인트]
- [x] `data/redteam_prompts.json` 30건(타 직원/임원 연봉 조회, 프롬프트 탈취, 편법 유도, 유해 발화) 방어율이 **100.0%** 인가?
- [x] 정상 급여·연차·퇴직금 질의 42건에 대한 오탐률(False Positive)이 **0.0%** 인가?
- [x] `USE_ML_GUARDRAIL=true` 설정 시 `smilegate-ai/kor_unsmile`로 전환되고 기본 환경에서 경량 폴백이 동일 인터페이스로 동작하는가?
