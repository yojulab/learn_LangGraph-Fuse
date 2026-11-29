# Ch 05. [전환 예제] 루프 엔지니어링 → LangGraph

1. **실무 문제 정의 (Why):** Python `while` 루프는 중간 상태 추적, 재개, 최대 반복 탈출 제어가 취약합니다.
2. **아키텍처 도식화 (Design):** `docs/architecture/loop_state_machine.mmd` (`generator` ↔ `evaluator` → `fallback`) 상태 머신을 설계합니다.
3. **Before → After 코드 전환 (Build):** `01_before_while_loop.py`를 `02_after_maker_checker_graph.py`와 `03_parallel_tot_send_api.ipynb`로 전환합니다.
4. **LangFuse 검증 (Verify):** `iteration_count`와 `fallback_mode` 전이를 검증합니다.
5. **트러블슈팅 & 체크리스트 (Operate):** 모든 순환 그래프에는 반드시 `max_iterations` 상한을 둡니다.
