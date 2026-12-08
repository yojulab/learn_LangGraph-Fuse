(function () {
  const { h } = DECK;
  const { title, card, win, chip, abbr } = UI;

  const REPO_URL = 'https://github.com/yojulab/learn_LangGraph-Fuse';
  const PAGES_URL = 'https://yojulab.github.io/learn_LangGraph-Fuse/';

  // 1. 표지 (No Chrome)
  DECK.slide({
    id: 'cover',
    part: 'opening',
    chap: '과정 표지',
    theme: 'night',
    dots: true,
    noChrome: true,
    title: '급여 1원 틀리면 배포 못 합니다: 틀리지 않는 실전 AI 에이전트',
    notes: '메인 강의 웹 PPT 표지입니다. 좌우 방향키 또는 Space로 이동하며 O키로 전체 목차를 열 수 있습니다. 사전 필요 지식은 DevOps(Docker/Compose)와 Prompt Engineering 두 가지입니다.',
    build(el, A) {
      const tag = h('div', 'row abs', el);
      tag.style.cssText = 'left:110px;top:92px;gap:12px;flex-wrap:wrap';
      chip(tag, '4 Parts · 10 Chapters', { bg: 'rgba(75,227,166,.16)', fg: '#4BE3A6' });
      chip(tag, '1 : 2 : 3 : 4 비율', { bg: 'rgba(47,107,255,.22)', fg: '#9DBBFF' });
      chip(tag, 'Langfuse v4 · AI Gateway', { bg: 'rgba(124,92,255,.22)', fg: '#C7B8FF' });
      const repoA = h('a', 'edu-sheet-btn', tag, '💻 GitHub 코드 ↗');
      repoA.href = REPO_URL; repoA.target = '_blank'; repoA.rel = 'noopener noreferrer';
      A(tag, 'fade', 0, { dur: 0.4 });

      const qrBox = h('div', 'row abs', el);
      qrBox.style.cssText = 'right:110px;top:170px;gap:20px';
      qrBox.innerHTML = `<a class="qr-slide-card" href="https://www.linkedin.com/in/oh-sanghun-5a5b11b9/" target="_blank" rel="noopener noreferrer">
          <img src="assets/qr_linkedin.svg" alt="LinkedIn QR"><span>LinkedIn</span>
        </a>
        <a class="qr-slide-card" href="https://www.facebook.com/otter.oh" target="_blank" rel="noopener noreferrer">
          <img src="assets/qr_facebook.svg" alt="Facebook QR"><span>Facebook</span>
        </a>`;
      A(qrBox, 'fade', 0.2, { dur: 0.45 });

      const hero = h('div', 'abs', el);
      hero.style.cssText = 'left:110px;top:210px;width:1280px';
      h('div', 'h1', hero, '급여 1원 틀리면 배포 못 합니다:<br><span class="hl">틀리지 않는 실전 AI 에이전트</span>').style.cssText = 'font-size:62px;line-height:1.18';
      h('div', 'b1', hero, '데모는 10분, 운영은 지옥인 시대는 끝났다 — <b>LangChain·LangGraph 설계</b>부터 <b>코드 0줄 추적</b>, <b>자동 회귀 테스트</b>까지 끝내는 실무 검증 교과서<br>노동법 · 취업규칙 · 1원 단위 급여 산식을 <b>Langfuse v4로 관측하고 숫자로 증명</b>합니다').style.cssText = 'margin-top:24px;color:#AEB8D3;font-size:26px';
      A(hero, 'up', 0.12, { dur: 0.55 });

      const w = win(el, { x: 110, y: 635, w: 1700, h: 280, dark: true, title: 'quickstart.sh — 오프라인 폴백 내장 · 키 없이 즉시 실행' });
      w.body.innerHTML = `<div class="term"><span class="p">$</span>git clone ${REPO_URL}.git && cd learn_LangGraph-Fuse && cp .env.local.example .env.local
<span class="p">$</span>cd dockers && ./run.sh --profile all up -d --build   <span class="o"># PostgreSQL + Langfuse + App 컨테이너</span>
<span class="p">$</span>uv run python chapters/ch10_closed_loop_and_cicd_gate/03_cicd_regression_gate.py   <span class="o"># 4대 게이트 PASS</span>
<span class="o"># 웹 PPT 단축키: → / Space(다음) · ←(이전) · O(전체 목차) · P(발표자 창) · F(전체 화면) · Home(${PAGES_URL})</span></div>`;
      A(w.el, 'up', 0.28, { dur: 0.5 });

      abbr(el, [
        ['AX', 'AI Transformation'],
        ['CI', 'Continuous Integration'],
        ['QR', 'Quick Response'],
        ['PII', 'Personally Identifiable Information'],
      ], { noChrome: true });
    },
  });

  // 2. 통합 아키텍처 개요
  DECK.slide({
    id: 'target-architecture',
    part: 'opening',
    chap: '통합 아키텍처',
    theme: 'white',
    title: '전체 아키텍처: LangChain(10%) → LangGraph(20%) → Langfuse v4(30%) → 실무 검증(40%)',
    notes: '10개 챕터가 모두 하나의 도메인(PayLaw-Guard: 노동법·취업규칙·급여 검산)과 하나의 50건 골든 데이터셋 위에서 이어집니다. 원칙은 계산은 코드가, 해석은 LLM이, 승인은 사람이, 증명은 Langfuse가.',
    build(el, A) {
      const T = title(el, 'SYSTEM ARCHITECTURE', '하나의 도메인으로 관통하는 <span class="hb">4 Parts</span> 와 <span class="hl">1 : 2 : 3 : 4</span> 비율', { y: 52 });
      A(T.t, 'up', 0, { dur: 0.4 });

      const cols = [
        ['PART 1 · LangChain 10%', 'Ch.01', '에이전트 3대 요소, 사내 vLLM vs 상용 LLM 추상화, 4대 메시지 격리, RunnableLambda 급여 산식 분리', '#DCE6FF', '#1E4FD0'],
        ['PART 2 · LangGraph 20%', 'Ch.02 ~ Ch.03', '유리조건 우선 ReAct 루프, 최저임금 가드레일, Supervisor 멀티 에이전트, Read-Only MCP, HITL interrupt', '#E6E0FF', '#5B3FD6'],
        ['PART 3 · Langfuse v4 30%', 'Ch.04 ~ Ch.06', 'AI Gateway(FULL) Zero-Code, PII 마스킹, W3C traceparent 병합, 무배포 프롬프트 승격, 급여일 Pulse', '#FDEFD3', '#9A5B00'],
        ['PART 4 · 실무 검증 40%', 'Ch.07 ~ Ch.10', '1원 단위 검산, 3대 루브릭·Cohen\'s κ, 50건 골든셋·레드팀, CI/CD 배포 차단 게이트', '#FFE1E1', '#C82333'],
      ];
      cols.forEach(([k, ch, d, bg, fg], i) => {
        const c = card(el, { x: 100 + i * 440, y: 215, w: 410, h: 400, pad: 26 });
        c.innerHTML = `<span class="chip" style="background:${bg};color:${fg}">${ch}</span>
          <div class="h3" style="margin-top:16px;font-size:34px">${k}</div>
          <div class="b2" style="margin-top:14px;font-size:25px">${d}</div>`;
        A(c, 'up', 0.1 + i * 0.08, { dur: 0.4 });
      });

      const bot = card(el, { x: 100, y: 650, w: 1720, h: 285, pad: 28 });
      bot.innerHTML = `<div class="row" style="justify-content:space-between;align-items:center;flex-wrap:wrap;gap:12px">
        <div class="h3">공통 실행 기반: <code>.env.local</code> + <code>ai_provider.py (BaseAIProvider)</code></div>
        <a class="viz-pill" href="viz/ch01_langchain_paylaw_foundation.html" target="_blank" rel="noopener noreferrer">🎨 Ch.01 시각화 열기 ↗</a>
      </div>
      <div class="b2" style="margin-top:14px">• <b>Any-AI 인터페이스:</b> <code>AI_PROVIDER=vllm | gateway | openai | anthropic | gemini | ollama | offline</code> 설정만으로 전 챕터 모델 교체<br>
      • <b>핵심 원칙:</b> <span class="hb">계산은 코드가</span> · <span class="hl">해석은 LLM이</span> · <span class="hv">승인은 사람이</span> · <span class="ha">증명은 Langfuse가</span></div>`;
      A(bot, 'up', 0.42, { dur: 0.4 });

      abbr(el, [
        ['vLLM', 'Virtual Large Language Model'],
        ['HITL', 'Human-in-the-Loop'],
        ['MCP', 'Model Context Protocol'],
        ['OTLP', 'OpenTelemetry Protocol'],
        ['CI/CD', 'Continuous Integration / Delivery'],
      ]);
    },
  });

  // 3. 40시간 커리큘럼 시간표
  DECK.slide({
    id: 'timetable',
    part: 'opening',
    chap: '40시간 편성표',
    theme: 'paper',
    title: '5일 · 40시간 편성표: 챕터별 도달 목표',
    notes: '하루 8시간(오전 4H · 오후 4H) 5일 과정입니다. 오프라인 폴백 프로바이더가 내장되어 API 키가 없어도 모든 실습이 재현됩니다. 사전 필요 지식은 DevOps와 Prompt Engineering입니다.',
    build(el, A) {
      const T = title(el, 'CURRICULUM · 40 HOURS', '5일 완주 <span class="hb">편성표</span> · 사전 지식 <span class="hl">DevOps · Prompt Engineering</span>', { y: 52 });
      A(T.t, 'up', 0, { dur: 0.4 });

      const c = card(el, { x: 100, y: 215, w: 1720, h: 720, pad: 22 });
      c.innerHTML = `<table class="tbl tbl-sm tbl-timetable">
        <thead><tr><th>일차 / 시간</th><th>Part (비중)</th><th>챕터</th><th>핵심 도달 목표 및 산출물</th></tr></thead>
        <tbody>
          <tr><td>Day 1 AM · 4H</td><td>LangChain (10%)</td><td><b>Ch.01</b></td><td>3대 요소 · vLLM 추상화 · 4대 메시지 격리 · <code>RunnableLambda</code> 할증 수당 검산</td></tr>
          <tr><td>Day 1 PM · 4H</td><td rowspan="2">LangGraph (20%)</td><td><b>Ch.02</b></td><td>입사 11개월 연차(법정 11일 vs 사내 8일 무효) 유리조건 우선 · 최저임금 가드레일</td></tr>
          <tr><td>Day 2 AM · 4H</td><td><b>Ch.03</b></td><td>노동법·사내정책·급여검산 Supervisor · Read-Only MCP · 해고/징계 HITL 승인</td></tr>
          <tr><td>Day 2 PM · 4H</td><td rowspan="3">Langfuse v4 (30%)</td><td><b>Ch.04</b></td><td>분산 스택 진단 · AI Gateway(FULL) 표준 헤더(8 KiB 이하) · PII 마스킹 평문 유출 0건</td></tr>
          <tr><td>Day 3 AM · 4H</td><td><b>Ch.05</b></td><td>W3C traceparent 단일 Trace 병합 · 15.8초 병목 해부(→ 2.1초)</td></tr>
          <tr><td>Day 3 PM · 4H</td><td><b>Ch.06</b></td><td>2027 최저임금 무배포 승격 · 급여 vLLM 강제 · 25일 급여일 Pulse 알람</td></tr>
          <tr><td>Day 4 AM · 4H</td><td rowspan="4">실무 LLM 검증 (40%)</td><td><b>Ch.07</b></td><td>4단계 검증 피라미드 · 1원 단위 교차 검산 · <code>langfuse-trace-id</code> Score</td></tr>
          <tr><td>Day 4 PM · 4H</td><td><b>Ch.08</b></td><td>3대 법률 루브릭 · Observation 경로 평가 · Cohen's κ 보정</td></tr>
          <tr><td>Day 5 AM · 4H</td><td><b>Ch.09</b></td><td>4대 실패 택소노미 · 50건 골든셋 · 레드팀 방어율 100%</td></tr>
          <tr><td>Day 5 PM · 4H</td><td><b>Ch.10</b></td><td>50건 전수 실험 · 파레토 최적화 · CI/CD 배포 차단 게이트</td></tr>
        </tbody>
      </table>`;
      A(c, 'up', 0.1, { dur: 0.45 });

      abbr(el, [
        ['AM/PM', '오전 / 오후 세션'],
        ['κ', 'Cohen\'s Kappa (평가자 일치도)'],
        ['FULL', 'Gateway 입출력 전체 수집 모드'],
      ]);
    },
  });
})();
