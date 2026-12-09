(function () {
  const { beforeAfter, cmdWin, buildLabSlide } = UI;

  // Ch.11 Optimization
  DECK.slide({
    id: 'ch11-principle',
    part: 'p4',
    chap: 'Ch.11 병렬·비용 최적화',
    theme: 'white',
    title: 'Ch.11 Fan-out 낙관적 병렬화, Effort Cascading, 프롬프트 압축 벤치마크',
    notes: '독립 I/O 3종을 동시에 Fan-out하고, 단순 FAQ는 low effort 경량 모델로 처리해 지연 40%+ 단축과 비용 30%+ 절감을 동시에 달성합니다.',
    build(el, A) {
      beforeAfter(el, A, {
        kicker: 'PART 4 · CH.11 LATENCY & COST OPTIMIZATION',
        heading: 'Ch.11: <span class="hr">직렬 I/O · 일괄 고추론 호출</span> &rarr; <span class="hl">Fan-out + Effort Cascading</span>',
        h: 440,
        before: {
          title: 'Ch.03 직렬 실행 + 장문 프롬프트 + 고정 High 모델',
          items: [
            '• <b>직렬 대기 누적:</b> 가드레일 → 법령 조회 → 취업규칙 RAG 순차 실행으로 꼬리 지연(p95) 증가',
            '• <b>과잉 추론 비용:</b> "식대 얼마야?" 같은 단순 질문에도 고비용 추론 토큰 소모',
          ],
        },
        after: {
          title: '낙관적 병렬(Annotated[list, operator.add]) + 압축',
          viz: [['Ch.11 시각화', 'viz/ch11_optimization.html']],
          items: [
            '• <b>Fan-out / Fan-in:</b> 사규 RAG · 법령 검색 · 입력 가드레일 동시 실행(차단 시 LLM 호출 즉시 생략)',
            '• <b>검증된 절감:</b> p95 지연 ≥ 40% 단축(≤ 4.0s), 토큰 비용 ≥ 30% 절감, 검증 점수 하락 0.0%p(≤ 1%p)',
          ],
        },
        abbr: [['I/O', 'Input / Output'], ['p95', '95th Percentile Latency']],
      });
      cmdWin(el, A, {
        y: 680, h: 245, title: 'Ch.11 Ch.03 대비 최적화 벤치마크 실행',
        lines: [
          ['uv run python -m chapters.ch11_optimization.benchmark', '지연·비용·품질 3축 비교 리포트'],
          ['uv run pytest chapters/ch11_optimization/test_ch11.py -v', '40% 단축 & 30% 절감 임계치 검증'],
        ],
      });
    },
  });

  // Ch.12 Reliability & CI/CD Gate
  DECK.slide({
    id: 'ch12-lab',
    part: 'p4',
    chap: 'Ch.12 복원력 & CI/CD 게이트',
    theme: 'paper',
    title: 'Ch.12 실습: Tenacity/Fallback(400·401 제외) + Golden 50 · RedTeam 30 CI 게이트',
    notes: 'A 키를 누르면 quality_gate.py와 resilient_model.py 핵심 구현을 확인할 수 있습니다.',
    build(el, A) {
      buildLabSlide(el, A, {
        id: 'lab-ch12',
        kicker: 'PART 4 · CHAPTER 12 HANDS-ON',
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
