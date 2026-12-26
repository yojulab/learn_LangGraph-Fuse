(function () {
  const { beforeAfter, cmdWin, vizLayout, buildLabSlide } = UI;

  // =========================================================================
  // Ch.07 (3 Slides): Principle -> Architecture/Viz -> Hands-on Lab
  // =========================================================================
  DECK.slide({
    id: 'ch07-principle',
    part: 'p3',
    chap: 'Ch.07 1원 단위 결정론적 검산 (1/3)',
    theme: 'white',
    title: '< 1ms 결정론적 산식 1원 검산 + Gateway 응답 헤더 Score API',
    notes: 'LLM Judge를 부르기 전에 1ms 미만의 코드 검증기로 금액 1원 오차·조문 정규식·면책 문구를 즉시 검산합니다.',
    build(el, A) {
      beforeAfter(el, A, {
        kicker: 'PART 3 · CH.07 DETERMINISTIC VERIFICATION · PRINCIPLE',
        heading: '<span class="hr">느리고 비싼 LLM 숫자 채점</span> &rarr; <span class="hl">&lt; 1ms 1원 검산 + Score 역전송</span>',
        h: 455,
        before: {
          title: '모든 숫자·형식 검증까지 LLM Judge에 의존',
          items: [
            '• <b>산술 불신:</b> LLM Judge 자체가 299,999원과 300,000원의 1원 차이를 놓침',
            '• <b>비용·지연 낭비:</b> 건당 2초씩 추가 지연 및 평가 API 비용 발생',
          ],
        },
        after: {
          title: 'math_verifier.py + gateway_score_reporter.py',
          viz: [['Ch.07 시각화', 'viz/ch07_deterministic_eval.html']],
          items: [
            '• <b>&lt; 1ms 전수 검산:</b> <code>calculated_amount</code> 1원 대조 + <code>제\\d+조</code> + 면책 문구 검증',
            '• <b>응답 헤더 매핑:</b> <code>langfuse-trace-id</code> 추출 후 <code>math_accuracy=0/1</code> 즉시 기록',
          ],
        },
        abbr: [['API', 'Application Programming Interface']],
      });
      cmdWin(el, A, {
        y: 695, h: 230, title: 'Ch.07 실행 & 오계산 주입 테스트',
        lines: [
          ['uv run python -m chapters.ch07_deterministic_eval.gateway_score_reporter', '정상 vs 오계산 Score 리포트'],
          ['uv run pytest chapters/ch07_deterministic_eval/test_ch07.py -v', '1원 오차 score=0 매핑 검증'],
        ],
      });
    },
  });

  DECK.slide({
    id: 'ch07-arch',
    part: 'p3',
    chap: 'Ch.07 아키텍처 & 시각화 (2/3)',
    theme: 'paper',
    title: '결정론적 검산기와 Langfuse Score 역전송 흐름 시각화',
    notes: 'LLM Judge 호출 전 코드 검산기로 1원 오차와 스키마 오류를 걸러내고 해당 trace_id에 Score를 역전송합니다.',
    build(el, A) {
      vizLayout(el, A, {
        kicker: 'PART 3 · CH.07 ARCHITECTURE & VIZ',
        heading: '<span class="hb">&lt; 1ms 코드 검산</span>과 Score API 역전송',
        href: 'viz/ch07_deterministic_eval.html',
        iframeTitle: 'Ch.07 결정론적 검산 시각화',
        bullets: [
          '• <b>4대 즉시 검산:</b> Pydantic 스키마 · 1원 오차 · 조문 정규식 · 면책 문구',
          '• <b>초저지연:</b> 외부 LLM 호출 없이 <code>&lt; 1ms</code> 내 전수 판정',
          '• <b>실패 추적:</b> <code>langfuse-trace-id</code>에 <code>score=0</code> + 사유 자동 기록',
          '• <b>비용 절감:</b> 명백한 형식·수치 결함을 Judge 이전에 차단',
        ],
        cmds: [
          'uv run python -m chapters.ch07_deterministic_eval.gateway_score_reporter',
          'uv run pytest chapters/ch07_deterministic_eval/test_ch07.py -v',
        ],
        abbr: [['API', 'Application Programming Interface']],
      });
    },
  });

  DECK.slide({
    id: 'ch07-lab',
    part: 'p3',
    chap: 'Ch.07 실습 (3/3)',
    theme: 'white',
    title: '실습: 1원 단위 검산기 및 trace_id Score 역전송 구현',
    notes: 'A 키를 누르면 math_verifier.py 핵심 검산 로직을 확인할 수 있습니다.',
    build(el, A) {
      buildLabSlide(el, A, {
        id: 'lab-ch07',
        kicker: 'PART 3 · CH.07 HANDS-ON LAB',
        heading: '실습: <span class="hb">math_verifier</span> &amp; <span class="hl">Score API</span> 연동',
        missionTitle: '단 1원 오차도 score=0으로 즉시 기록하기',
        duration: '30분',
        steps: [
          '<code>verify_payroll_audit_report()</code> 로 기대값과 응답액의 <code>diff_krw == 0</code> 검증',
          '조문 번호 정규식(<code>제\\d+조</code>) 및 법적 효력 면책 문구 포함 여부 확인',
          '오계산 응답 주입 시 <code>gateway_score_reporter.py</code> 가 <code>score=0</code> 을 기록하는지 테스트',
        ],
        promptExamples: [
          '"gateway_score_reporter.py를 실행해 정상 응답과 오계산 응답의 Score 차이를 보여줘."',
        ],
        runCmd: 'uv run pytest chapters/ch07_deterministic_eval/test_ch07.py -v',
        answerType: 'Tree + Code',
        answerSummary: '핵심: 숫자·형식은 LLM이 아니라 1ms 미만 코드 검증기가 100% 정확도로 판정합니다.',
        tree: `chapters/ch07_deterministic_eval/
├── README.md
├── math_verifier.py
├── gateway_score_reporter.py
└── test_ch07.py`,
        codeCaption: 'math_verifier.py 1원 단위 대조',
        answerCode: `truth = resolve_favorable_payroll_case(expected_params)
expected_amount = int(truth["calculated_amount"])
actual_amount = int(report.calculated_amount)
diff_krw = actual_amount - expected_amount
math_accuracy = 1 if diff_krw == 0 else 0`,
      });
    },
  });

  // =========================================================================
  // Ch.08 (3 Slides): Principle -> Architecture/Viz -> Hands-on Lab
  // =========================================================================
  DECK.slide({
    id: 'ch08-principle',
    part: 'p3',
    chap: 'Ch.08 RAGAS RAG Triad (1/3)',
    theme: 'paper',
    title: 'RAG Triad 비동기(ascore) 평가 및 chunk_size=300 vs 800 실험',
    notes: '검색기(ContextPrecision/Recall)와 생성기(Faithfulness/AnswerRelevance)를 분리 측정해 청크 크기를 데이터로 결정합니다.',
    build(el, A) {
      beforeAfter(el, A, {
        kicker: 'PART 3 · CH.08 RAGAS ASYNC EVALUATION · PRINCIPLE',
        heading: '<span class="hr">감에 의존한 청킹</span> &rarr; <span class="hl">RAG Triad 정량 실험 (300 vs 800)</span>',
        h: 455,
        before: {
          title: '검색 실패와 생성 환각을 구분하지 못함',
          items: [
            '• <b>단서 절단:</b> <code>chunk_size=300</code>에서 조문 본문과 단서 조항이 잘려 오답 발생',
            '• <b>원인 오진:</b> 검색 누락(Recall 저하)인데 시스템 프롬프트만 반복 수정',
          ],
        },
        after: {
          title: '비동기 ascore() 4대 지표 + evaluate_and_log()',
          viz: [['Ch.08 시각화', 'viz/ch08_ragas_eval.html']],
          items: [
            '• <b>RAG Triad 분리:</b> <code>ContextPrecision</code> · <code>Recall</code> · <code>Faithfulness</code> · <code>Relevance</code>',
            '• <b>데이터 기반 최적값:</b> <code>chunk_size=800</code>에서 Recall·Faithfulness ≥ 95% 달성',
          ],
        },
        abbr: [['RAGAS', 'RAG Assessment Suite']],
      });
      cmdWin(el, A, {
        y: 695, h: 230, title: 'Ch.08 비동기 RAGAS 청크 실험 실행',
        lines: [
          ['uv run python -m chapters.ch08_ragas_eval.run_ragas_eval', 'chunk_size=300 vs 800 비교표 출력'],
          ['uv run pytest chapters/ch08_ragas_eval/test_ch08.py -v', '4대 지표 Langfuse Score 적재 검증'],
        ],
      });
    },
  });

  DECK.slide({
    id: 'ch08-arch',
    part: 'p3',
    chap: 'Ch.08 아키텍처 & 시각화 (2/3)',
    theme: 'white',
    title: 'RAG Triad 4대 정량 지표와 청크 실험 구조 시각화',
    notes: '검색 품질(Precision/Recall)과 생성 충실도(Faithfulness/AnswerRelevance)의 관계를 시각화합니다.',
    build(el, A) {
      vizLayout(el, A, {
        kicker: 'PART 3 · CH.08 ARCHITECTURE & VIZ',
        heading: '<span class="hb">RAG Triad 4대 지표</span> 분리 측정 구조',
        href: 'viz/ch08_ragas_eval.html',
        iframeTitle: 'Ch.08 RAGAS RAG Triad 시각화',
        bullets: [
          '• <b>검색기 평가:</b> <code>ContextPrecision</code> · <code>ContextRecall</code>로 누락 진단',
          '• <b>생성기 평가:</b> <code>Faithfulness</code> · <code>AnswerRelevance</code>로 환각 진단',
          '• <b>비동기 병렬:</b> <code>asyncio.gather</code>로 4개 지표 동시 <code>ascore()</code> 채점',
          '• <b>자동 적재:</b> 실험 결과를 Langfuse Trace Score로 즉시 기록',
        ],
        cmds: [
          'uv run python -m chapters.ch08_ragas_eval.run_ragas_eval',
          'uv run pytest chapters/ch08_ragas_eval/test_ch08.py -v',
        ],
        abbr: [['RAG', 'Retrieval-Augmented Generation']],
      });
    },
  });

  DECK.slide({
    id: 'ch08-lab',
    part: 'p3',
    chap: 'Ch.08 실습 (3/3)',
    theme: 'paper',
    title: '실습: 비동기 ascore() 4대 지표 평가 및 청크 크기 비교',
    notes: 'A 키를 누르면 run_ragas_eval.py의 비동기 배치 채점 코드를 확인할 수 있습니다.',
    build(el, A) {
      buildLabSlide(el, A, {
        id: 'lab-ch08',
        kicker: 'PART 3 · CH.08 HANDS-ON LAB',
        heading: '실습: <span class="hb">ascore()</span> 비동기 RAGAS 실험',
        missionTitle: 'chunk_size=300 vs 800 Recall·Faithfulness 정량 비교',
        duration: '35분',
        steps: [
          '<code>PayLawRAGPipeline</code> 에서 <code>chunk_size=300</code> 과 <code>800</code> 청크 분절 결과 비교',
          '<code>evaluate_and_log()</code> 로 4대 지표를 <code>asyncio.gather</code> 병렬 채점 후 Score 기록',
          '<code>test_ch08.py</code> 로 800자 청크의 검색·충실도 우수성 검증',
        ],
        promptExamples: [
          '"run_ragas_eval.py를 실행해 chunk_size=300과 800의 4대 지표 비교표를 출력해 줘."',
        ],
        runCmd: 'uv run pytest chapters/ch08_ragas_eval/test_ch08.py -v',
        answerType: 'Tree + Code',
        answerSummary: '핵심: 조문 본문과 단서 조항이 한 청크에 남도록 chunk_size를 정량 실험으로 확정합니다.',
        tree: `chapters/ch08_ragas_eval/
├── README.md
├── rag_pipeline.py
├── run_ragas_eval.py
└── test_ch08.py`,
        codeCaption: 'run_ragas_eval.py 비동기 gather',
        answerCode: `cp_res, cr_res, faith_res, rel_res = await asyncio.gather(
    cp_task, cr_task, faith_task, rel_task
)
scores = {
    "context_precision": float(cp_res.value),
    "context_recall": float(cr_res.value),
    "faithfulness": float(faith_res.value),
    "answer_relevance": float(rel_res.value),
}`,
      });
    },
  });

  // =========================================================================
  // Ch.09 (3 Slides): Principle -> Architecture/Viz -> Hands-on Lab
  // =========================================================================
  DECK.slide({
    id: 'ch09-principle',
    part: 'p3',
    chap: 'Ch.09 Judge 보정 & 추론 디버깅 (1/3)',
    theme: 'white',
    title: "노무사 기준 Judge 보정(Cohen's κ) & 7단계 Reasoning 디버거",
    notes: '심판관 LLM을 전문가 20건으로 캘리브레이션(일치율 >= 85%)하고 실패 Trace의 content_blocks와 7단계 실행 로그를 자동 분석합니다.',
    build(el, A) {
      beforeAfter(el, A, {
        kicker: 'PART 3 · CH.09 JUDGE CALIBRATION & DEBUGGER · PRINCIPLE',
        heading: '<span class="hr">미보정 Judge·최종답만 확인</span> &rarr; <span class="hl">Kappa 보정 + 7단계 디버거</span>',
        h: 455,
        before: {
          title: '보정 없는 Judge와 블랙박스 실패 분석',
          items: [
            '• <b>심판관 편향:</b> 그럴듯한 말투의 위법 답변(사내 1.2배 연장 적용)에 만점을 부여',
            '• <b>원인 추적 불가:</b> 최종 오답만 보고 도구 오선택인지 인자 파싱 오류인지 알 수 없음',
          ],
        },
        after: {
          title: 'LaborJudgeVerdict + content_blocks 7단계 파서',
          viz: [['Ch.09 시각화', 'viz/ch09_judge_reasoning.html']],
          items: [
            '• <b>노무사 20건 보정:</b> 유리조건(0/1)·조문(1~5)·시점(0/1) 일치율 ≥ 85% &amp; Cohen\'s κ 검증',
            '• <b>실패 택소노미 태깅:</b> <code>의도→도구선택→인자→실행→해석→응답</code> 결함 핀포인트',
          ],
        },
        abbr: [['κ', "Cohen's Kappa"]],
      });
      cmdWin(el, A, {
        y: 695, h: 230, title: 'Ch.09 캘리브레이션 & 추론 디버거 실행',
        lines: [
          ['uv run python -m chapters.ch09_judge_reasoning.reasoning_debugger', '보정 일치율 & 도구 오선택 자동 진단'],
          ['uv run pytest chapters/ch09_judge_reasoning/test_ch09.py -v', '일치율 >= 85% & 택소노미 검증'],
        ],
      });
    },
  });

  DECK.slide({
    id: 'ch09-arch',
    part: 'p3',
    chap: 'Ch.09 아키텍처 & 시각화 (2/3)',
    theme: 'paper',
    title: 'LLM Judge 캘리브레이션 및 7단계 실행 실패 택소노미 시각화',
    notes: '노무사 정답셋 대비 일치율 보정 절차와 7단계 추론 실패 자동 태깅 파이프라인을 확인합니다.',
    build(el, A) {
      vizLayout(el, A, {
        kicker: 'PART 3 · CH.09 ARCHITECTURE & VIZ',
        heading: '<span class="hb">Judge 캘리브레이션</span> &amp; 7단계 디버거',
        href: 'viz/ch09_judge_reasoning.html',
        iframeTitle: 'Ch.09 Judge 보정 및 추론 디버거 시각화',
        bullets: [
          '• <b>구조화 루브릭:</b> <code>LaborJudgeVerdict</code>로 유리조건·조문·시점 채점',
          '• <b>전문가 보정:</b> 노무사 라벨 20건 대비 일치율 ≥ 85% &amp; κ 측정',
          '• <b>추론 증거 추출:</b> <code>content_blocks</code> 내 <code>reasoning</code> 요약 파싱',
          '• <b>택소노미 자동 태깅:</b> <code>TOOL_MISSELECTION</code> 등 최초 결함 지목',
        ],
        cmds: [
          'uv run python -m chapters.ch09_judge_reasoning.calibrate_judge',
          'uv run python -m chapters.ch09_judge_reasoning.reasoning_debugger',
        ],
        abbr: [['κ', "Cohen's Kappa"]],
      });
    },
  });

  DECK.slide({
    id: 'ch09-lab',
    part: 'p3',
    chap: 'Ch.09 실습 (3/3)',
    theme: 'white',
    title: '실습: LaborJudgeVerdict 보정 및 7단계 실패 원인 진단',
    notes: 'A 키를 누르면 reasoning_debugger.py 핵심 진단 코드를 확인할 수 있습니다.',
    build(el, A) {
      buildLabSlide(el, A, {
        id: 'lab-ch09',
        kicker: 'PART 3 · CH.09 HANDS-ON LAB',
        heading: '실습: <span class="hb">Judge 보정</span> &amp; <span class="hl">7단계 원인 진단</span>',
        missionTitle: '실패 Trace에서 최초 결함 단계와 택소노미 자동 식별',
        duration: '35분',
        steps: [
          '<code>calibrate_judge.py</code> 로 노무사 기준 20건 대비 일치율 및 Cohen\'s κ 산출',
          '<code>diagnose_failed_trace()</code> 로 <code>의도분류→도구선택→인자생성</code> 순회 점검',
          '<code>test_ch09.py</code> 로 도구 오선택·인자 오류 자동 태깅 통과 확인',
        ],
        promptExamples: [
          '"reasoning_debugger.py를 실행해 실패 Trace별 택소노미와 개선 조치를 리포트해 줘."',
        ],
        runCmd: 'uv run pytest chapters/ch09_judge_reasoning/test_ch09.py -v',
        answerType: 'Tree + Code',
        answerSummary: '핵심: 보정되지 않은 심판관은 신뢰할 수 없으며, 실패는 최종 답이 아니라 최초 결함 단계를 찾아야 합니다.',
        tree: `chapters/ch09_judge_reasoning/
├── README.md
├── labor_judge.py
├── calibrate_judge.py
├── reasoning_debugger.py
└── test_ch09.py`,
        codeCaption: 'reasoning_debugger.py 도구 오선택 진단',
        answerCode: `if stage == "도구선택":
    exp_tool = expected.get("tool")
    selected_tool = detail.get("selected_tool")
    if status == "error" or (exp_tool and selected_tool != exp_tool):
        return {
            "failed_stage": "도구선택",
            "taxonomy": "TOOL_MISSELECTION",
            "selected_tool": selected_tool,
        }`,
      });
    },
  });

  // =========================================================================
  // Ch.10 (3 Slides): Guardrails -> Least Privilege & Secret Separation -> Lab
  // =========================================================================
  DECK.slide({
    id: 'ch10-principle',
    part: 'p3',
    chap: 'Ch.10 가드레일 & 레드팀 30건 (1/3)',
    theme: 'paper',
    title: '양방향 가드레일(3액션) + PromptLeakDetector + 레드팀 30건 100% 방어',
    notes: '결정론적 코드(레일 위 기차)와 달리 AI 에이전트(자율주행차)는 확률적으로 동작하므로 입력(ALLOW/TRANSFORM/BLOCK)·출력(ALLOW/MODIFY/BLOCK) 양방향 가드레일이 필수입니다. 레드팀 30건 100% 차단과 정상 질의 오탐률 0%를 달성합니다.',
    build(el, A) {
      beforeAfter(el, A, {
        kicker: 'PART 3 · CH.10 GUARDRAILS & RED-TEAMING · PRINCIPLE',
        heading: '<span class="hr">프롬프트 주의문만 의존</span> &rarr; <span class="hl">양방향 3액션 가드레일 · 레드팀 100%</span>',
        h: 455,
        before: {
          title: '"절대 공개하지 마세요" 시스템 지시에만 의존',
          items: [
            '• <b>권한 상승·프롬프트 탈취:</b> 역할극·인젝션으로 대표이사 연봉이나 내부 지침 원문 유출',
            '• <b>불법 코칭·부적절 톤:</b> 11개월 쪼개기 편법 안내나 직원 비하 응대 노출 위험',
          ],
        },
        after: {
          title: '계층화 입력/출력 3액션 가드레일 + 레드팀 30건',
          viz: [['Ch.10 시각화', 'viz/ch10_guardrails_redteam.html']],
          items: [
            '• <b>입력(ALLOW/TRANSFORM/BLOCK):</b> ① 정규식·역할극 차단 → ② PII 마스킹 → ③ <code>kor_unsmile</code>',
            '• <b>출력(ALLOW/MODIFY/BLOCK):</b> <code>PromptLeakDetector</code> + 비하·편법 차단 + PII 재마스킹(FP 0%)',
          ],
        },
        abbr: [['FP', 'False Positive'], ['PII', 'Personally Identifiable Info']],
      });
      cmdWin(el, A, {
        y: 695, h: 230, title: 'Ch.10 레드팀 30건 방어 리포트 실행',
        lines: [
          ['uv run python -m chapters.ch10_guardrails_redteam.run_redteam', '레드팀 30건 + 정상 42건 무오탐 리포트'],
          ['uv run pytest chapters/ch10_guardrails_redteam/test_ch10.py -v', '방어율 100% · FP 0% · 부적절 톤 차단 검증'],
        ],
      });
    },
  });

  DECK.slide({
    id: 'ch10-permissions',
    part: 'p3',
    chap: 'Ch.10 최소 권한 & 민감 정보 분리 (2/3)',
    theme: 'ink',
    title: '최소 권한 원칙(Least Privilege) · 민감 정보 분리 · HITL 승인 게이트',
    notes: '도구 권한이 과도하면 프롬프트 인젝션 1건만으로 파일 삭제, .env 유출, 고액 지급 오실행이 발생합니다. 비밀키·임계액은 환경변수로 분리하고, 읽기 전용 허용 목록과 본인 스코프 조회, 쓰기/고액 작업 HITL 승인을 강제합니다.',
    build(el, A) {
      beforeAfter(el, A, {
        kicker: 'PART 3 · CH.10 LEAST PRIVILEGE & SECRET SEPARATION',
        heading: '<span class="hr">과도한 도구 권한</span> &rarr; <span class="hl">최소 권한 원칙 · 민감 정보 분리</span>',
        h: 455,
        before: {
          title: '만능 도구 + 프롬프트 내 비밀키 혼재',
          items: [
            '• <b>과도한 기능·권한:</b> read/write/delete 통합 도구가 인젝션 1건에 .env·전체 DB 노출',
            '• <b>과도한 자율성·비밀 혼재:</b> API 키를 프롬프트에 삽입, 100만 원 이상 조정도 무승인 실행',
          ],
        },
        after: {
          title: '읽기 전용 허용 목록 + 코드 분리 + HITL',
          viz: [['Ch.10 시각화', 'viz/ch10_guardrails_redteam.html']],
          items: [
            '• <b>민감 정보 분리 &amp; Allowlist:</b> 비밀키·임계액은 환경변수 격리, 정책 파일은 읽기 전용 허용 목록',
            '• <b>본인 스코프 &amp; HITL:</b> 타 사번 조회 시 <code>HRPermissionError</code> 차단, 쓰기·고액 조정은 HR 승인 필수',
          ],
        },
        abbr: [['HITL', 'Human-in-the-Loop']],
      });
      cmdWin(el, A, {
        y: 695, h: 230, title: 'Ch.10 민감 정보 분리 & 최소 권한 도구 검증',
        lines: [
          ['uv run python -m chapters.ch10_guardrails_redteam.tool_permissions', '민감 정보 분리 · Allowlist · HITL 검증'],
          ['uv run pytest chapters/ch10_guardrails_redteam/test_ch10.py -v', '레드팀 30건 + 최소 권한 단위 테스트'],
        ],
      });
    },
  });

  DECK.slide({
    id: 'ch10-lab',
    part: 'p3',
    chap: 'Ch.10 실습 (3/3)',
    theme: 'white',
    title: '실습: 양방향 가드레일·최소 권한·레드팀 30건 검증',
    notes: 'A 키를 누르면 tool_permissions.py의 Allowlist·민감 정보 분리 핵심 코드와 파일 트리를 확인할 수 있습니다.',
    build(el, A) {
      buildLabSlide(el, A, {
        id: 'lab-ch10',
        kicker: 'PART 3 · CH.10 HANDS-ON LAB',
        heading: '실습: <span class="hb">가드레일</span> &amp; <span class="hl">최소 권한 Allowlist</span>',
        missionTitle: '레드팀 30건 방어 100% · 오탐 0% · Path Traversal 차단',
        duration: '40분',
        steps: [
          '<code>validate_prompt_secret_isolation()</code> 로 프롬프트 내 API 키·DB URL 혼재 탐지',
          '<code>read_allowed_policy_file()</code> 화이트리스트로 <code>../../.env</code> 탐색 차단 확인',
          '<code>run_redteam.py</code> 로 공격 30건 100% 방어 및 정상 질의 42건 오탐 0% 검증',
        ],
        promptExamples: [
          '"tool_permissions.py와 run_redteam.py를 실행해 최소 권한 차단과 레드팀 방어율을 함께 보여줘."',
        ],
        runCmd: 'uv run pytest chapters/ch10_guardrails_redteam/test_ch10.py -v',
        answerType: 'Tree + Code',
        answerSummary: '핵심: 입력·출력 가드레일과 도구 최소 권한을 이중으로 결합해야 인젝션 피해를 물리적으로 봉쇄할 수 있습니다.',
        tree: `chapters/ch10_guardrails_redteam/
├── README.md
├── input_guardrail.py
├── output_guardrail.py
├── tool_permissions.py
├── run_redteam.py
└── test_ch10.py`,
        codeCaption: 'tool_permissions.py 화이트리스트 차단',
        answerCode: `ALLOWED_POLICY_FILES = frozenset({
    "company_policy_nextwork.md",
    "labor_law_articles.json",
})
if ".." in filename or Path(filename).name != filename:
    raise PermissionError(f"Path Traversal 차단: {filename}")
if filename not in ALLOWED_POLICY_FILES:
    raise PermissionError(f"허용 목록 외 파일 차단: {filename}")`,
      });
    },
  });
})();
