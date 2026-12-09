# Ch.04 Zero-Code Langfuse AI Gateway 연동 및 표준 헤더 주입 (`chapters/ch04_langfuse_gateway`)

> **[왜 이 기술을 쓰나요?]**  
> 수십 개의 마이크로서비스 컨테이너마다 관측 SDK를 직접 설치·래핑하면 버전 충돌과 배포 결합도가 폭발합니다. **Zero-Code AI Gateway** 패턴은 앱 코드에 `import langfuse`를 단 한 줄도 넣지 않고 표준 OpenAI 클라이언트의 `base_url`과 `langfuse-*` 헤더만으로 중앙 `FULL` 모드 로깅과 거버넌스를 달성합니다.

---

## 1. 아키텍처 도식 (`[그림 4-1]`) 및 표준 헤더 규격 (`[표 4-1]`)

```mermaid
flowchart LR
    App["App Container\n(openai.OpenAI only)"] -- "OPENAI_BASE_URL +\nlangfuse-* headers" --> GW["Langfuse AI Gateway\n(:8080/openai/v1 · FULL)"]
    GW -- "Ingestion v4" --> LF["Langfuse v4 Server (:3000)"]
    GW -- "langfuse-trace-id\nlangfuse-observation-id" --> App
```

| HTTP 요청/응답 헤더 | 방향 | 제약 및 역할 |
| :--- | :---: | :--- |
| `langfuse-environment` | Request | `production` / `staging` / `dev` / `eval` 환경 격리 |
| `langfuse-tags` | Request | 쉼표 구분 태그 (`paylaw-guard,ch04-zero-code`) |
| `langfuse-metadata` | Request | JSON 직렬화 메타데이터 (**UTF-8 8 KiB 초과 시 즉시 차단**) |
| `langfuse-session-id` | Request | 런타임 멀티턴 상담 세션 그룹핑 |
| `langfuse-trace-id` / `langfuse-observation-id` | Response | `ch07` 외부 결정론적 검증기가 Score API를 역전송할 키 |

---

## 2. 실행 및 테스트 명령어

```bash
uv run python -m chapters.ch04_langfuse_gateway.gateway_client
uv run pytest chapters/ch04_langfuse_gateway/test_ch04.py -v
```

### [실무 검증 체크포인트]
- [x] `gateway_client.py` AST 분석 결과 `langfuse` 패키지 import가 0건인가?
- [x] `langfuse-metadata`가 8 KiB를 초과할 때 네트워크 전송 전 `ValueError`로 방어하는가?
- [x] Gateway `FULL` 수집 모드에서 PII 마스킹된 입출력 원문과 응답 헤더 `langfuse-trace-id`가 정상 반환되는가?
