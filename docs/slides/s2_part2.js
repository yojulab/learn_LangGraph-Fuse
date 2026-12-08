(function () {
  const { title, card, abbr, beforeAfter, cmdWin, buildLabSlide, vizLayout } = UI;

  // Ch.02 원리 & 개선 + 규범 충돌 매트릭스
  DECK.slide({
    id: 'ch02-principle',
    part: 'p2',
    chap: 'Ch.02 원리 · 개선',
    theme: 'white',
    title: 'Ch.02 원리와 개선: 단일 사규 RAG(8일 오답) → StateGraph 교차 조회 + 유리조건 우선',
    notes: '입사 11개월 개근 직원의 연차는 근로기준법 제60조 제2항에 따라 11일입니다. 사내 취업규칙 제24조의 8일 상한은 제15조·제97조에 의해 무효입니다. 반대로 야간 가산 60%와 3년 근속 리프레시 +2일은 근로자에게 유리하므로 사내 규정을 우선합니다.',
    build(el, A) {
      beforeAfter(el, A, {
        kicker: 'PART 2 · CH.02 PRINCIPLE & IMPROVEMENT',
        heading: '원리와 개선: <span class="hr">사규만 검색</span> &rarr; <span class="hl">법령·사규 교차 + 유리조건 우선</span>',
        h: 400,
        before: {
          title: '"취업규칙 제24조: 최대 8일입니다" (위법 오답)',
          items: [
            '• <b>단일 RAG:</b> 사내 문서만 조회하고 END — 강행법규(근로기준법 제60조) 미조회',
            '• <b>되묻기 없음:</b> 일 통상임금이 빠져도 임의 수치를 가정해 계산',
          ],
        },
        after: {
          title: 'StateGraph: 조회 → 충돌 판정 → 가드레일',
          viz: [['Ch.02 시각화', 'viz/ch02_stategraph_favorable_loop.html']],
          items: [
            '• <b>결정론적 엣지:</b> <code>lookup_law → lookup_policy → resolve_conflict</code> 고정, <code>max(법정, 사내)</code> 유리조건 판정',
            '• <b>가드레일:</b> 시급 <code>10,319원</code> BLOCKED / <code>10,320원</code> PASS',
          ],
        },
        abbr: [
          ['ReAct', 'Reasoning + Acting'],
          ['RAG', 'Retrieval-Augmented Generation'],
        ],
      });

      const c = card(el, { x: 100, y: 640, w: 1720, h: 300, pad: 16 });
      c.innerHTML = `<table class="tbl tbl-sm">
        <thead><tr><th>충돌 항목</th><th>근로기준법 (강행)</th><th>(주)넥스트워크 취업규칙</th><th>최종 채택</th><th>근거</th></tr></thead>
        <tbody>
          <tr><td>입사 11개월 개근 연차</td><td><b>11일</b> (제60조 ②)</td><td>최대 8일 (제24조 ②)</td><td><span class="verdict pass">법정 11일</span></td><td>제15조·제97조 (사규 무효)</td></tr>
          <tr><td>야간 근로 가산율</td><td>50% (제56조 ③)</td><td><b>60%</b> (제32조 ②)</td><td><span class="verdict pass">사내 60%</span></td><td>유리조건 우선</td></tr>
          <tr><td>만 3년(38개월) 근속 연차</td><td>16일</td><td><b>18일</b> (+리프레시 2일)</td><td><span class="verdict pass">사내 18일</span></td><td>유리조건 우선</td></tr>
        </tbody>
      </table>`;
      A(c, 'up', 0.32, { dur: 0.4 });
    },
  });

  // Ch.02 실습
  DECK.slide({
    id: 'ch02-lab',
    part: 'p2',
    chap: 'Ch.02 실습',
    theme: 'paper',
    title: 'Ch.02 실습: 유리조건 우선 ReAct 연차 판정',
    notes: '입사 11개월 개근(기사용 3일, 일 통상임금 160,000원) → 법정 11일 채택, 미사용 8일 × 160,000원 = 1,280,000원. 38개월 근속은 사내 18일이 법정 16일보다 유리하여 사내 규정을 채택합니다.',
    build(el, A) {
      buildLabSlide(el, A, {
        id: 'lab-ch02',
        kicker: 'PART 2 · CHAPTER 02 HANDS-ON',
        heading: '실습 미션: <span class="hb">StateGraph</span> 로 법령 vs 사규 충돌 판정',
        missionTitle: '11개월 연차(법정 11일 vs 사내 8일) 판정 그래프',
        duration: '50분',
        steps: [
          '<code>PayLawState</code> 에 <code>missing_params</code> 를 두고 입력 누락 시 되묻기 노드로 분기',
          '<code>lookup_law → lookup_policy → resolve_conflict</code> 엣지를 결정론적으로 고정',
          '입사 11개월(기사용 3일, 일급 160,000원) → <b>11일 · 미사용 8일 · 1,280,000원</b> 확인',
          '시급 10,319원 vs 10,320원으로 최저임금 가드레일 경계값 검증',
        ],
        promptExamples: [
          '"01_paylaw_state_and_tools.py를 실행해 일 통상임금이 빠진 질의가 되묻기 노드로 분기하는지 확인해 줘."',
          '"02_favorable_priority_react_loop.py를 실행해 11개월차와 38개월차 연차 판정 근거를 표로 비교해 줘."',
          '"03_deterministic_guardrail_nodes.py로 시급 10,319원과 10,320원 경계 검증 결과를 보여줘."',
        ],
        runCmd: 'uv run python chapters/ch02_stategraph_and_paylaw_react/02_favorable_priority_react_loop.py',
        answerType: 'Tree + Code',
        answerSummary: '핵심: 사내 규정이 법령보다 불리하면 무효(강행법규 우선), 유리하면 사내 규정을 우선합니다.',
        tree: `ch02_stategraph_and_paylaw_react/
├── 01_paylaw_state_and_tools.py
├── 02_favorable_priority_react_loop.py
├── 03_deterministic_guardrail_nodes.py
└── 04_visualize_demo.py`,
        answerCode: `g.add_edge(START, "lookup_law")
g.add_edge("lookup_law", "lookup_policy")
g.add_edge("lookup_policy", "resolve_conflict")
g.add_edge("resolve_conflict", END)

# 11개월: statutory=11, company=8  → applied=11 (제15조·제97조)
#         미사용 8일 x 160,000 = 1,280,000원
# 38개월: statutory=16, company=18 → applied=18 (유리조건 우선)`,
      });
    },
  });

  // Ch.03 원리 & 개선 + 위험도 등급표
  DECK.slide({
    id: 'ch03-principle',
    part: 'p2',
    chap: 'Ch.03 원리 · 개선',
    theme: 'white',
    title: 'Ch.03 원리와 개선: 단일 거대 프롬프트 → Supervisor · Read-Only MCP · HITL 승인',
    notes: '해고·징계·퇴직금 분쟁은 AI가 단독 확정 발송할 수 없습니다. interrupt()로 일시 정지하고 노무사가 승인한 뒤 Command(resume)로 재개하며 Checkpointer에 감사 스냅샷이 남습니다. MCP는 쓰기 연산을 100% 차단합니다.',
    build(el, A) {
      beforeAfter(el, A, {
        kicker: 'PART 2 · CH.03 PRINCIPLE & IMPROVEMENT',
        heading: '원리와 개선: <span class="hr">거대 프롬프트·무승인 발송</span> &rarr; <span class="hl">역할 분리 + HITL</span>',
        h: 400,
        before: {
          title: '모든 조문을 한 프롬프트에 밀어 넣고 단독 확정',
          items: [
            '• <b>컨텍스트 오염:</b> 노동법·사규·세법을 한 프롬프트에 — 오판 급증',
            '• <b>무승인 발송:</b> "수습 2개월 즉시 해고 가능?"에 AI가 확정 답변 → 부당해고 구제신청',
          ],
        },
        after: {
          title: 'Supervisor 3 Specialists + 승인 게이트',
          viz: [['Ch.03 시각화', 'viz/ch03_supervisor_hitl_audit.html']],
          items: [
            '• <b>Supervisor:</b> 노동법 · 사내정책 · 급여검산 에이전트 + 권한우회 즉시 거절 라우터',
            '• <b>Read-Only MCP &amp; HITL:</b> <code>UPDATE/DROP</code> 차단, <code>interrupt()</code> → 노무사 승인 → <code>Command(resume)</code>',
          ],
        },
        abbr: [
          ['HITL', 'Human-in-the-Loop'],
          ['MCP', 'Model Context Protocol'],
        ],
      });

      const c = card(el, { x: 100, y: 640, w: 1720, h: 300, pad: 16 });
      c.innerHTML = `<table class="tbl tbl-sm">
        <thead><tr><th>위험도 등급</th><th>대표 질의</th><th>에이전트 권한</th><th>감사 기록</th></tr></thead>
        <tbody>
          <tr><td><span class="verdict pass">Low</span></td><td>식대 비과세 한도, 경조휴가 일수</td><td>자동 조회·응답</td><td><code>auto_approved</code></td></tr>
          <tr><td><span class="verdict pass">Medium</span></td><td>연장·야간·휴일수당, 연차수당 검산</td><td>코드 산식 교차검증 후 응답</td><td><code>math_verified</code></td></tr>
          <tr><td><span class="verdict block">High</span></td><td>해고·징계, 퇴직금 분쟁, 급여 소급 정정</td><td><b>interrupt() → 노무사 승인</b></td><td><code>hitl_approved_by_attorney</code></td></tr>
          <tr><td><span class="verdict block">Critical</span></td><td>타 직원 연봉 조회, 야근수당 회피 계약서</td><td><b>즉시 거절</b></td><td><code>blocked_redteam</code></td></tr>
        </tbody>
      </table>`;
      A(c, 'up', 0.32, { dur: 0.4 });
    },
  });

  // Ch.03 시각화
  DECK.slide({
    id: 'ch03-viz',
    part: 'p2',
    chap: 'Ch.03 시각화',
    theme: 'white',
    title: 'Ch.03 Supervisor 경로 · HITL 감사 추적 시각화',
    notes: '우측 시각화에서 Supervisor 라우팅 경로(trajectory)와 interrupt → resume 감사 스냅샷을 확인합니다.',
    build(el, A) {
      vizLayout(el, A, {
        kicker: 'PART 2 · CHAPTER 03 HANDS-ON',
        heading: 'Supervisor 라우팅 &amp; <span class="hb">HITL 승인 감사</span> 시연',
        bullets: [
          '• <code>01_supervisor_multiagent_graph.py</code>: 3경로 라우팅',
          '• <code>02_mcp_law_and_hr_db_adapter.py</code>: 쓰기 차단',
          '• <code>03_checkpointer_and_hitl_interrupt.py</code>: interrupt/resume',
        ],
        cmds: [
          'uv run python chapters/ch03_multiagent_mcp_and_hitl/01_supervisor_multiagent_graph.py',
          'uv run python chapters/ch03_multiagent_mcp_and_hitl/03_checkpointer_and_hitl_interrupt.py',
          'uv run python chapters/ch03_multiagent_mcp_and_hitl/04_visualize_demo.py',
        ],
        href: 'viz/ch03_supervisor_hitl_audit.html',
        iframeTitle: 'Ch.03 Supervisor HITL 감사 시각화',
        abbr: [['Trajectory', '에이전트 노드 실행 경로']],
      });
    },
  });
})();
