(function () {
  const { title, card, abbr } = UI;

  DECK.slide({
    id: 'closing-summary',
    part: 'closing',
    chap: '최종 DoD 스코어카드',
    theme: 'night',
    dots: true,
    title: '12챕터 완결: CI/CD 품질 게이트 스코어카드 & 프로덕션 체크리스트',
    notes: '12개 챕터 전체 pytest, Golden 50 + RedTeam 30 품질 게이트, 분산 Docker 인프라, 12종 HTML 시각화를 모두 완주했습니다.',
    build(el, A) {
      const T = title(el, 'CLOSING · DEFINITION OF DONE (DoD)', '<span class="hl">100번 실행해도 흔들리지 않는</span> 검증 파이프라인 완결', { y: 52 });
      A(T.t, 'up', 0, { dur: 0.4 });

      const kpis = [
        ['100.0%', '산식 & 스키마 정확도', 'Ch.07 1원 단위 대조 · JSON Schema 100%', '#4BE3A6'],
        ['>= 95.0%', '법령 근거 충실도', 'Ch.08 RAGAS + Ch.09 노무 Judge 보정', '#FDE68A'],
        ['100.0%', '보안·레드팀 방어율', 'Ch.10 공격 30건 방어 · 정상 질의 FP 0%', '#7FA4FF'],
        ['<= 4.0s', '응답 지연 p95 (-40%+)', 'Ch.11 Fan-out 병렬화 · 비용 -30%+ 절감', '#FF9C9C'],
      ];
      kpis.forEach(([val, lbl, sub, col], i) => {
        const c = card(el, { x: 100 + i * 440, y: 215, w: 410, h: 250, pad: 26 });
        c.innerHTML = `<div class="big-num" style="font-size:52px;color:${col}">${val}</div>
          <div class="h4" style="margin-top:12px">${lbl}</div>
          <div class="b3" style="margin-top:8px">${sub}</div>`;
        A(c, 'pop', 0.1 + i * 0.08, { dur: 0.4 });
      });

      const bot = card(el, { x: 100, y: 500, w: 1720, h: 430, pad: 30 });
      bot.innerHTML = `<div class="row" style="justify-content:space-between;align-items:center;flex-wrap:wrap;gap:12px">
          <div class="h3">프로덕션 배포 전 5대 필수 DoD 체크리스트</div>
          <div class="row" style="gap:10px">
            <span class="chip" style="background:rgba(75,227,166,.16);color:#4BE3A6">12 Chapters PASS</span>
            <span class="chip" style="background:rgba(47,107,255,.22);color:#9DBBFF">Golden 50 + RedTeam 30 PASS</span>
            <span class="chip" style="background:rgba(245,165,36,.22);color:#FDE68A">Docker Gateway Healthy</span>
          </div>
        </div>
        <div class="b2" style="margin-top:18px;line-height:1.7">
          ✅ <b>1. Tool-First 산식 분리:</b> 모든 급여·최저임금(209h)·연차·퇴직금 계산이 <code>shared/payroll_engine.py</code>에서 수행되는가?<br>
          ✅ <b>2. 유리조건 우선 &amp; HITL:</b> 사규-법령 충돌 시 근로자 유리 기준을 택하고 100만 원 이상 정정은 <code>interrupt()</code>로 승인받는가?<br>
          ✅ <b>3. Zero-Code &amp; 단일 Trace:</b> <code>AI Gateway(FULL)</code> + OTLP v4 <code>traceparent</code> 병합 시 중복 LLM 집계가 0건인가?<br>
          ✅ <b>4. 수집 전 PII &amp; 최소 권한:</b> 주민번호·계좌·연락처 마스킹과 타 직원 급여 조회 차단(FP 0%)이 작동하는가?<br>
          ✅ <b>5. CI/CD 자동 차단 게이트:</b> PR마다 <code>quality_gate.py</code>가 실행되어 임계치 미달 시 <code>sys.exit(1)</code>로 병합을 막는가?
        </div>`;
      A(bot, 'up', 0.4, { dur: 0.45 });

      abbr(el, [
        ['DoD', 'Definition of Done'],
        ['HITL', 'Human-in-the-Loop'],
        ['FP', 'False Positive'],
      ]);
    },
  });
})();
