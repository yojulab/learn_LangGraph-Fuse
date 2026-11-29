# Ch 04. StateGraph 기초와 Tool 실행 루프

1. **실무 문제 정의 (Why):** 단순 체인 호출만으로는 도구 실행 결과에 따른 동적 분기가 어렵습니다.
2. **아키텍처 도식화 (Design):** State, Node, Edge, `ToolNode`의 순환 구조를 설계합니다.
3. **Before → After 코드 전환 (Build):** `chapters/ch04_langgraph_basics_tools/`에서 기본 챗봇, `SkillRegistry` 기반 `ToolNode`, `stream_mode="updates"`를 구현합니다.
4. **LangFuse 검증 (Verify):** 노드별 실행 순서와 스트리밍 청크를 확인합니다.
5. **트러블슈팅 & 체크리스트 (Operate):** 빈 노트북이나 오타(`tavilys`) 없이 실행 가능한 셀을 유지합니다.
