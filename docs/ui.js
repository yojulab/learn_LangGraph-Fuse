/* UI 컴포넌트 헬퍼 — 타이틀, 창(.win), 터미널(.term), 카드(.card), 칩(.chip), 단원 실습+모범답안 토글(.labSlide) */
(function () {
  'use strict';
  const { css, h } = DECK;

  function place(el, x, y, w, hh) {
    el.classList.add('abs');
    css(el, { left: x + 'px', top: y + 'px' });
    if (w != null) el.style.width = w + 'px';
    if (hh != null) el.style.height = hh + 'px';
    return el;
  }

  function box(parent, x, y, w, hh, cls = '', html = '') {
    return place(h('div', cls, parent, html), x, y, w, hh);
  }

  function text(parent, cls, html, x, y, w) {
    const e = h('div', cls, parent, html);
    place(e, x, y, w);
    return e;
  }

  function title(parent, kicker, html, o = {}) {
    const x = o.x ?? 100, y = o.y ?? 70, w = o.w ?? 1720;
    const wrap = place(h('div', 'ttl', parent), x, y, w);
    if (kicker) h('div', 'k', wrap, kicker);
    const t = h('div', o.cls || 'h2', wrap, html);
    if (kicker) css(t, { marginTop: '14px' });
    if (o.align) css(wrap, { textAlign: o.align });
    return { wrap, t };
  }

  function card(parent, o = {}) {
    const c = h('div', 'card', parent);
    place(c, o.x ?? 100, o.y ?? 240, o.w ?? 520, o.h ?? null);
    if (o.pad != null) css(c, { padding: o.pad + 'px' });
    return c;
  }

  function win(parent, o = {}) {
    const w = h('div', 'win' + (o.dark ? ' dark' : ''), parent);
    place(w, o.x ?? 100, o.y ?? 240, o.w ?? 800, o.h ?? 500);
    const bar = h('div', 'win-bar', w);
    h('div', 'win-dots', bar, '<i></i><i></i><i></i>');
    if (o.title) h('span', '', bar, o.title);
    if (o.right) { const r = h('span', '', bar, o.right); css(r, { marginLeft: 'auto' }); }
    const body = h('div', 'win-body', w);
    return { el: w, body };
  }

  function chip(parent, txt, o = {}) {
    const c = h('span', 'chip' + (o.size ? ' ' + o.size : ''), parent, txt);
    css(c, { background: o.bg || '#DCE6FF', color: o.fg || '#1E4FD0' });
    if (o.x != null) place(c, o.x, o.y);
    return c;
  }

  function esc(str) {
    return String(str)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;');
  }

  function copyTextToClipboard(text, btn) {
    const done = () => {
      const prev = btn.textContent;
      btn.textContent = '✓ 복사 완료!';
      btn.classList.add('copied');
      setTimeout(() => { btn.textContent = prev; btn.classList.remove('copied'); }, 1600);
    };
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(done).catch(() => fallbackCopy(text, done));
    } else {
      fallbackCopy(text, done);
    }
  }

  function fallbackCopy(text, done) {
    const ta = document.createElement('textarea');
    ta.value = text;
    ta.style.cssText = 'position:fixed;left:-9999px;top:0';
    document.body.appendChild(ta);
    ta.select();
    try { document.execCommand('copy'); done(); } catch (_) {}
    ta.remove();
  }

  /* 프롬프트 복사 시 [...] 안내 블록 제외 정제 */
  function stripPromptBrackets(text) {
    if (!text) return '';
    return String(text).replace(/\[[^\]]*\]\s*/g, '').trim();
  }

  /* 단원별 실습 + 클릭 토글 모범 답안 한 페이지 빌더 */
  function buildLabSlide(el, A, spec) {
    const T = title(el, spec.kicker, spec.heading, { y: 60 });
    A(T.t, 'up', 0, { dur: 0.4 });

    const grid = h('div', 'lab-grid', el);

    // 좌측 컬럼: 기본은 '실습 미션' 카드가 꽉 차 있고, 'A' 토글 시 동일 카드 사이즈에 맞게 '실습 해결용 사용자 프롬프트'가 겹쳐(Overlay) 표시됨
    const leftCol = h('div', 'lab-left-col', grid);

    // 1) 'A' 모범 답안 열기 시 실습 미션 카드 위에 동일 사이즈로 겹쳐(Overlay) 표시되는 해결용 사용자 프롬프트
    const promptText = spec.userPrompt || (
      `[${spec.id || '실습'}] ${spec.missionTitle} 모범 답안을 재현하도록 필요한 디렉터리, 코드, 단위 테스트를 구현하고 실행 명령(${(spec.runCmd || '').replace(/\n/g, ' && ')})으로 검증해줘.`
    );
    const pBox = h('div', 'lab-prompt-box no-advance', leftCol);
    const pHead = h('div', 'lab-prompt-head', pBox);
    h('span', 'lab-prompt-title', pHead, '💬 실습 해결용 사용자 프롬프트 (모범 답안 재현)');
    const pActions = h('div', 'lab-prompt-actions', pHead);
    const copyBtn = h('button', 'btn-copy-prompt no-advance', pActions, '📋 프롬프트 복사');
    copyBtn.type = 'button';
    copyBtn.title = 'AI CLI 입력용 프롬프트 복사 ([...] 안내 태그 제외)';
    copyBtn.addEventListener('click', (e) => {
      e.stopPropagation();
      copyTextToClipboard(stripPromptBrackets(promptText), copyBtn);
    });
    const closeABtn = h('button', 'btn-lab-a btn-lab-a-close no-advance', pActions, '[A] 원상태');
    closeABtn.type = 'button';
    closeABtn.title = '실습 미션 카드로 되돌아가기 (단축키 A)';
    const pPre = h('pre', 'lab-prompt-text', pBox);
    pPre.setAttribute('role', 'region');
    pPre.setAttribute('aria-label', '실습 해결용 사용자 프롬프트');
    pPre.setAttribute('tabindex', '0');
    h('code', '', pPre, esc(promptText));

    // 2) 좌측 기본 카드: 실습 미션 카드 (leftCol 전체 영역 차지)
    const left = h('section', 'lab-mission', leftCol);
    left.setAttribute('aria-label', spec.missionTitle || '실습 과제');
    const durText = spec.duration === undefined ? '15분' : spec.duration;
    const durHtml = durText ? `<span class="cap" style="margin-left:12px">${esc(durText)}</span>` : '';
    const missionHead = h('div', 'row', left, `<span class="chip" style="background:var(--blue-l);color:var(--blue-d)">실습 미션</span>${durHtml}`);
    const openABtn = h('button', 'btn-lab-a no-advance', missionHead, '[A] 모범답안 &amp; 해결 프롬프트');
    openABtn.type = 'button';
    openABtn.title = '모범 답안과 해결 프롬프트 함께 보기 (단축키 A)';
    h('h3', 'h4', left, esc(spec.missionTitle));
    const ul = h('ul', 'lab-steps', left);
    (spec.steps || []).forEach(st => h('li', '', ul, st));
    const promptList = Array.isArray(spec.promptExamples) && spec.promptExamples.length
      ? spec.promptExamples.join('\n')
      : (spec.promptExamples || '');
    if (promptList) {
      h('div', 'cap', left, '사용자 입력 프롬프트 예시 (AI CLI 3선)');
      const cmdPre = h('pre', 'lab-cmd', left);
      cmdPre.setAttribute('role', 'region');
      cmdPre.setAttribute('aria-label', '사용자 입력 프롬프트 예시');
      cmdPre.setAttribute('tabindex', '0');
      h('code', '', cmdPre, esc(promptList));
    }

    A(leftCol, 'up', 0.12, { dur: 0.45 });

    // 우측: 클릭 시 열리는 모범 답안 (<details>/<summary>, heading 금지)
    const right = h('section', 'lab-solution', grid);
    right.setAttribute('aria-label', '모범 답안 토글');
    const det = h('details', 'answer-toggle', right);
    const sum = h('summary', '', det);
    h('span', '', sum, spec.answerLabel || '모범 답안 확인하기 (클릭하여 열기/닫기)');
    h('span', 'answer-badge', sum, spec.answerType || 'Tree + Code');
    const syncOverlay = () => {
      leftCol.classList.toggle('show-prompt', det.open);
    };
    det.addEventListener('toggle', syncOverlay);
    openABtn.addEventListener('click', (e) => {
      e.stopPropagation();
      det.open = !det.open;
      syncOverlay();
    });
    closeABtn.addEventListener('click', (e) => {
      e.stopPropagation();
      det.open = false;
      syncOverlay();
    });

    const body = h('div', 'answer-body', det);
    if (spec.answerSummary) {
      h('div', 'answer-hint', body, spec.answerSummary);
    }
    if (spec.tree) {
      const cap1 = h('div', 'cap', body, '파일 구조 (Tree)');
      cap1.id = spec.id + '-tree-cap';
      const preT = h('pre', 'tree', body);
      preT.setAttribute('role', 'region');
      preT.setAttribute('aria-labelledby', cap1.id);
      preT.setAttribute('tabindex', '0');
      h('code', '', preT, esc(spec.tree));
    }
    if (spec.answerCode) {
      const cap2 = h('div', 'cap', body, spec.codeCaption || '핵심 구현 / 실행 결과');
      cap2.id = spec.id + '-code-cap';
      const preC = h('pre', 'code-block', body);
      preC.setAttribute('role', 'region');
      preC.setAttribute('aria-labelledby', cap2.id);
      preC.setAttribute('tabindex', '0');
      h('code', '', preC, esc(spec.answerCode));
    }
    A(right, 'up', 0.22, { dur: 0.45 });
  }

  function abbr(parent, pairs, o = {}) {
    if (!pairs || !pairs.length) return null;
    const bar = h('div', 'abbr-bar' + (o.noChrome ? ' no-chrome' : ''), parent);
    bar.setAttribute('role', 'note');
    bar.setAttribute('aria-label', '영문 약자 전체 표기');
    const itemsHtml = pairs
      .map(([k, v]) => `<span class="abbr-item"><b>${esc(k)}</b>${esc(v)}</span>`)
      .join('');
    bar.innerHTML = `<span class="abbr-tag">Terms</span>${itemsHtml}`;
    return bar;
  }

  /* Before → After 2열 카드 (원리와 개선 슬라이드 공용 빌더) */
  function beforeAfter(el, A, spec) {
    const T = title(el, spec.kicker, spec.heading, { y: 52 });
    A(T.t, 'up', 0, { dur: 0.4 });
    const bh = spec.h ?? 720;
    const items = (arr) => (arr || []).join('<br><br>');

    const c1 = card(el, { x: 100, y: 215, w: 840, h: bh, pad: 30 });
    c1.innerHTML = `<span class="chip" style="background:var(--red-l);color:var(--red)">${spec.before.chip || '기존 방식의 한계 (Before)'}</span>
      <div class="h3" style="margin-top:16px">${spec.before.title}</div>
      <div class="b2" style="margin-top:14px">${items(spec.before.items)}</div>`;
    A(c1, 'up', 0.1, { dur: 0.4 });

    const pills = (spec.after.viz || [])
      .map(([label, href]) => `<a class="viz-pill" href="${href}" target="_blank" rel="noopener noreferrer">🎨 ${label} ↗</a>`)
      .join('');
    const c2 = card(el, { x: 980, y: 215, w: 840, h: bh, pad: 30 });
    c2.innerHTML = `<div class="row" style="justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap">
        <span class="chip" style="background:var(--green-l);color:var(--green-d)">${spec.after.chip || '개선 원리 (After)'}</span>
        <div class="row" style="gap:8px;flex-wrap:wrap">${pills}</div>
      </div>
      <div class="h3" style="margin-top:16px">${spec.after.title}</div>
      <div class="b2" style="margin-top:14px">${items(spec.after.items)}</div>`;
    A(c2, 'up', 0.18, { dur: 0.4 });

    if (spec.abbr) abbr(el, spec.abbr);
    return { c1, c2 };
  }

  /* 하단 다크 터미널 창 (실행 명령 + 주석) */
  function cmdWin(el, A, o) {
    const w = win(el, { x: o.x ?? 100, y: o.y ?? 665, w: o.w ?? 1720, h: o.h ?? 285, dark: true, title: o.title });
    const lines = (o.lines || []).map(([cmd, note]) =>
      `<span class="p">$</span>${esc(cmd)}${note ? `   <span class="o"># ${esc(note)}</span>` : ''}`
    ).join('\n');
    w.body.innerHTML = `<div class="term">${lines}</div>`;
    A(w.el, 'up', o.delay ?? 0.28, { dur: 0.4 });
    return w;
  }

  /* v1 vs v2 수치 비교 바 */
  function statBars(parent, rows) {
    return rows.map(([label, v1, v2]) => `<div class="stat-row">
        <span>${label}</span>
        <div class="stat-bar"><i class="v1" style="width:${v1}%"></i></div>
        <span class="stat-val" style="color:var(--red)">${v1.toFixed(1)}%</span>
      </div>
      <div class="stat-row" style="margin-top:4px">
        <span style="color:var(--fg2);font-weight:600">&nbsp;&nbsp;→ PayLaw-Guard v2</span>
        <div class="stat-bar"><i class="v2" style="width:${v2}%"></i></div>
        <span class="stat-val" style="color:var(--green-d)">${v2.toFixed(1)}%</span>
      </div>`).join('');
  }

  /* 좌: 실습 포인트·명령·링크 / 우: 인터랙티브 시각화 iframe */
  function vizLayout(el, A, spec) {
    const T = title(el, spec.kicker, spec.heading, { y: 52 });
    A(T.t, 'up', 0, { dur: 0.4 });

    const left = card(el, { x: 100, y: 215, w: 620, h: 740, pad: 24 });
    const cmds = (spec.cmds || []).map((c) => `<span class="p">$</span>${esc(c)}`).join('\n');
    left.innerHTML = `<div class="h3">실습 포인트 &amp; 링크</div>
      <div class="b2" style="margin-top:12px;font-size:25px">${(spec.bullets || []).join('<br>')}</div>
      <div class="cmd-box" style="margin-top:16px"><div class="term">${cmds}</div></div>
      <div class="row" style="margin-top:16px;gap:10px;flex-wrap:wrap">
        <a class="viz-pill" href="${spec.href}" target="_blank" rel="noopener noreferrer">🔗 시각화 새 창 열기 ↗</a>
      </div>`;
    A(left, 'up', 0.1, { dur: 0.4 });

    const right = card(el, { x: 750, y: 215, w: 1070, h: 740, pad: 14 });
    right.innerHTML = `<iframe class="viz-frame" src="${spec.href}" title="${spec.iframeTitle || '인터랙티브 시각화'}" loading="lazy"></iframe>`;
    A(right, 'up', 0.18, { dur: 0.4 });

    if (spec.abbr) abbr(el, spec.abbr);
  }

  window.UI = { place, box, text, title, card, win, chip, abbr, esc, buildLabSlide, beforeAfter, cmdWin, statBars, vizLayout };
})();
