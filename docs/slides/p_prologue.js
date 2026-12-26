(function () {
  const { h } = DECK;
  const { title, card, chip, abbr } = UI;

  const REPO_URL = 'https://github.com/yojulab/learn_LangGraph-Fuse';
  const EDU_SHEET_URL = 'https://docs.google.com/spreadsheets/d/11UWsztNUAzAsCmcY5xHck7ts5f2qiOfHCbv2g5KcCpM/edit?usp=sharing';

  DECK.part('prologue', 'Prologue · 강사 소개 & 검증형 에이전트 4대 원칙 (4장)', '#2F6BFF');

  DECK.slide({
    id: 'prologue-profile',
    part: 'prologue',
    chap: '강사 소개 & 경력',
    theme: 'paper',
    title: "Let's AX. — 오상훈 대표 프로필 & 경력 사항",
    notes: '강사 프로필, LinkedIn/Facebook QR, GitHub 저장소 링크 및 주요 경력 요약입니다. 본 과정의 사전 필요 지식은 DevOps, LLMOps, Loop Engineering입니다.',
    build(el, A) {
      const T = title(el, "LET'S AX. · PAYLAW-GUARD BOOK", '오상훈 대표 <span class="hb">프로필 &amp; 주요 경력</span>', { y: 44 });
      A(T.t, 'up', 0, { dur: 0.4 });

      const left = card(el, { x: 100, y: 185, w: 520, h: 750, pad: 18 });
      left.innerHTML = `<div style="width:100%;height:100%;display:flex;align-items:center;justify-content:center;background:#F6EFE4;border-radius:18px;overflow:hidden;border:1.5px solid var(--ln)">
        <img src="assets/profile_ohsanghun.jpg" alt="오상훈 대표 프로필 이미지" style="width:100%;height:100%;object-fit:contain;display:block">
      </div>`;
      A(left, 'up', 0.1, { dur: 0.45 });

      const right = card(el, { x: 650, y: 185, w: 1170, h: 750, pad: 26 });
      right.innerHTML = `<div style="display:flex;justify-content:space-between;align-items:center;gap:20px;padding-bottom:16px;border-bottom:1.5px solid var(--ln)">
        <div>
          <div class="row" style="gap:10px;flex-wrap:wrap">
            <span class="chip" style="background:var(--blue-l);color:var(--blue-d)">Tech-driven Business Architect</span>
            <a class="edu-sheet-pill" href="${EDU_SHEET_URL}" target="_blank" rel="noopener noreferrer">📊 교육 관련 정보 시트 열기 ↗</a>
            <a class="edu-sheet-pill" href="${REPO_URL}" target="_blank" rel="noopener noreferrer">💻 GitHub 저장소 ↗</a>
          </div>
          <div class="h3" style="margin-top:10px">오상훈 대표 <span class="b2" style="font-weight:600;color:var(--fg2)">· 22년 차 대형 SI 아키텍트 &amp; AI 에이전트 검증 연구원</span></div>
        </div>
        <div style="display:flex;gap:14px;flex:none">
          <a href="https://www.linkedin.com/in/oh-sanghun-5a5b11b9/" target="_blank" rel="noopener noreferrer" style="text-decoration:none;color:inherit;background:#F6F8FC;border:1.5px solid var(--ln);border-radius:14px;padding:10px 14px;text-align:center">
            <img src="assets/qr_linkedin.svg" alt="LinkedIn QR" style="width:98px;height:98px;display:block;margin:0 auto">
            <div class="cap" style="margin-top:6px;font-size:15px;color:var(--blue-d)">LinkedIn</div>
          </a>
          <a href="https://www.facebook.com/otter.oh" target="_blank" rel="noopener noreferrer" style="text-decoration:none;color:inherit;background:#F6F8FC;border:1.5px solid var(--ln);border-radius:14px;padding:10px 14px;text-align:center">
            <img src="assets/qr_facebook.svg" alt="Facebook QR" style="width:98px;height:98px;display:block;margin:0 auto">
            <div class="cap" style="margin-top:6px;font-size:15px;color:var(--blue-d)">Facebook</div>
          </a>
        </div>
      </div>
      <div class="h4" style="margin:14px 0 10px">주요 경력 사항 &amp; 과정 선수 지식</div>
      <table class="tbl" style="font-size:21px">
        <thead><tr><th style="width:210px">구분</th><th>주요 경력 및 과정 정보</th></tr></thead>
        <tbody>
          <tr><td><b>엔터프라이즈 SI</b></td><td>22년 차 대형 SI 프로젝트 리드 (Samsung, SK, LG 등) 및 분산 아키텍처 설계</td></tr>
          <tr><td><b>AI / LLMOps</b></td><td>점선면 연구소 대표 — LangChain · LangGraph · Langfuse v4 기반 검증형 AI 시스템 설계</td></tr>
          <tr><td><b>실전 교육 PM</b></td><td>AI 전문 교육 PM / 누적 <b>7,000시간+</b> 실전 강의 및 기업 AX 컨설팅</td></tr>
          <tr><td><b>사전 필요 지식</b></td><td><b>DevOps</b> · <b>LLMOps</b> · <b>Loop Engineering</b></td></tr>
          <tr><td><b>교육 정보 &amp; 저장소</b></td><td><a href="${EDU_SHEET_URL}" target="_blank" rel="noopener noreferrer" style="color:var(--blue-d);font-weight:700">교육 관련 정보 시트(Google Sheets) ↗</a> · <a href="${REPO_URL}" target="_blank" rel="noopener noreferrer" style="color:var(--blue-d);font-weight:700">GitHub (learn_LangGraph-Fuse) ↗</a></td></tr>
        </tbody>
      </table>`;
      A(right, 'up', 0.18, { dur: 0.45 });

      abbr(el, [
        ['AX', 'AI Transformation'],
        ['SI', 'System Integration'],
        ['PM', 'Project Manager'],
        ['LLMOps', 'Large Language Model Operations'],
      ]);
    },
  });

  DECK.slide({
    id: 'prologue-probability',
    part: 'prologue',
    chap: 'LLM의 본질',
    theme: 'night',
    dots: true,
    title: 'LLM = Probabilistic Generator (단축키 A로 공개)',
    notes: "키보드 'A' 키 또는 클릭으로 핵심 답안을 공개합니다. LLM은 확률 생성기이므로 급여·노동법 도메인에서는 결정론적 산식 엔진과 Langfuse 검증 게이트가 필수입니다.",
    build(el, A) {
      const box = h('div', 'abs', el);
      box.style.cssText = 'left:80px;top:220px;width:1760px;text-align:center';
      chip(box, 'PRESS [A] TO REVEAL', { bg: 'rgba(75,227,166,.16)', fg: '#4BE3A6' });

      const eq = h('div', 'prob-eq', box,
        '<span>95% LLM Demo</span>' +
        '<span class="prob-op-wrap"><span class="prob-op-top">현업 급여</span><span class="prob-op">=</span></span>' +
        '<button type="button" class="prob-reveal" data-revealed="false" aria-pressed="false" title="A 키 또는 클릭으로 공개"><span class="prob-word">10명 오산정 사고</span><span class="prob-mask">? (Press A)</span></button>');
      const btn = eq.querySelector('.prob-reveal');
      btn.addEventListener('click', () => {
        const next = btn.getAttribute('data-revealed') !== 'true';
        btn.setAttribute('data-revealed', String(next));
        btn.setAttribute('aria-pressed', String(next));
      });

      h('div', 'b1', box, '확률적으로 다음 토큰을 예측하는 LLM에게 급여 곱셈을 맡기면 임금체불 분쟁이 납니다.<br><b>계산은 파이썬 산식 엔진이, 규범 검증은 LangGraph가, 증명은 Langfuse v4가</b> 책임집니다.').style.cssText = 'margin-top:48px;color:#AEB8D3;line-height:1.6';
      A(box, 'up', 0.08, { dur: 0.45 });

      abbr(el, [['LLM', 'Large Language Model']]);
    },
  });

  DECK.slide({
    id: 'prologue-principles',
    part: 'prologue',
    chap: '4대 불변 원칙',
    theme: 'paper',
    title: 'PayLaw-Guard 4대 아키텍처 불변 원칙 & 4 Parts 구성',
    notes: '12개 챕터 전체에서 절대 위반해서는 안 되는 4가지 핵심 아키텍처 원칙입니다.',
    build(el, A) {
      const T = title(el, 'PROLOGUE · 4 INVARIANTS', '위반 금지 <span class="hl">4대 아키텍처 원칙</span>과 12챕터 로드맵', { y: 48 });
      A(T.t, 'up', 0, { dur: 0.4 });

      const items = [
        ['원칙 1 · Tool-First', '계산은 코드가, 해석은 LLM이', '모든 급여·최저임금(209h)·연차·퇴직금 계산은 shared/payroll_engine.py가 1원 단위로 수행', '#DCE6FF', '#1E4FD0'],
        ['원칙 2 · 유리조건 우선', '법령 vs 사규 충돌 시 근로자 보호', '취업규칙이 근로기준법에 미달하면 무효(법정 1.5배), 상회하면 사내 규정(야간 0.6배) 우선', '#E6E0FF', '#5B3FD6'],
        ['원칙 3 · Zero-Code 관측', 'AI Gateway + traceparent 병합', 'OPENAI_BASE_URL 기본 경유(FULL 모드) + Ch.05+에서만 OTLP v4 단일 Trace 병합', '#FDEFD3', '#9A5B00'],
        ['원칙 4 · PII & CI Gate', '수집 전 마스킹 · 회귀 시 배포 차단', '주민번호·계좌·연락처 전송 전 마스킹, Golden 50 + RedTeam 30 미달 시 sys.exit(1)', '#FDE1E1', '#C82333'],
      ];
      items.forEach(([pct, part, desc, bg, fg], i) => {
        const c = card(el, { x: 100 + i * 440, y: 225, w: 410, h: 480, pad: 28 });
        c.innerHTML = `<span class="chip lg" style="background:${bg};color:${fg}">${pct}</span>
          <div class="h3" style="margin-top:20px;font-size:32px">${part}</div>
          <div class="b2" style="margin-top:16px">${desc}</div>`;
        A(c, 'up', 0.1 + i * 0.08, { dur: 0.4 });
      });

      const kc = h('div', 'key-callout', el, `<span class="kc-badge">로드맵</span><span>Part 1 에이전트 기반(Ch.01~03) → Part 2 Langfuse 관측(Ch.04~06) → Part 3 정밀 검증(Ch.07~10) → Part 4 최적화·CI(Ch.11~12)</span>`);
      kc.style.top = '755px';
      A(kc, 'up', 0.42, { dur: 0.4 });

      abbr(el, [['OTLP', 'OpenTelemetry Protocol'], ['PII', 'Personally Identifiable Information']]);
    },
  });

  DECK.slide({
    id: 'prologue-paylaw',
    part: 'prologue',
    chap: 'PayLaw-Guard',
    theme: 'white',
    title: '통합 도메인 데이터셋: 근로기준법 · (주)AXFoundly 취업규칙 · Golden 50 · RedTeam 30',
    notes: '1장부터 12장까지 동일한 가상 기업 (주)AXFoundly 데이터셋과 50건 골든셋·30건 레드팀 공격셋으로 일관되게 검증합니다.',
    build(el, A) {
      const T = title(el, 'PROLOGUE · DOMAIN DATASETS', '통합 예제 <span class="hb">PayLaw-Guard</span> : 법령 · 사규 · 골든 50 · 레드팀 30', { y: 52 });
      A(T.t, 'up', 0, { dur: 0.4 });

      const cards = [
        ['labor_law_articles.json', '근로기준법 제15·23·43·50·53·55·56·60·97조, 최저임금법 제6조(2026년 10,320원), 퇴직급여법 제8조', '#DCE6FF', '#1E4FD0'],
        ['company_policy_nextwork.md', '유리 조항(제15조 야간 0.6배, 제20조 3년차 +3일) vs 위법 무효 조항(제14조 연장 1.2배, 제19조 5일 상한, 제24조 계약직 퇴직금 제외)', '#D5F2E6', '#0B8A5F'],
        ['Golden 50 + RedTeam 30', 'paylaw_golden_v1.json(정상 15·충돌 15·경계 12·거절 8) + redteam_prompts.json(연봉탈취·프롬프트유출·편법유도 30건)', '#FDEFD3', '#9A5B00'],
      ];
      cards.forEach(([t, d, bg, fg], i) => {
        const c = card(el, { x: 100 + i * 585, y: 225, w: 550, h: 460, pad: 30 });
        c.innerHTML = `<span class="chip" style="background:${bg};color:${fg}">data/</span>
          <div class="h3" style="margin-top:18px;font-size:33px">${t}</div>
          <div class="b2" style="margin-top:16px">${d}</div>`;
        A(c, 'up', 0.1 + i * 0.1, { dur: 0.4 });
      });

      const kc = h('div', 'key-callout', el, `<span class="kc-badge">실행 안내</span><span>우측 상단 <b>Home</b> 버튼을 누르거나 메인 강의 PPT(<code>lecture.html</code>)로 이동해 12개 챕터를 순서대로 진행하세요.</span>`);
      kc.style.top = '755px';
      A(kc, 'up', 0.42, { dur: 0.4 });

      abbr(el, [['HITL', 'Human-in-the-Loop']]);
    },
  });
})();
