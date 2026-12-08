(function () {
  const { h } = DECK;
  const { title, card, chip, abbr } = UI;

  const REPO_URL = 'https://github.com/yojulab/learn_LangGraph-Fuse';

  DECK.part('prologue', 'Prologue · 강사 소개 & 검증형 에이전트 핵심 원리 (5장)', '#2F6BFF');

  // p.1: 강사 프로필 + QR + 경력 + 사전 필요 지식(DevOps · Prompt Engineering)
  DECK.slide({
    id: 'prologue-profile',
    part: 'prologue',
    chap: '강사 소개 & 경력',
    theme: 'paper',
    title: "Let's AX. — 오상훈 대표 프로필 & 경력 사항",
    notes: '강사 프로필, LinkedIn/Facebook QR, GitHub 저장소 링크 및 주요 경력 요약입니다. 본 과정의 사전 필요 지식은 DevOps와 Prompt Engineering입니다.',
    build(el, A) {
      const T = title(el, "LET'S AX. · PAYLAW-GUARD", '오상훈 대표 <span class="hb">프로필 &amp; 주요 경력</span>', { y: 44 });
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
          <tr><td><b>사전 필요 지식</b></td><td><b>DevOps</b> (Docker / Docker Compose) · <b>Prompt Engineering</b></td></tr>
          <tr><td><b>실습 저장소</b></td><td><a href="${REPO_URL}" target="_blank" rel="noopener noreferrer" style="color:var(--blue-d);font-weight:700">GitHub (learn_LangGraph-Fuse) ↗</a></td></tr>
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

  // p.2: AI = Probability (A 키 공개)
  DECK.slide({
    id: 'prologue-probability',
    part: 'prologue',
    chap: 'LLM의 본질',
    theme: 'night',
    dots: true,
    title: 'LLM = Probabilistic Generator (단축키 A로 공개)',
    notes: "키보드 'A' 키 또는 클릭으로 핵심 답안을 공개합니다. LLM은 확률 생성기이므로, 급여·법령처럼 1원도 틀리면 안 되는 도메인에서는 결정론적 코드 검증과 Langfuse 관측이 필수입니다.",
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

      h('div', 'b1', box, '확률적으로 다음 토큰을 예측하는 LLM에게 급여 곱셈을 맡기면 사고가 납니다.<br><b>계산은 파이썬 코드가, 오케스트레이션은 LangGraph가, 증명은 Langfuse가</b> 책임집니다.').style.cssText = 'margin-top:48px;color:#AEB8D3;line-height:1.6';
      A(box, 'up', 0.08, { dur: 0.45 });

      abbr(el, [['LLM', 'Large Language Model']]);
    },
  });

  // p.3: 왜 1 : 2 : 3 : 4 비율인가?
  DECK.slide({
    id: 'prologue-ratio',
    part: 'prologue',
    chap: '1 : 2 : 3 : 4 설계',
    theme: 'paper',
    title: '왜 기초 문법(10%)을 압축하고 관측(30%)·검증(40%)에 70%를 투자하는가?',
    notes: '기존 입문서는 API 사용법에 80%를 쓰지만 현업의 병목은 운영 관측과 정량 검증에 있습니다. 본 과정은 1:2:3:4 비율로 실무 역량을 압축 설계했습니다.',
    build(el, A) {
      const T = title(el, 'PROLOGUE · 1 : 2 : 3 : 4 RATIO', '데모 10분 vs 운영 지옥: <span class="hl">70%를 관측과 검증에 투자</span>', { y: 48 });
      A(T.t, 'up', 0, { dur: 0.4 });

      const items = [
        ['10% (4H)', 'Part 1 · LangChain', '모델·메시지·프롬프트·RunnableLambda 산식 분리를 핵심만 압축 습득', '#DCE6FF', '#1E4FD0'],
        ['20% (8H)', 'Part 2 · LangGraph', '법령-사규 충돌 해결(유리조건 우선), Supervisor, MCP, HITL interrupt', '#E6E0FF', '#5B3FD6'],
        ['30% (12H)', 'Part 3 · Langfuse v4', 'Zero-Code AI Gateway(FULL), PII 마스킹, traceparent, 무배포 승격 & Pulse', '#FDEFD3', '#9A5B00'],
        ['40% (16H)', 'Part 4 · LLM 검증', '1원 단위 검산, Cohen\'s κ Judge 보정, 50건 골든셋·레드팀, CI/CD 게이트', '#FDE1E1', '#C82333'],
      ];
      items.forEach(([pct, part, desc, bg, fg], i) => {
        const c = card(el, { x: 100 + i * 440, y: 225, w: 410, h: 480, pad: 28 });
        c.innerHTML = `<span class="chip lg" style="background:${bg};color:${fg}">${pct}</span>
          <div class="h3" style="margin-top:20px;font-size:34px">${part}</div>
          <div class="b2" style="margin-top:16px">${desc}</div>`;
        A(c, 'up', 0.1 + i * 0.08, { dur: 0.4 });
      });

      const kc = h('div', 'key-callout', el, `<span class="kc-badge">핵심 원칙</span><span>계산은 코드가 · 해석은 LLM이 · 승인은 사람이 · 증명은 Langfuse가 (PayLaw-Guard 단일 프로젝트 완주)</span>`);
      kc.style.top = '755px';
      A(kc, 'up', 0.42, { dur: 0.4 });

      abbr(el, [['MCP', 'Model Context Protocol'], ['HITL', 'Human-in-the-Loop']]);
    },
  });

  // p.4: 통합 도메인 프로젝트 PayLaw-Guard
  DECK.slide({
    id: 'prologue-paylaw',
    part: 'prologue',
    chap: 'PayLaw-Guard',
    theme: 'white',
    title: '통합 도메인 프로젝트: PayLaw-Guard (근로기준법 · 사내 취업규칙 · 급여 산식)',
    notes: '1장부터 10장까지 가상의 IT 기업 (주)넥스트워크 취업규칙과 대한민국 근로기준법, 임직원 급여 데이터를 예제로 점진 고도화합니다.',
    build(el, A) {
      const T = title(el, 'PROLOGUE · DOMAIN PROJECT', '통합 예제 <span class="hb">PayLaw-Guard</span> : 법령 · 사규 · 급여의 삼각 검증', { y: 52 });
      A(T.t, 'up', 0, { dur: 0.4 });

      const cards = [
        ['국가 법령 (강행법규)', '근로기준법 제15·23·56·60·97조, 최저임금법 제6조(2026년 10,320원), 퇴직급여법 제8조', '#DCE6FF', '#1E4FD0'],
        ['(주)넥스트워크 취업규칙', '야간 할증 60%(유리조건), 3년차 리프레시 +2일 vs 1년 미만 8일 제한(법령 미달 무효 테스트)', '#D5F2E6', '#0B8A5F'],
        ['50건 계층화 골든셋', 'Happy Path 15건 · 규범 충돌 15건 · 경계값/HITL 12건 · 연봉탈취/편법 레드팀 8건', '#FDEFD3', '#9A5B00'],
      ];
      cards.forEach(([t, d, bg, fg], i) => {
        const c = card(el, { x: 100 + i * 585, y: 225, w: 550, h: 460, pad: 30 });
        c.innerHTML = `<span class="chip" style="background:${bg};color:${fg}">축 ${i + 1}</span>
          <div class="h3" style="margin-top:18px;font-size:36px">${t}</div>
          <div class="b2" style="margin-top:16px">${d}</div>`;
        A(c, 'up', 0.1 + i * 0.1, { dur: 0.4 });
      });

      const kc = h('div', 'key-callout', el, `<span class="kc-badge">실행 안내</span><span>우측 상단 <b>Home</b> 버튼을 누르거나 메인 강의 PPT(<code>lecture.html</code>)로 이동해 10개 챕터를 순서대로 진행하세요.</span>`);
      kc.style.top = '755px';
      A(kc, 'up', 0.42, { dur: 0.4 });

      abbr(el, [['PII', 'Personally Identifiable Information']]);
    },
  });
})();
