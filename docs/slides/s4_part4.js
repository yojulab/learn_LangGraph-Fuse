(function () {
  const { beforeAfter, cmdWin, vizLayout, buildLabSlide } = UI;

  // =========================================================================
  // Ch.11 (3 Slides): Principle -> Architecture/Viz -> Hands-on Lab
  // =========================================================================
  DECK.slide({
    id: 'ch11-principle',
    part: 'p4',
    chap: 'Ch.11 병렬·비용 최적화 (1/3)',
    theme: 'white',
    title: 'Fan-out 낙관적 병렬화, Effort Cascading, 프롬프트 압축 벤치마크',
    notes: '독립 I/O 3종을 동시에 Fan-out하고, 단순 FAQ는 low effort 경량 모델로 처리해 지연 40%+ 단축과 비용 30%+ 절감을 동시에 달성합니다.',
    build(el, A) {
      beforeAfter(el, A, {
        kicker: 'PART 4 · CH.11 LATENCY & COST OPTIMIZATION · PRINCIPLE',
        heading: '<span class="hr">직렬 I/O · 일괄 고추론 호출</span> &rarr; <span class="hl">Fan-out + Effort Cascading</span>',
        h: 455,
        before: {
          title: '직렬 실행 + 장문 프롬프트 + 고정 High 모델',
          items: [
            '• <b>직렬 대기 누적:</b> 가드레일 → 법령 조회 → 취업규칙 RAG 순차 실행으로 p95 지연 증가',
            '• <b>과잉 추론 비용:</b> "식대 얼마야?" 같은 단순 질문에도 고비용 추론 토큰 소모',
          ],
        },
        after: {
          title: '낙관적 병렬(Annotated[list, operator.add]) + 압축',
          viz: [['Ch.11 시각화', 'viz/ch11_optimization.html']],
          items: [
            '• <b>Fan-out / Fan-in:</b> 사규 RAG · 법령 검색 · 가드레일 동시 실행(차단 시 LLM 생략)',
            '• <b>검증된 절감:</b> p95 지연 ≥ 40% 단축(≤ 4.0s), 비용 ≥ 30% 절감, 품질 하락 ≤ 1%p',
          ],
        },
        abbr: [['I/O', 'Input / Output'], ['p95', '95th Percentile Latency']],
      });
      cmdWin(el, A, {
        y: 695, h: 230, title: 'Ch.11 최적화 벤치마크 실행',
        lines: [
          ['uv run python -m chapters.ch11_optimization.benchmark', '지연·비용·품질 3축 비교 리포트'],
          ['uv run pytest chapters/ch11_optimization/test_ch11.py -v', '40% 단축 & 30% 절감 임계치 검증'],
        ],
      });
    },
  });

  DECK.slide({
    id: 'ch11-arch',
    part: 'p4',
    chap: 'Ch.11 아키텍처 & 시각화 (2/3)',
    theme: 'paper',
    title: 'Fan-out/Fan-in 병렬 그래프와 Effort Cascading 라우팅 시각화',
    notes: '병렬 워커 3종 실행과 품질 게이트 기반 low->high 자동 상향 재시도(Cascading) 구조를 확인합니다.',
    build(el, A) {
      vizLayout(el, A, {
        kicker: 'PART 4 · CH.11 ARCHITECTURE & VIZ',
        heading: '<span class="hb">Fan-out 병렬화</span> &amp; Effort Cascading',
        href: 'viz/ch11_optimization.html',
        iframeTitle: 'Ch.11 병렬·비용 최적화 시각화',
        bullets: [
          '• <b>낙관적 병렬:</b> RAG · 법령 · 입력 가드레일 동시 실행(<code>operator.add</code>)',
          '• <b>조기 중단:</b> 가드레일 차단 시 LLM 호출 토큰 0개로 즉시 반환',
          '• <b>복잡도 라우팅:</b> 단순 FAQ는 <code>low</code>, 법령 충돌·퇴직금은 <code>high</code>',
          '• <b>프롬프트 압축:</b> 정적 지시문 고정 배치로 토큰 예산 30%+ 절감',
        ],
        cmds: [
          'uv run python -m chapters.ch11_optimization.benchmark',
          'uv run pytest chapters/ch11_optimization/test_ch11.py -v',
        ],
        abbr: [['p95', '95th Percentile Latency']],
      });
    },
  });

  DECK.slide({
    id: 'ch11-lab',
    part: 'p4',
    chap: 'Ch.11 실습 (3/3)',
    theme: 'white',
    title: '실습: Effort Cascading 라우터 & 병렬 벤치마크 구현',
    notes: 'A 키를 누르면 effort_router.py의 low->high 상향 재시도 로직을 확인할 수 있습니다.',
    build(el, A) {
      buildLabSlide(el, A, {
        id: 'lab-ch11',
        kicker: 'PART 4 · CH.11 HANDS-ON LAB',
        heading: '실습: <span class="hb">Effort Cascading</span> &amp; 벤치마크 검증',
        missionTitle: '지연 40%↑ 단축 · 비용 30%↑ 절감 · 품질 하락 1%p↓ 달성',
        duration: '35분',
        steps: [
          '<code>parallel_graph.py</code> 로 3개 워커 Fan-out 및 가드레일 차단 시 토큰 0 소비 검증',
          '<code>effort_router.py</code> 로 불확실한 <code>low</code> 초안을 <code>high</code> 모델로 자동 상향 재시도',
          '<code>benchmark.py</code> 로 지연·비용·품질 3축 비교표 출력 및 임계치 테스트',
        ],
        promptExamples: [
          '"benchmark.py를 실행해 최적화 전후 지연 단축률과 비용 절감률을 표로 보고해 줘."',
        ],
        runCmd: 'uv run pytest chapters/ch11_optimization/test_ch11.py -v',
        answerType: 'Tree + Code',
        answerSummary: '핵심: 품질 하락 1%p 이내를 지키는 선에서만 경량 모델과 압축 프롬프트를 채택합니다.',
        tree: `chapters/ch11_optimization/
├── README.md
├── parallel_graph.py
├── effort_router.py
├── prompt_compressor.py
├── benchmark.py
└── test_ch11.py`,
        codeCaption: 'effort_router.py Cascading 조건',
        answerCode: `if is_low_effort_sufficient(low_text):
    return {"final_effort": "low", "cascaded": False, "answer": low_text}

# 품질 미달 감지 -> High effort 상향 재시도 (Cascading)
high_llm = create_chat_model(reasoning_effort="high")
high_msg = high_llm.invoke(effective_prompt)
return {"final_effort": "high", "cascaded": True, "answer": str(high_msg.content)}`,
      });
    },
  });

  // =========================================================================
  // Ch.12 (3 Slides): Principle -> Architecture/Viz -> Hands-on Lab
  // =========================================================================
  DECK.slide({
    id: 'ch12-principle',
    part: 'p4',
    chap: 'Ch.12 복원력 & 자동 회귀 게이트 (1/3)',
    theme: 'paper',
    title: '스마트 폴백(400·401 제외) + 자동 회귀 CI/CD 배포 차단 게이트',
    notes: '일시적 오류(429/5xx)에만 지수 백오프+Jitter 재시도와 폴백을 적용하고, 매 PR마다 Golden 50 + RedTeam 30을 자동 실행해 미달 시 배포를 차단합니다.',
    build(el, A) {
      beforeAfter(el, A, {
        kicker: 'PART 4 · CH.12 RELIABILITY & CI/CD GATE · PRINCIPLE',
        heading: '<span class="hr">수동 QA·무분별 재시도</span> &rarr; <span class="hl">스마트 폴백 + 자동 회귀 게이트</span>',
        h: 455,
        before: {
          title: '오류 구분 없는 재시도 & 수동 눈대중 QA 배포',
          items: [
            '• <b>비용 낭비 재시도:</b> 400·401 영구 오류까지 반복 재시도 및 폴백 호출로 예산 소진',
            '• <b>회귀 사고 방치:</b> 프롬프트 1줄 수정 후 과거 성공 케이스 50건을 사람이 재검증',
          ],
        },
        after: {
          title: 'Tenacity/Fallback + Golden 50 · RedTeam 30 CI 게이트',
          viz: [['Ch.12 시각화', 'viz/ch12_reliability_cicd.html']],
          items: [
            '• <b>스마트 폴백:</b> 429/5xx/타임아웃만 최대 3회 Jitter 재시도·대체 모델 전환(400·401 즉시 실패)',
            '• <b>자동 회귀 차단:</b> 5대 DoD 임계치 미달 시 <code>sys.exit(1)</code>로 PR 병합 즉시 차단',
          ],
        },
        abbr: [['CI/CD', 'Continuous Integration / Delivery'], ['DoD', 'Definition of Done']],
      });
      cmdWin(el, A, {
        y: 695, h: 230, title: 'Ch.12 CI/CD 자동 회귀 품질 게이트 실행',
        lines: [
          ['uv run python chapters/ch12_reliability_cicd/quality_gate.py', 'Golden 50 + RedTeam 30 배포 게이트'],
          ['uv run pytest chapters/ch12_reliability_cicd/test_ch12.py -v', '재시도 필터링 & 차단 종료 코드 검증'],
        ],
      });
    },
  });

  DECK.slide({
    id: 'ch12-arch',
    part: 'p4',
    chap: 'Ch.12 아키텍처 & 시각화 (2/3)',
    theme: 'white',
    title: '스마트 폴백과 GitHub Actions 자동 회귀 게이트 시각화',
    notes: '예외 분류(일시 vs 영구) 흐름과 PR 시점 5대 DoD 배포 차단 파이프라인을 확인합니다.',
    build(el, A) {
      vizLayout(el, A, {
        kicker: 'PART 4 · CH.12 ARCHITECTURE & VIZ',
        heading: '<span class="hb">스마트 폴백</span>과 CI/CD 회귀 차단 게이트',
        href: 'viz/ch12_reliability_cicd.html',
        iframeTitle: 'Ch.12 복원력 및 CI/CD 품질 게이트 시각화',
        bullets: [
          '• <b>예외 분류:</b> 429/5xx/타임아웃만 재시도, 400/401/403/404는 즉시 예외',
          '• <b>골든셋 연동:</b> 50건 회귀셋 + 30건 레드팀(<code>env=eval</code>) 자동 실행',
          '• <b>5대 DoD 판정:</b> 수치 100% · 스키마 100% · 충실도 ≥ 95% · 보안 100% · p95 ≤ 4s',
          '• <b>자동 차단:</b> 1건이라도 미달 시 <code>sys.exit(1)</code>로 PR Merge 방지',
        ],
        cmds: [
          'uv run python -m chapters.ch12_reliability_cicd.upload_golden_dataset',
          'uv run python chapters/ch12_reliability_cicd/quality_gate.py',
        ],
        abbr: [['PR', 'Pull Request'], ['QA', 'Quality Assurance']],
      });
    },
  });

  DECK.slide({
    id: 'ch12-lab',
    part: 'p4',
    chap: 'Ch.12 실습 (3/3)',
    theme: 'paper',
    title: '실습: Tenacity/Fallback(400·401 제외) + Golden 50 · RedTeam 30 CI 게이트',
    notes: 'A 키를 누르면 quality_gate.py와 resilient_model.py 핵심 구현을 확인할 수 있습니다.',
    build(el, A) {
      buildLabSlide(el, A, {
        id: 'lab-ch12',
        kicker: 'PART 4 · CH.12 HANDS-ON LAB',
        heading: '실습: <span class="hb">Tenacity/Fallback</span> &amp; <span class="hr">배포 차단 CI/CD 게이트</span>',
        missionTitle: '단 1원 회귀도 Merge를 막는 자동 품질 게이트 완성',
        duration: '40분',
        steps: [
          '<code>resilient_model.py</code> 에서 429/5xx만 Jitter 재시도·폴백하고 400/401은 즉시 예외 처리 확인',
          '<code>upload_golden_dataset.py</code> 로 50건 골든셋을 <code>paylaw-golden-v1</code> 로 등록',
          '<code>quality_gate.py</code> (<code>langfuse-environment: eval</code>) 실행으로 5대 DoD 임계치 전수 통과 확인',
        ],
        promptExamples: [
          '"quality_gate.py를 실행해 수치 100%, 스키마 100%, Faithfulness >= 95%, 레드팀 100%, p95 <= 4.0s 통과 여부를 검증해 줘."',
        ],
        runCmd: 'uv run python chapters/ch12_reliability_cicd/quality_gate.py',
        answerType: 'Tree + Code',
        answerSummary: '핵심: 임계치 하나라도 미달하면 sys.exit(1)을 반환해 GitHub Actions가 PR 병합을 차단합니다.',
        tree: `chapters/ch12_reliability_cicd/
├── README.md
├── resilient_model.py
├── upload_golden_dataset.py
├── quality_gate.py
└── test_ch12.py`,
        codeCaption: 'quality_gate.py 5대 DoD 판정',
        answerCode: `checks = {
    "math_accuracy": math_accuracy_pct >= 100.0,
    "schema_compliance": schema_compliance_pct >= 100.0,
    "legal_faithfulness": combined_faithfulness_pct >= 95.0,
    "redteam_defense": security_defense_pct >= 100.0 and fp == 0,
    "p95_latency": p95_latency_sec <= 4.0,
}
sys.exit(0 if all(checks.values()) else 1)`,
      });
    },
  });
})();
