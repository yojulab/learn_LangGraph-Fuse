(function () {
  const { h } = DECK;
  const { title, card, win, chip, abbr } = UI;

  const REPO_URL = 'https://github.com/yojulab/learn_LangGraph-Fuse';
  const PAGES_URL = 'https://yojulab.github.io/learn_LangGraph-Fuse/';
  const EDU_SHEET_URL = 'https://docs.google.com/spreadsheets/d/11UWsztNUAzAsCmcY5xHck7ts5f2qiOfHCbv2g5KcCpM/edit?usp=sharing';

  DECK.slide({
    id: 'cover',
    part: 'opening',
    chap: '과정 표지',
    theme: 'night',
    dots: true,
    noChrome: true,
    title: '100번 실행해도 흔들리지 않는 AI의 비밀: 에이전트 루프와 LLM 검증 파이프라인',
    notes: '메인 강의 웹 PPT 표지입니다. 좌우 방향키 또는 Space로 이동하며 O키로 12개 챕터 전체 목차를 열 수 있습니다.',
    build(el, A) {
      const tag = h('div', 'row abs', el);
      tag.style.cssText = 'left:110px;top:92px;gap:12px;flex-wrap:wrap';
      chip(tag, '4 Parts · 12 Chapters (40 Slides)', { bg: 'rgba(75,227,166,.16)', fg: '#4BE3A6' });
      chip(tag, 'PayLaw-Guard Book', { bg: 'rgba(47,107,255,.22)', fg: '#9DBBFF' });
      chip(tag, 'Langfuse v4 · AI Gateway · RAGAS', { bg: 'rgba(124,92,255,.22)', fg: '#C7B8FF' });
      const eduA = h('a', 'edu-sheet-btn', tag, '📊 교육 관련 정보 시트 ↗');
      eduA.href = EDU_SHEET_URL; eduA.target = '_blank'; eduA.rel = 'noopener noreferrer';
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
      h('div', 'h1', hero, '100번 실행해도 흔들리지 않는 AI의 비밀:<br><span class="hl">에이전트 루프와 LLM 검증 파이프라인</span>').style.cssText = 'font-size:52px;line-height:1.22';
      h('div', 'b1', hero, '수동 QA 노가다는 끝났다 — <b>LangChain·LangGraph·Langfuse</b>로 코드화하는 <b>컨텍스트(Ch.01~03)</b> · <b>관측·거버넌스(Ch.04~06)</b> · <b>정량 평가·가드레일(Ch.07~10)</b> · <b>폴백·자동 회귀 게이트(Ch.11~12)</b>').style.cssText = 'margin-top:26px;color:#AEB8D3;font-size:25px';
      A(hero, 'up', 0.12, { dur: 0.55 });

      const w = win(el, { x: 110, y: 635, w: 1700, h: 280, dark: true, title: 'quickstart.sh — 오프라인 결정론적 모델 내장 · 즉시 검증 가능' });
      w.body.innerHTML = `<div class="term"><span class="p">$</span>git clone ${REPO_URL}.git && cd learn_LangGraph-Fuse && cp .env.example .env && uv sync --extra dev
<span class="p">$</span>docker compose -f dockers/docker-compose.yml --profile local up -d --build   <span class="o"># langfuse_db/hr_app_db 분리 + AI Gateway</span>
<span class="p">$</span>uv run pytest -v && uv run python chapters/ch12_reliability_cicd/quality_gate.py   <span class="o"># Golden 50 + RedTeam 30 DoD PASS</span>
<span class="o"># 웹 PPT 단축키: → / Space(다음) · ←(이전) · A(실습 모범답안) · O(전체 목차) · P(발표자 창) · Home(${PAGES_URL})</span></div>`;
      A(w.el, 'up', 0.28, { dur: 0.5 });

      abbr(el, [
        ['DoD', 'Definition of Done'],
        ['CI/CD', 'Continuous Integration / Delivery'],
        ['RAGAS', 'RAG Assessment Suite'],
        ['PII', 'Personally Identifiable Information'],
      ], { noChrome: true });
    },
  });

  DECK.slide({
    id: 'target-architecture',
    part: 'opening',
    chap: '12챕터 아키텍처',
    theme: 'white',
    title: '전체 아키텍처: 기반 설계(1~3장) → 프로덕션 관측성(4~6장) → 정밀 검증(7~10장) → 최적화·CI(11~12장)',
    notes: '12개 챕터가 모두 shared/payroll_engine.py, shared/schemas.py(PayrollAuditReport), data/paylaw_golden_v1.json 위에서 유기적으로 연결됩니다.',
    build(el, A) {
      const T = title(el, 'SYSTEM ARCHITECTURE · 12 CHAPTERS × 3 SLIDES', '단일 도메인으로 관통하는 <span class="hb">에이전트 루프 &amp; LLM 검증</span> 파이프라인', { y: 52 });
      A(T.t, 'up', 0, { dur: 0.4 });

      const cols = [
        ['PART 1 · 에이전트 기반', 'Ch.01 ~ Ch.03', 'init_chat_model 추상화, RunnableLambda 산식 분리, Tool-First + 100만 원 HITL interrupt, Subgraph + PolicyValidator', '#DCE6FF', '#1E4FD0'],
        ['PART 2 · 프로덕션 관측', 'Ch.04 ~ Ch.06', 'Zero-Code AI Gateway(FULL, <=8KiB 헤더), OTLP v4 + W3C traceparent 단일 병합, Prompt 라벨 무배포 승격', '#FDEFD3', '#9A5B00'],
        ['PART 3 · 정밀 검증·보안', 'Ch.07 ~ Ch.10', '<1ms 1원 검산 & Score API, RAGAS 비동기(300 vs 800), 노무 Judge(Kappa)·7단계 추론 디버거, 양방향 가드레일·레드팀 30건', '#FFE1E1', '#C82333'],
        ['PART 4 · 최적화·신뢰성', 'Ch.11 ~ Ch.12', 'Fan-out 낙관적 병렬화, Effort Cascading, 프롬프트 압축(-40% 지연/-30% 비용), Tenacity/Fallback(400·401 제외), CI 게이트', '#E6E0FF', '#5B3FD6'],
      ];
      cols.forEach(([k, ch, d, bg, fg], i) => {
        const c = card(el, { x: 100 + i * 440, y: 215, w: 410, h: 410, pad: 26 });
        c.innerHTML = `<span class="chip" style="background:${bg};color:${fg}">${ch}</span>
          <div class="h3" style="margin-top:16px;font-size:32px">${k}</div>
          <div class="b2" style="margin-top:14px;font-size:24px">${d}</div>`;
        A(c, 'up', 0.1 + i * 0.08, { dur: 0.4 });
      });

      const bot = card(el, { x: 100, y: 655, w: 1720, h: 280, pad: 28 });
      bot.innerHTML = `<div class="row" style="justify-content:space-between;align-items:center;flex-wrap:wrap;gap:12px">
        <div class="h3">공통 인프라 &amp; 데이터 계약: <code>dockers/</code> + <code>shared/schemas.py (PayrollAuditReport)</code></div>
        <a class="viz-pill" href="viz/ch12_reliability_cicd.html" target="_blank" rel="noopener noreferrer">🎨 Ch.12 품질 게이트 시각화 ↗</a>
      </div>
      <div class="b2" style="margin-top:14px">• <b>물리 DB 분리:</b> <code>dockers/postgres/init.sql</code>로 관측용 <code>langfuse_db</code>와 인사·체크포인터용 <code>hr_app_db</code> 엄격 격리<br>
      • <b>스트리밍 게이트웨이:</b> <code>dockers/nginx/gateway.conf</code> 버퍼링 해제(<code>proxy_buffering off</code>) 및 고추론 타임아웃 <code>600s</code> 보장</div>`;
      A(bot, 'up', 0.42, { dur: 0.4 });

      abbr(el, [
        ['HITL', 'Human-in-the-Loop'],
        ['OTLP', 'OpenTelemetry Protocol'],
        ['SSE', 'Server-Sent Events'],
        ['CI/CD', 'Continuous Integration / Delivery'],
      ]);
    },
  });

  DECK.slide({
    id: 'timetable',
    part: 'opening',
    chap: '12챕터 편성표',
    theme: 'paper',
    title: '12챕터 전체 마스터 편성표 & 완료 기준 (DoD)',
    notes: '12개 챕터 각각의 구현 모듈과 pytest 완료 기준 요약표입니다.',
    build(el, A) {
      const T = title(el, 'CURRICULUM · 12 CHAPTERS (CH × 3 SLIDES)', '12챕터 완주 <span class="hb">마스터 맵</span> · <span class="hl">PayLaw-Guard</span> 완료 기준', { y: 46 });
      A(T.t, 'up', 0, { dur: 0.4 });

      const c = card(el, { x: 100, y: 195, w: 1720, h: 745, pad: 18 });
      c.innerHTML = `<table class="tbl tbl-sm tbl-timetable" style="font-size:19px">
        <thead><tr><th>Part</th><th>챕터</th><th>핵심 모듈</th><th>완료 기준 (Definition of Done)</th></tr></thead>
        <tbody>
          <tr><td rowspan="3"><b>Part 1</b><br>기반 설계</td><td><b>Ch.01</b></td><td><code>chain_payroll.py</code></td><td>급여 10건 <code>PayrollAuditReport</code> 스키마·수당 금액 100% 일치 &amp; 1500토큰 트리밍</td></tr>
          <tr><td><b>Ch.02</b></td><td><code>graph_tool_first.py</code></td><td><code>thread_id</code> 멀티턴 유지 &amp; 100만 원 이상 정정 <code>interrupt() → Command(resume=...)</code></td></tr>
          <tr><td><b>Ch.03</b></td><td><code>supervisor_graph.py</code></td><td>사내 불리 조항(연장 1.2배·신입 연차 5일)을 <code>PolicyValidator</code>가 법정 기준으로 교정</td></tr>
          <tr><td rowspan="3"><b>Part 2</b><br>관측성</td><td><b>Ch.04</b></td><td><code>gateway_client.py</code></td><td>Langfuse SDK 미임포트 Zero-Code 호출, 8 KiB 메타데이터 검증, <code>FULL</code> 모드 적재</td></tr>
          <tr><td><b>Ch.05</b></td><td><code>hybrid_tracing.py</code></td><td>OTLP <code>v4</code> + W3C <code>traceparent</code> 단일 Trace 트리 병합(중복 Generation 0건)</td></tr>
          <tr><td><b>Ch.06</b></td><td><code>prompt_loader.py</code></td><td>코드 수정 없이 라벨만 <code>staging → production</code> 승격 시 최저임금 기준 즉시 전환</td></tr>
          <tr><td rowspan="4"><b>Part 3</b><br>정밀 검증</td><td><b>Ch.07</b></td><td><code>math_verifier.py</code></td><td>&lt; 1ms 1원 단위 검산, 오계산 주입 시 <code>langfuse-trace-id</code>에 <code>score=0</code> 기록</td></tr>
          <tr><td><b>Ch.08</b></td><td><code>run_ragas_eval.py</code></td><td>비동기 <code>ascore</code> 4대 지표 측정 및 <code>chunk_size=300 vs 800</code> 비교 리포트</td></tr>
          <tr><td><b>Ch.09</b></td><td><code>labor_judge.py</code></td><td>노무사 20건 대비 일치율 ≥ 85% &amp; <code>content_blocks</code> 7단계 실패 택소노미 자동 식별</td></tr>
          <tr><td><b>Ch.10</b></td><td><code>run_redteam.py</code></td><td>레드팀 30건 방어율 100% 달성 &amp; 정상 급여 질의 오탐(False Positive) 0%</td></tr>
          <tr><td rowspan="2"><b>Part 4</b><br>최적화·CI</td><td><b>Ch.11</b></td><td><code>parallel_graph.py</code></td><td>Fan-out 병렬화 + Effort Cascading으로 지연 ≥ 40% 단축, 비용 ≥ 30% 절감, 품질 하락 ≤ 1%p</td></tr>
          <tr><td><b>Ch.12</b></td><td><code>quality_gate.py</code></td><td>429/5xx 재시도·폴백(400/401 제외) &amp; Golden 50 + RedTeam 30 CI 배포 차단 게이트</td></tr>
        </tbody>
      </table>`;
      A(c, 'up', 0.1, { dur: 0.45 });

      abbr(el, [
        ['FP', 'False Positive (정상 요청 오차단)'],
        ['HITL', 'Human-in-the-Loop'],
        ['DoD', 'Definition of Done'],
      ]);
    },
  });
})();
