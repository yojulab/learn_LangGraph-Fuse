# Ch 11. [캡스톤] 정량 평가와 서비스 배포

1. **실무 문제 정의 (Why):** 정성적 눈대중 테스트만으로는 프롬프트/모델 변경 시 회귀를 막을 수 없습니다.
2. **아키텍처 도식화 (Design):** Golden Dataset → 자동 평가(`run_langfuse_experiment.py`) → FastAPI SSE + Streamlit + Docker 통합 스택을 구성합니다.
3. **Before → After 코드 전환 (Build):** `chapters/ch11_eval_and_deployment/`의 `evals/`와 `service/`를 구현합니다.
4. **LangFuse 검증 (Verify):** 실험(Experiment) 점수와 사용자 피드백 Score(`/feedback`)를 추적합니다.
5. **트러블슈팅 & 체크리스트 (Operate):** `docs/lecture_notes/production_checklist.md` 점검 후 `make prod-up`으로 배포합니다.
