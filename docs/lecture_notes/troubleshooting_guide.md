# 트러블슈팅 가이드 & 수강생 FAQ

1. **OpenAI/Tavily/LangFuse API 키 미설정 시 동작**
   - `agent_core`는 API 키가 없거나 더미 값(`sk-your-...`)일 때 자동으로 오프라인 스텁/로컬 YAML 폴백으로 동작하도록 설계되어 있습니다.
2. **LangFuse Self-Hosted 접속 불가 (`ConnectionError`)**
   - `make langfuse-up`으로 Docker 스택(`localhost:3000`)을 먼저 기동하세요.
   - 원격 프롬프트 조회 실패 시 `PromptLoader`가 자동으로 `src/agent_core/prompts/templates/*.yaml`을 로드합니다.
3. **기존 `withRAGs` / `multiagent` 정리 사항**
   - 52MB 원본 CSV 대신 100건 경량 샘플(`datas/sample_wine_subset.csv`)을 사용합니다.
   - `0바이트` 파일 및 제어문자(`\x08`)가 포함된 파일명은 모두 제거·정규화되었습니다.
