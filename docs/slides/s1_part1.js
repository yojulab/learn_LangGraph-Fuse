(function () {
  const { title, card, abbr, beforeAfter, cmdWin, buildLabSlide } = UI;

  // Ch.01 원리 & 개선
  DECK.slide({
    id: 'ch01-principle',
    part: 'p1',
    chap: 'Ch.01 원리 · 개선',
    theme: 'white',
    title: 'Ch.01 원리와 개선: LLM 암산 → RunnableLambda 산식 분리 + 공급자 추상화',
    notes: '급여 곱셈을 LLM 토큰 생성에 맡기면 자리올림 환각이 발생합니다. 계산은 파이썬 RunnableLambda가 1원 단위로, 해석은 LLM이 구조화 JSON으로 분리합니다. 민감 급여 데이터는 .env.local 한 줄로 사내 vLLM으로 교체합니다.',
    build(el, A) {
      beforeAfter(el, A, {
        kicker: 'PART 1 · CH.01 PRINCIPLE & IMPROVEMENT',
        heading: '원리와 개선: <span class="hr">LLM 암산·단일 벤더</span> &rarr; <span class="hl">코드 산식 + 추상화</span>',
        h: 440,
        before: {
          title: '"20,000원 × 1.5 × 18시간…"을 LLM에 맡긴다',
          items: [
            '• <b>확률적 산수:</b> 토큰 생성은 곱셈기가 아니라 자리올림 환각의 온상 — 단 10원 오차도 임금체불 분쟁',
            '• <b>벤더 종속:</b> 급여 원장을 외부 상용 API로 보내는 순간 보안 심사 탈락',
          ],
        },
        after: {
          title: '계산은 코드가 · 해석은 LLM이',
          viz: [['Ch.01 시각화', 'viz/ch01_langchain_paylaw_foundation.html']],
          items: [
            '• <b>RunnableLambda 파이프:</b> <code>mask_pii | calculate_overtime_pay | Pydantic</code> → 연장 18h·야간 4h(60%) = <code>588,000원</code>',
            '• <b>BaseAIProvider:</b> <code>.env.local</code> 한 줄로 <code>vllm</code>/<code>gateway</code>/<code>openai</code>/<code>offline</code> 교체',
          ],
        },
        abbr: [
          ['PII', 'Personally Identifiable Information'],
          ['vLLM', 'Virtual Large Language Model'],
          ['LCEL', 'LangChain Expression Language'],
        ],
      });

      cmdWin(el, A, {
        y: 680, h: 255, title: 'Ch.01 실행 & 검증 명령어',
        lines: [
          ['uv run python chapters/ch01_mental_model_and_langchain_core/01_agent_mental_model_and_models.py', '3대 요소 · 구조화 출력'],
          ['uv run python chapters/ch01_mental_model_and_langchain_core/03_runnable_overtime_calculator.py', 'batch() 4명 검산'],
          ['uv run python chapters/ch01_mental_model_and_langchain_core/04_visualize_demo.py', '→ datas/viz · docs/viz HTML 생성'],
        ],
      });
    },
  });

  // Ch.01 실습 + 모범답안 토글
  DECK.slide({
    id: 'ch01-lab',
    part: 'p1',
    chap: 'Ch.01 실습',
    theme: 'paper',
    title: 'Ch.01 실습: RunnableLambda 수당 검산 파이프라인',
    notes: 'A 키를 누르면 모범 답안(파일 구조 + 핵심 코드)과 해결용 프롬프트가 열립니다. 연장 18시간·야간 4시간(사내 60%) 합계가 588,000원으로 일치하는지 확인합니다.',
    build(el, A) {
      buildLabSlide(el, A, {
        id: 'lab-ch01',
        kicker: 'PART 1 · CHAPTER 01 HANDS-ON',
        heading: '실습 미션: <span class="hb">RunnableLambda</span> 로 수당 1원 단위 검산',
        missionTitle: '연장·야간 수당 검산 체인 만들기',
        duration: '40분',
        steps: [
          '<code>.env.local</code> 에서 <code>AI_PROVIDER=offline</code> 설정 (키 없이 실행, 코드 수정 0줄)',
          '<code>mask_pii | calculate_overtime_pay | PayrollVerificationReport</code> 파이프 체인 구성',
          '시급 20,000원 · 연장 18h · 야간 4h(사내 60%) → <b>588,000원</b> 확인',
          '<code>chain.batch()</code> 로 임직원 4명 일괄 검산, 주 52시간 초과자는 <code>WARN</code> 확인',
        ],
        promptExamples: [
          '"01_agent_mental_model_and_models.py를 실행해 vLLM 설정과 법령 추론 모델이 같은 인터페이스로 구조화 JSON을 반환하는지 확인해 줘."',
          '"02_messages_and_policy_prompts.py에서 SystemMessage와 ToolMessage 격리가 프롬프트 인젝션을 어떻게 막는지 보여줘."',
          '"03_runnable_overtime_calculator.py를 실행해 연장 18h·야간 4h 수당 검산 결과를 표로 요약해 줘."',
        ],
        runCmd: 'uv run python chapters/ch01_mental_model_and_langchain_core/03_runnable_overtime_calculator.py',
        answerType: 'Tree + Code',
        answerSummary: '핵심: 곱셈은 파이썬이, LLM은 계산된 숫자와 조문(ToolMessage)을 읽어 해설만 작성합니다.',
        tree: `ch01_mental_model_and_langchain_core/
├── README.md
├── 01_agent_mental_model_and_models.py
├── 02_messages_and_policy_prompts.py
├── 03_runnable_overtime_calculator.py
└── 04_visualize_demo.py`,
        codeCaption: '핵심 구현 / 실행 결과',
        answerCode: `def build_payroll_verification_chain():
    return (
        RunnableLambda(_preprocess_and_mask)            # PII 마스킹
        | RunnableLambda(_compute_deterministic_allowances)  # 1원 단위 산식
        | RunnableLambda(_to_structured_report)         # Pydantic JSON
    )

reports = build_payroll_verification_chain().batch(employees)

# 시급 20,000 · 연장 18h(1.5x) = 540,000
#            · 야간  4h(0.6x) =  48,000  → 합계 588,000원`,
      });
    },
  });
})();
