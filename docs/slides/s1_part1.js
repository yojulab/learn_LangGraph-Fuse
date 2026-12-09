(function () {
  const { beforeAfter, cmdWin, buildLabSlide } = UI;

  // Ch.01 원리 & 실습
  DECK.slide({
    id: 'ch01-principle',
    part: 'p1',
    chap: 'Ch.01 LangChain 코어',
    theme: 'white',
    title: 'Ch.01 모델 추상화, RunnableLambda 산식 분리, json_schema 구조화 출력',
    notes: '급여 곱셈은 순수 Python 산식 엔진(RunnableLambda)이 1원 단위로 수행하고, LLM은 PayrollAuditReport(json_schema)로 해설만 작성합니다.',
    build(el, A) {
      beforeAfter(el, A, {
        kicker: 'PART 1 · CH.01 LANGCHAIN CORE',
        heading: 'Ch.01: <span class="hr">LLM 암산·단일 벤더</span> &rarr; <span class="hl">RunnableLambda + init_chat_model</span>',
        h: 440,
        before: {
          title: '프롬프트로 수당 곱셈과 자유 텍스트 응답 요청',
          items: [
            '• <b>자리올림 환각:</b> 연장 1.5배·휴일 8h 초과 2.0배 복합 수식에서 단 10원 오차도 임금체불 분쟁',
            '• <b>컨텍스트 폭주:</b> 멀티턴 상담 이력이 누적되며 토큰 한도 초과 및 벤더 종속 발생',
          ],
        },
        after: {
          title: 'Tool-First 파이프(|) + trim_messages(1500)',
          viz: [['Ch.01 시각화', 'viz/ch01_langchain_core.html']],
          items: [
            '• <b>산식·해설 분리:</b> <code>RunnableLambda(calc_overtime_pay) | with_structured_output(PayrollAuditReport, method="json_schema")</code>',
            '• <b>공급자 전환 &amp; 메모리:</b> <code>init_chat_model</code>(OpenAI/Anthropic/vLLM) + <code>trim_messages(max_tokens=1500)</code>',
          ],
        },
        abbr: [['LCEL', 'LangChain Expression Language'], ['PII', 'Personally Identifiable Information']],
      });
      cmdWin(el, A, {
        y: 680, h: 245, title: 'Ch.01 실행 & pytest 검증 (10건 급여 100% 일치)',
        lines: [
          ['uv run python -m chapters.ch01_langchain_core.chain_payroll', '수당 검산 CLI & HTML 생성'],
          ['uv run pytest chapters/ch01_langchain_core/test_ch01.py -v', '급여 10건 스키마·금액 100% 일치'],
        ],
      });
    },
  });

  DECK.slide({
    id: 'ch01-lab',
    part: 'p1',
    chap: 'Ch.01 실습',
    theme: 'paper',
    title: 'Ch.01 실습: PayrollAuditReport 파이프 체인 구현',
    notes: 'A 키를 누르면 모범 답안(파일 트리 + 핵심 코드)이 토글됩니다.',
    build(el, A) {
      buildLabSlide(el, A, {
        id: 'lab-ch01',
        kicker: 'PART 1 · CHAPTER 01 HANDS-ON',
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

  // Ch.02 원리 & 실습
  DECK.slide({
    id: 'ch02-principle',
    part: 'p1',
    chap: 'Ch.02 단일 StateGraph',
    theme: 'white',
    title: 'Ch.02 StateGraph Tool-First, PostgresSaver, 100만 원 HITL interrupt()',
    notes: '100만 원 이상 고액 급여 정정은 에이전트가 자동 확정하지 않고 interrupt()로 정지해 HR 담당자의 Command(resume=...) 승인을 받습니다.',
    build(el, A) {
      beforeAfter(el, A, {
        kicker: 'PART 1 · CH.02 LANGGRAPH SINGLE AGENT',
        heading: 'Ch.02: <span class="hr">무제약 자율 실행</span> &rarr; <span class="hl">Tool-First + HITL interrupt()</span>',
        h: 440,
        before: {
          title: '자율 루프에 도구 선택과 고액 정산까지 일임',
          items: [
            '• <b>과도한 자율성:</b> 100만 원 초과 소급 정산을 사람 확인 없이 확정 안내',
            '• <b>휘발성 메모리:</b> 컨테이너 재시작 시 승인 대기 상태 유실',
          ],
        },
        after: {
          title: 'parse → tool → hitl_gate → explain → mask',
          viz: [['Ch.02 시각화', 'viz/ch02_langgraph_single.html']],
          items: [
            '• <b>체크포인터 영속화:</b> <code>PostgresSaver</code>(로컬 테스트 <code>InMemorySaver</code> 자동 폴백) + <code>thread_id</code>',
            '• <b>HITL 정지/재개:</b> 정정액 ≥ 100만 원 시 <code>interrupt()</code> 정지 → <code>Command(resume=...)</code> 재개',
          ],
        },
        abbr: [['HITL', 'Human-in-the-Loop'], ['DB', 'Database']],
      });
      cmdWin(el, A, {
        y: 680, h: 245, title: 'Ch.02 실행 & HITL 재개 테스트',
        lines: [
          ['uv run python -m chapters.ch02_langgraph_single.graph_tool_first', '일반 vs 100만 원 초과 HITL 실행'],
          ['uv run pytest chapters/ch02_langgraph_single/test_ch02.py -v', '멀티턴 & Command(resume) 검증'],
        ],
      });
    },
  });

  // Ch.03 원리 & 실습
  DECK.slide({
    id: 'ch03-principle',
    part: 'p1',
    chap: 'Ch.03 멀티 에이전트',
    theme: 'paper',
    title: 'Ch.03 Router-Specialist Subgraphs + PolicyValidator 유리조건 우선 교정',
    notes: '사내 취업규칙 제14조(연장 1.2배)처럼 법정 기준(1.5배)보다 불리한 조항을 PolicyValidator가 감지해 재생성 루프(retry_count < 2)로 교정합니다.',
    build(el, A) {
      beforeAfter(el, A, {
        kicker: 'PART 1 · CH.03 MULTI-AGENT & VALIDATOR',
        heading: 'Ch.03: <span class="hr">사규 위법 조항 그대로 인용</span> &rarr; <span class="hl">PolicyValidator 교정 루프</span>',
        h: 440,
        before: {
          title: '사내 취업규칙 RAG 결과를 무검증 반환',
          items: [
            '• <b>강행법규 위반:</b> 취업규칙 제14조(연장 120%)나 제19조(신입 연차 5일 제한)를 그대로 직원에게 안내',
            '• <b>책임 혼재:</b> 법령·사규·급여 로직이 한 프롬프트에 뒤섞여 디버깅 불가',
          ],
        },
        after: {
          title: '3대 전문가 서브그래프 + PolicyValidator',
          viz: [['Ch.03 시각화', 'viz/ch03_multi_agent.html']],
          items: [
            '• <b>Command 라우팅:</b> <code>router_node</code> → <code>labor_law</code> / <code>policy</code> / <code>payroll</code> 서브그래프',
            '• <b>유리조건 우선 검증:</b> 법정 기준 미달 시 <code>retry_count &lt; 2</code> 교정 재생성, 초과 시 HR 에스컬레이션',
          ],
        },
        abbr: [['RAG', 'Retrieval-Augmented Generation']],
      });
      cmdWin(el, A, {
        y: 680, h: 245, title: 'Ch.03 실행 & 충돌 교정 테스트',
        lines: [
          ['uv run python -m chapters.ch03_multi_agent.supervisor_graph', '불리/유리 충돌 3종 시나리오 실행'],
          ['uv run pytest chapters/ch03_multi_agent/test_ch03.py -v', '법정 기준 교정 및 HR 이관 검증'],
        ],
      });
    },
  });
})();
