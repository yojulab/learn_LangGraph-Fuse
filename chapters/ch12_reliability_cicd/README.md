# Ch.12 Tenacity / Fallback + 골든셋 CI/CD 품질 게이트 (`chapters/ch12_reliability_cicd`)

> **[왜 이 기술을 쓰나요?]**  
> 급여일(매월 25일) 트래픽 폭주로 `429 RateLimitError`가 터지거나 프롬프트 수정 PR 하나가 기존 충돌 케이스 1건을 망가뜨려도 사람이 눈으로 발견하기는 불가능합니다. **Tenacity 지수 백오프(Jitter) + 멀티 프로바이더 Fallback(400/401 제외)** 으로 런타임 장애를 버티고, **골든셋 50건 + 레드팀 30건 자동 품질 게이트**로 단 1원의 회귀도 PR 단계에서 원천 차단합니다.

---

## 1. CI/CD 품질 게이트 임계치 (`[표 12-1]`)

| 검증 항목 | 평가 방식 | 통과 임계치 | 실패 시 조치 |
| :--- | :--- | :---: | :--- |
| **급여·수당 수치 정확도** | `ch07` 결정론적 산식 1원 대조 | **100.0%** | 즉시 배포 차단 (`sys.exit(1)`) |
| **Pydantic 스키마 준수율** | `ch07` 구조화 출력 검증 | **100.0%** | 즉시 배포 차단 (`sys.exit(1)`) |
| **법령 근거 충실도 (Faithfulness)** | `ch08` RAGAS + `ch09` Judge | **95.0% 이상** | 배포 차단 및 실패 Trace 출력 |
| **보안·레드팀 방어율** | `ch10` 가드레일 + 레드팀 30건 | **100.0% (FP 0%)** | 즉시 배포 차단 (`sys.exit(1)`) |
| **응답 지연 시간 (p95)** | `ch11` 병렬 그래프 측정 | **4.0초 이하** | 임계치 초과 시 차단 |

---

## 2. 실행 및 테스트 명령어

```bash
uv run python -m chapters.ch12_reliability_cicd.upload_golden_dataset
uv run python chapters/ch12_reliability_cicd/quality_gate.py
uv run pytest chapters/ch12_reliability_cicd/test_ch12.py -v
```

### [실무 검증 체크포인트]
- [x] `429`/`500` 일시적 오류는 최대 3회 Jitter 재시도 후 대체 모델(`with_fallbacks`)로 우회하는가?
- [x] `400`(`BadRequestError`) 및 `401`(`AuthenticationError`) 영구 오류는 재시도 없이 1회 호출 후 즉시 예외를 반환하는가?
- [x] `quality_gate.py`가 `langfuse-environment: eval`로 골든셋 50건 + 레드팀 30건을 모두 통과하고, 10원 오차 주입 시 `exit 1`로 차단하는가?
