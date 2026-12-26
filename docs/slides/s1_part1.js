(function () {
  const { beforeAfter, cmdWin, vizLayout, buildLabSlide } = UI;

  // =========================================================================
  // Ch.01 (3 Slides): Principle -> Architecture/Viz -> Hands-on Lab
  // =========================================================================
  DECK.slide({
    id: 'ch01-principle',
    part: 'p1',
    chap: 'Ch.01 LangChain 코어 (1/3)',
    theme: 'white',
    title: '모델 추상화, RunnableLambda 산식 분리, json_schema 구조화 출력',
    notes: '급여 곱셈은 순수 Python 산식 엔진(RunnableLambda)이 1원 단위로 수행하고, LLM은 PayrollAuditReport(json_schema)로 해설만 작성합니다.',
    build(el, A) {
      beforeAfter(el, A, {
        kicker: 'PART 1 · CH.01 LANGCHAIN CORE · PRINCIPLE',
        heading: '<span class="hr">LLM 암산·단일 벤더</span> &rarr; <span class="hl">RunnableLambda + init_chat_model</span>',
        h: 455,
        before: {
          title: '프롬프트로 수당 곱셈과 자유 텍스트 응답 요청',
          items: [
            '• <b>자리올림 환각:</b> 연장 1.5배·휴일 2.0배 복합 수식에서 단 10원 오차도 임금체불 분쟁',
            '• <b>컨텍스트 폭주:</b> 멀티턴 상담 이력이 누적되며 토큰 한도 초과 및 벤더 종속 발생',
          ],
        },
        after: {
          title: 'Tool-First 파이프(|) + trim_messages(1500)',
          viz: [['Ch.01 시각화', 'viz/ch01_langchain_core.html']],
          items: [
            '• <b>산식·해설 분리:</b> <code>calc_overtime_pay</code> | <code>PayrollAuditReport(json_schema)</code>',
            '• <b>공급자·메모리:</b> <code>init_chat_model</code> 전환 + <code>trim_messages(1500)</code>',
          ],
        },
        abbr: [['LCEL', 'LangChain Expression Language'], ['PII', 'Personally Identifiable Information']],
      });
      cmdWin(el, A, {
        y: 695, h: 230, title: 'Ch.01 실행 & pytest 검증 (10건 급여 100% 일치)',
        lines: [
          ['uv run python -m chapters.ch01_langchain_core.chain_payroll', '수당 검산 CLI & HTML 생성'],
          ['uv run pytest chapters/ch01_langchain_core/test_ch01.py -v', '급여 10건 스키마·금액 100% 일치'],
        ],
      });
    },
  });

  DECK.slide({
    id: 'ch01-arch',
    part: 'p1',
    chap: 'Ch.01 아키텍처 & 시각화 (2/3)',
    theme: 'paper',
    title: '구조화 파이프(|)와 컨텍스트 트리밍 흐름 시각화',
    notes: '입력 검증, 산식 계산(Python), JSON 스키마 해설(LLM), 1500토큰 컨텍스트 트리밍이 어떻게 분리되는지 확인합니다.',
    build(el, A) {
      vizLayout(el, A, {
        kicker: 'PART 1 · CH.01 ARCHITECTURE & VIZ',
        heading: '<span class="hb">LCEL 파이프</span>와 컨텍스트 트리밍 흐름',
        href: 'viz/ch01_langchain_core.html',
        iframeTitle: 'Ch.01 LangChain 코어 시각화',
        bullets: [
          '• <b>계산은 코드가:</b> <code>shared/payroll_engine.py</code>에서 1원 단위 확정',
          '• <b>해설은 LLM이:</b> <code>json_schema</code> 계약으로 스키마 오류 차단',
          '• <b>컨텍스트 예산:</b> <code>trim_messages(1500)</code>로 토큰 폭주 방지',
          '• <b>멀티 벤더:</b> <code>init_chat_model</code>로 OpenAI·Claude·vLLM 교체',
        ],
        cmds: [
          'uv run python -m chapters.ch01_langchain_core.chain_payroll',
          'uv run pytest chapters/ch01_langchain_core/test_ch01.py -v',
        ],
        abbr: [['LCEL', 'LangChain Expression Language']],
      });
    },
  });

  DECK.slide({
    id: 'ch01-lab',
    part: 'p1',
    chap: 'Ch.01 실습 (3/3)',
    theme: 'white',
    title: '실습: PayrollAuditReport 파이프 체인 구현',
    notes: 'A 키를 누르면 모범 답안(파일 트리 + 핵심 코드)이 토글됩니다.',
    build(el, A) {
      buildLabSlide(el, A, {
        id: 'lab-ch01',
        kicker: 'PART 1 · CH.01 HANDS-ON LAB',
        heading: '실습: <span class="hb">RunnableLambda</span> + <span class="hl">json_schema</span> 체인',
        missionTitle: '급여 10건 1원 단위 일치 체인 완성하기',
        duration: '35분',
        steps: [
          '<code>init_chat_model</code> 로 OpenAI / Anthropic / 사내 <code>vLLM</code> 전환 팩토리 작성',
          '<code>RunnableLambda(calc_overtime_pay)</code> 와 <code>PayrollAuditReport(method="json_schema")</code> 연결',
          '<code>RunnableWithMessageHistory</code> + <code>trim_messages(max_tokens=1500)</code> 멀티턴 제한 검증',
        ],
        promptExamples: [
          '"chain_payroll.py를 실행해 연장·야간·휴일 3건의 구조화 리포트를 출력해 줘."',
          '"test_ch01.py로 급여 입력 10건이 산식 엔진과 1원 단위까지 일치하는지 테스트해 줘."',
        ],
        runCmd: 'uv run pytest chapters/ch01_langchain_core/test_ch01.py -v',
        answerType: 'Tree + Code',
        answerSummary: '핵심: 계산은 shared/payroll_engine.py가 확정하고 LLM은 JSON 스키마 해설만 생성합니다.',
        tree: `chapters/ch01_langchain_core/
├── README.md
├── chain_payroll.py
└── test_ch01.py`,
        codeCaption: 'chain_payroll.py 핵심 파이프',
        answerCode: `def build_payroll_audit_chain(provider: str = "openai"):
    chat_model = build_model_factory(provider=provider)
    structured_llm = chat_model.with_structured_output(
        PayrollAuditReport, method="json_schema"
    )
    return (
        RunnableLambda(_prepare_payroll_payload)
        | RunnableLambda(_to_structured_prompt)
        | structured_llm
    )`,
      });
    },
  });

  // =========================================================================
  // Ch.02 (3 Slides): Principle -> Architecture/Viz -> Hands-on Lab
  // =========================================================================
  DECK.slide({
    id: 'ch02-principle',
    part: 'p1',
    chap: 'Ch.02 단일 StateGraph (1/3)',
    theme: 'paper',
    title: 'StateGraph Tool-First, PostgresSaver, 100만 원 HITL interrupt()',
    notes: '100만 원 이상 고액 급여 정정은 에이전트가 자동 확정하지 않고 interrupt()로 정지해 HR 담당자의 Command(resume=...) 승인을 받습니다.',
    build(el, A) {
      beforeAfter(el, A, {
        kicker: 'PART 1 · CH.02 LANGGRAPH SINGLE AGENT · PRINCIPLE',
        heading: '<span class="hr">무제약 자율 실행</span> &rarr; <span class="hl">Tool-First + HITL interrupt()</span>',
        h: 455,
        before: {
          title: '자율 루프에 도구 선택과 고액 정산까지 일임',
          items: [
            '• <b>과도한 자율성:</b> 100만 원 초과 소급 정산을 사람 확인 없이 확정 안내',
            '• <b>휘발성 메모리:</b> 컨테이너 재시작 시 승인 대기 상태와 멀티턴 맥락 유실',
          ],
        },
        after: {
          title: 'parse → tool → hitl_gate → explain → mask',
          viz: [['Ch.02 시각화', 'viz/ch02_langgraph_single.html']],
          items: [
            '• <b>체크포인터 영속화:</b> <code>PostgresSaver</code>(로컬 <code>InMemorySaver</code> 폴백) + <code>thread_id</code>',
            '• <b>HITL 정지/재개:</b> 정정액 ≥ 100만 원 시 <code>interrupt()</code> 정지 → <code>Command(resume=...)</code>',
          ],
        },
        abbr: [['HITL', 'Human-in-the-Loop'], ['DB', 'Database']],
      });
      cmdWin(el, A, {
        y: 695, h: 230, title: 'Ch.02 실행 & HITL 재개 테스트',
        lines: [
          ['uv run python -m chapters.ch02_langgraph_single.graph_tool_first', '일반 vs 100만 원 초과 HITL 실행'],
          ['uv run pytest chapters/ch02_langgraph_single/test_ch02.py -v', '멀티턴 & Command(resume) 검증'],
        ],
      });
    },
  });

  DECK.slide({
    id: 'ch02-arch',
    part: 'p1',
    chap: 'Ch.02 아키텍처 & 시각화 (2/3)',
    theme: 'white',
    title: '단일 에이전트 상태 전이와 HITL 승인 분기 시각화',
    notes: 'parse_input -> tool -> hitl_gate 분기와 thread_id 체크포인트 영속화 구조를 확인합니다.',
    build(el, A) {
      vizLayout(el, A, {
        kicker: 'PART 1 · CH.02 ARCHITECTURE & VIZ',
        heading: '<span class="hb">StateGraph 상태 전이</span>와 HITL 승인 분기',
        href: 'viz/ch02_langgraph_single.html',
        iframeTitle: 'Ch.02 단일 StateGraph 시각화',
        bullets: [
          '• <b>Tool-First 파싱:</b> 현재 턴 입력 최우선, 생략 필드는 <code>thread_id</code> 계승',
          '• <b>영속 체크포인터:</b> 운영 <code>PostgresSaver</code> / 로컬 <code>InMemorySaver</code>',
          '• <b>고위험 게이트:</b> 정정액 ≥ 100만 원 시 <code>interrupt()</code> 즉시 중단',
          '• <b>PII 마스킹 노드:</b> 최종 응답 반환 전 민감정보 마스킹 강제',
        ],
        cmds: [
          'uv run python -m chapters.ch02_langgraph_single.graph_tool_first',
          'uv run pytest chapters/ch02_langgraph_single/test_ch02.py -v',
        ],
        abbr: [['HITL', 'Human-in-the-Loop']],
      });
    },
  });

  DECK.slide({
    id: 'ch02-lab',
    part: 'p1',
    chap: 'Ch.02 실습 (3/3)',
    theme: 'paper',
    title: '실습: interrupt() 고액 급여 정정 승인 및 Command(resume) 재개',
    notes: 'A 키를 누르면 graph_tool_first.py 핵심 코드와 테스트 트리가 토글됩니다.',
    build(el, A) {
      buildLabSlide(el, A, {
        id: 'lab-ch02',
        kicker: 'PART 1 · CH.02 HANDS-ON LAB',
        heading: '실습: <span class="hb">interrupt()</span> &amp; <span class="hl">Command(resume)</span>',
        missionTitle: '100만 원 이상 정정 요청의 승인/반려 루프 검증',
        duration: '35분',
        steps: [
          '<code>SingleAgentState</code> 에 <code>params</code>, <code>calc_result</code>, <code>is_high_risk</code>, <code>hr_approval</code> 정의',
          '<code>hitl_gate</code> 노드에서 정정액 ≥ 100만 원일 때 <code>interrupt(payload)</code> 로 실행 일시 정지',
          '동일 <code>thread_id</code> 로 <code>Command(resume={"approved": True/False})</code> 재개 결과 검증',
        ],
        promptExamples: [
          '"graph_tool_first.py를 실행해 일반 급여 질의와 100만 원 이상 HITL 정지 사례를 비교해 줘."',
          '"test_ch02.py로 승인(approve)과 반려(reject) 재개 경로가 모두 통과하는지 확인해 줘."',
        ],
        runCmd: 'uv run pytest chapters/ch02_langgraph_single/test_ch02.py -v',
        answerType: 'Tree + Code',
        answerSummary: '핵심: 체크포인터에 저장된 상태 덕분에 재시작 이후에도 동일 thread_id로 승인 재개가 가능합니다.',
        tree: `chapters/ch02_langgraph_single/
├── README.md
├── graph_tool_first.py
└── test_ch02.py`,
        codeCaption: 'graph_tool_first.py HITL 게이트',
        answerCode: `def hitl_gate(state: SingleAgentState) -> dict[str, Any]:
    if not state.get("is_high_risk"):
        return {"hr_approval": {"status": "auto_approved"}}
    decision = interrupt({
        "type": "hr_payroll_approval",
        "amount": state["calc_result"].get("calculated_amount", 0),
        "threshold": HITL_APPROVAL_THRESHOLD_KRW,
    })
    return {"hr_approval": decision}`,
      });
    },
  });

  // =========================================================================
  // Ch.03 (3 Slides): Principle -> Architecture/Viz -> Hands-on Lab
  // =========================================================================
  DECK.slide({
    id: 'ch03-principle',
    part: 'p1',
    chap: 'Ch.03 멀티 에이전트 (1/3)',
    theme: 'white',
    title: 'Router-Specialist Subgraphs + PolicyValidator 유리조건 우선 교정',
    notes: '사내 취업규칙 제14조(연장 1.2배)처럼 법정 기준(1.5배)보다 불리한 조항을 PolicyValidator가 감지해 재생성 루프(retry_count < 2)로 교정합니다.',
    build(el, A) {
      beforeAfter(el, A, {
        kicker: 'PART 1 · CH.03 MULTI-AGENT & VALIDATOR · PRINCIPLE',
        heading: '<span class="hr">사규 위법 조항 그대로 인용</span> &rarr; <span class="hl">PolicyValidator 교정 루프</span>',
        h: 455,
        before: {
          title: '사내 취업규칙 RAG 결과를 무검증 반환',
          items: [
            '• <b>강행법규 위반:</b> 취업규칙 제14조(연장 120%)나 제19조(신입 연차 5일 제한)를 그대로 안내',
            '• <b>책임 혼재:</b> 법령·사규·급여 로직이 한 프롬프트에 뒤섞여 디버깅 불가',
          ],
        },
        after: {
          title: '3대 전문가 서브그래프 + PolicyValidator',
          viz: [['Ch.03 시각화', 'viz/ch03_multi_agent.html']],
          items: [
            '• <b>Command 라우팅:</b> <code>router_node</code> → <code>labor_law</code> / <code>policy</code> / <code>payroll</code> 서브그래프',
            '• <b>유리조건 우선 검증:</b> 미달 시 <code>retry_count &lt; 2</code> 교정 재생성, 초과 시 HR 이관',
          ],
        },
        abbr: [['RAG', 'Retrieval-Augmented Generation']],
      });
      cmdWin(el, A, {
        y: 695, h: 230, title: 'Ch.03 실행 & 충돌 교정 테스트',
        lines: [
          ['uv run python -m chapters.ch03_multi_agent.supervisor_graph', '불리/유리 충돌 3종 시나리오 실행'],
          ['uv run pytest chapters/ch03_multi_agent/test_ch03.py -v', '법정 기준 교정 및 HR 이관 검증'],
        ],
      });
    },
  });

  DECK.slide({
    id: 'ch03-arch',
    part: 'p1',
    chap: 'Ch.03 아키텍처 & 시각화 (2/3)',
    theme: 'paper',
    title: 'Router-Specialist 서브그래프와 자기 교정 루프 시각화',
    notes: 'router_node에서 전문가 서브그래프로 분기한 뒤 PolicyValidator가 법정 기준과 대조해 교정하거나 HR에 에스컬레이션합니다.',
    build(el, A) {
      vizLayout(el, A, {
        kicker: 'PART 1 · CH.03 ARCHITECTURE & VIZ',
        heading: '<span class="hb">서브그래프 라우팅</span>과 자기 교정 루프',
        href: 'viz/ch03_multi_agent.html',
        iframeTitle: 'Ch.03 멀티 에이전트 시각화',
        bullets: [
          '• <b>관심사 분리:</b> 노동법·사내취업규칙·급여계산 3개 서브그래프 독립 구성',
          '• <b>동적 Command 전이:</b> 의도에 따라 <code>router_node</code>가 대상 노드 직접 지정',
          '• <b>유리조건 우선:</b> 야간 0.6배는 사규 유지, 연장 1.2배는 법정 1.5배 교정',
          '• <b>재시도 상한:</b> <code>retry_count &gt;= 2</code> 초과 시 무한루프 대신 HR 이관',
        ],
        cmds: [
          'uv run python -m chapters.ch03_multi_agent.supervisor_graph',
          'uv run pytest chapters/ch03_multi_agent/test_ch03.py -v',
        ],
        abbr: [['HR', 'Human Resources']],
      });
    },
  });

  DECK.slide({
    id: 'ch03-lab',
    part: 'p1',
    chap: 'Ch.03 실습 (3/3)',
    theme: 'white',
    title: '실습: PolicyValidator 충돌 교정 및 에스컬레이션 구현',
    notes: 'A 키를 누르면 supervisor_graph.py와 validator_node.py 핵심 코드를 확인할 수 있습니다.',
    build(el, A) {
      buildLabSlide(el, A, {
        id: 'lab-ch03',
        kicker: 'PART 1 · CH.03 HANDS-ON LAB',
        heading: '실습: <span class="hb">PolicyValidator</span> 유리조건 우선 교정',
        missionTitle: '사규-법령 충돌 자동 감지 및 2회 재시도 한도 검증',
        duration: '40분',
        steps: [
          '<code>router_node</code> 에서 <code>Command(goto=...)</code> 로 3개 전문가 서브그래프 분기 구현',
          '<code>policy_validator_node</code> 로 취업규칙 제14조(1.2배)·제19조(5일) 위반 탐지 및 피드백 생성',
          '<code>retry_count &gt;= 2</code> 시 <code>escalated_to_hr=True</code> 로 안전 종료되는지 테스트',
        ],
        promptExamples: [
          '"supervisor_graph.py를 실행해 연장 1.2배 충돌과 야간 0.6배 유리 조항의 최종 판정을 비교해 줘."',
          '"test_ch03.py로 재시도 한도 초과 시 HR 에스컬레이션 경로가 동작하는지 검증해 줘."',
        ],
        runCmd: 'uv run pytest chapters/ch03_multi_agent/test_ch03.py -v',
        answerType: 'Tree + Code',
        answerSummary: '핵심: 무한 재생성을 막기 위해 retry_count < 2 가드와 HR 에스컬레이션 출구를 반드시 둡니다.',
        tree: `chapters/ch03_multi_agent/
├── README.md
├── subgraphs.py
├── validator_node.py
├── supervisor_graph.py
└── test_ch03.py`,
        codeCaption: 'supervisor_graph.py 라우팅 & 통합',
        answerCode: `if escalated:
    explanation = mask_pii(
        f"[HR 담당자 에스컬레이션] 규정 검증 재시도 한도(2회) 초과로 "
        f"노무·HR 담당자에게 이관합니다. 사유: {feedback}"
    )
    requires_hr = True
else:
    explanation = mask_pii(str(domain_res.get("draft_explanation", "")))
    requires_hr = amount >= HITL_APPROVAL_THRESHOLD_KRW`,
      });
    },
  });
})();
