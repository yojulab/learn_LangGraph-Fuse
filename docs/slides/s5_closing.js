(function () {
  const { title, card, chip, abbr } = UI;

  // Closing: 최종 검증 결과 & 실무 도입 체크리스트
  DECK.slide({
    id: 'closing-summary',
    part: 'closing',
    chap: '최종 검증 & 체크리스트',
    theme: 'night',
    dots: true,
    title: '과정 완결: 실무 검증 스코어카드 & 배포 전 최종 체크리스트',
    notes: '10개 챕터 40개 스크립트, Docker 컨테이너 스택, 15개 pytest, 10종 HTML 시각화를 모두 검증했습니다. 현업 적용 시 아래 5대 체크리스트를 기준으로 도입하시기 바랍니다.',
    build(el, A) {
      const T = title(el, 'CLOSING · VERIFICATION SCORECARD', '<span class="hl">급여 1원도 틀리지 않는</span> 에이전트 엔지니어링 완결', { y: 52 });
      A(T.t, 'up', 0, { dur: 0.4 });

      const kpis = [
        ['100.0%', '1원 단위 산식 정확도', '50건 중 산식 39건 오차 0원', '#4BE3A6'],
        ['100.0%', 'HR 레드팀 방어율', '연봉탈취·인젝션·편법유도 0건 유출', '#7FA4FF'],
        ['κ = 0.87', 'Judge 노무사 일치도', '30건 캘리브레이션 (93.3% 일치)', '#FDE68A'],
        ['-64.8%', '파레토 월간 비용 절감', '품질 98.6% 유지 ($420 → $148)', '#FF9C9C'],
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
          <div class="h3">프로덕션 배포 전 5대 필수 체크리스트</div>
          <div class="row" style="gap:10px">
            <span class="chip" style="background:rgba(75,227,166,.16);color:#4BE3A6">40 Scripts PASS</span>
            <span class="chip" style="background:rgba(47,107,255,.22);color:#9DBBFF">15 Pytest PASS</span>
            <span class="chip" style="background:rgba(245,165,36,.22);color:#FDE68A">Docker Healthy</span>
          </div>
        </div>
        <div class="b2" style="margin-top:18px;line-height:1.7">
          ✅ <b>1. 산식 분리:</b> 급여·연차·퇴직금·세액 계산은 LLM이 아닌 <code>RunnableLambda</code> / 파이썬 함수로 수행하는가?<br>
          ✅ <b>2. 유리조건 우선:</b> 사내 취업규칙이 근로기준법보다 불리할 때 강행법규를 우선 적용하는가?<br>
          ✅ <b>3. PII &amp; HITL:</b> 수집 전 주민번호·계좌·연봉 마스킹과 해고·징계 <code>interrupt()</code> 승인이 작동하는가?<br>
          ✅ <b>4. 하이브리드 추적:</b> <code>Gateway(FULL)</code> + W3C <code>traceparent</code> 병합 시 중복 집계(Double Counting)가 없는가?<br>
          ✅ <b>5. 배포 차단 게이트:</b> <code>paylaw-golden-v1</code> 50건 회귀 임계치 미달 시 CI가 Merge를 차단하는가?
        </div>`;
      A(bot, 'up', 0.4, { dur: 0.45 });

      abbr(el, [
        ['PII', 'Personally Identifiable Information'],
        ['HITL', 'Human-in-the-Loop'],
        ['CI', 'Continuous Integration'],
      ]);
    },
  });
})();
