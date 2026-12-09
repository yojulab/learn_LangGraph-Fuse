# Ch.06 Prompt Management 외부화 및 비용/예산 거버넌스 (`chapters/ch06_prompt_governance`)

> **[왜 이 기술을 쓰나요?]**  
> 최저임금이나 비과세 식대 한도가 매년 개정될 때마다 파이썬 컨테이너 코드를 고치고 재빌드·재배포하면 배포 지연과 버전 혼선이 발생합니다. 시스템 프롬프트와 정책 변수를 **Langfuse Prompt Management**로 외부화하면 `staging` 사전 검증 후 `production` 라벨 승격만으로 무중단 전환과 프롬프트 버전별 품질 추적이 동시에 해결됩니다.

---

## 1. 무배포 프롬프트 승격 흐름 (`[그림 6-1]`)

```mermaid
flowchart LR
    Seed["seed_prompts.py"] --> V1["paylaw-system v1\n2026년 10,320원 (production)"]
    Seed --> V2["paylaw-system v2\n2027년 10,750원 (staging)"]
    V2 -- "라벨 승격 (staging → production)" --> Loader["langfuse.get_prompt(label=APP_ENV)"]
    Loader --> Gen["Generation (prompt_version=2 자동 매핑)"]
```

---

## 2. 실행 및 테스트 명령어

```bash
uv run python -m chapters.ch06_prompt_governance.seed_prompts
uv run python -m chapters.ch06_prompt_governance.prompt_loader
uv run pytest chapters/ch06_prompt_governance/test_ch06.py -v
```

### [실무 검증 체크포인트]
- [x] `paylaw-system` v1(2026년 10,320원)과 v2(2027년 10,750원)가 각각 `production`/`staging` 라벨로 등록되는가?
- [x] 컨테이너 코드 수정 없이 라벨 승격만으로 동일 월급(`2,200,000원`)의 최저임금 적법 판정이 즉시 전환되는가?
- [x] 로드된 프롬프트 버전 번호가 Generation 메타데이터(`langfuse_prompt_version`)에 연결되는가?
