(function () {
  const { title, card, abbr, beforeAfter, buildLabSlide, vizLayout } = UI;

  // Ch.04 원리 & 개선 + 표준 헤더표
  DECK.slide({
    id: 'ch04-principle',
    part: 'p3',
    chap: 'Ch.04 원리 · 개선',
    theme: 'white',
    title: 'Ch.04 원리와 개선: SDK 재배포·PII 평문 적재 → AI Gateway Zero-Code(FULL) + 수집 전 마스킹',
    notes: '컨테이너마다 SDK를 심고 재배포하는 대신 OPENAI_BASE_URL만 게이트웨이로 바꾸면 코드 0줄로 수집됩니다. 단 입출력 검증이 필요하므로 USAGE가 아닌 FULL 모드를 쓰고, 주민번호·계좌·연봉은 게이트웨이 진입 전에 마스킹합니다. langfuse-metadata 헤더는 4 KiB 이하로 유지합니다.',
    build(el, A) {
      beforeAfter(el, A, {
        kicker: 'PART 3 · CH.04 PRINCIPLE & IMPROVEMENT',
        heading: '원리와 개선: <span class="hr">SDK 재배포·평문 로그</span> &rarr; <span class="hl">Gateway Zero-Code + 마스킹</span>',
        h: 400,
        before: {
          title: '부서마다 SDK 설치 · 주민번호가 관측 DB에 평문 적재',
          items: [
            '• <b>재배포 지옥:</b> 흩어진 LLM 컨테이너마다 추적 SDK를 심고 다시 배포',
            '• <b>개인정보 사고:</b> 상담 로그의 주민번호·계좌·연봉이 ClickHouse에 그대로 저장',
          ],
        },
        after: {
          title: 'OPENAI_BASE_URL 전환 + 표준 헤더 + 마스킹 필터',
          viz: [['Ch.04 시각화', 'viz/ch04_gateway_pii_governance.html']],
          items: [
            '• <b>코드 0줄:</b> <code>x-langfuse-gateway-mode: FULL</code> 로 마스킹된 입출력까지 수집',
            '• <b>PII 0건:</b> 주민번호·계좌·전화·연봉이 전송 전 <code>[RRN_MASKED]</code> 등으로 치환',
          ],
        },
        abbr: [
          ['PII', 'Personally Identifiable Information'],
          ['SDK', 'Software Development Kit'],
          ['KiB', 'Kibibyte (1,024 bytes)'],
        ],
      });

      const c = card(el, { x: 100, y: 640, w: 1720, h: 300, pad: 16 });
      c.innerHTML = `<table class="tbl tbl-sm">
        <thead><tr><th>헤더 / 설정 키</th><th>권장 값</th><th>실무 역할 및 검증 포인트</th></tr></thead>
        <tbody>
          <tr><td><code>x-langfuse-gateway-mode</code></td><td><b>FULL</b></td><td><code>USAGE</code>는 토큰 수만 기록 → 7~8장 입출력 검증을 위해 FULL 필수</td></tr>
          <tr><td><code>x-langfuse-ingestion-version</code></td><td><b>4</b></td><td>Observations-first 스키마 활성화</td></tr>
          <tr><td><code>langfuse-environment</code></td><td>production / staging / <b>eval</b></td><td>10장 CI 회귀(eval)와 실 직원 트래픽 격리</td></tr>
          <tr><td><code>langfuse-metadata</code></td><td>경량 식별자만 (&le; 4 KiB)</td><td>취업규칙 원문을 넣으면 프록시 8 KiB 한도로 <code>431</code> 장애</td></tr>
        </tbody>
      </table>`;
      A(c, 'up', 0.32, { dur: 0.4 });
    },
  });

  // Ch.04 실습
  DECK.slide({
    id: 'ch04-lab',
    part: 'p3',
    chap: 'Ch.04 실습',
    theme: 'paper',
    title: 'Ch.04 실습: Gateway 표준 헤더 + PII 마스킹',
    notes: '오프라인이어도 헤더 크기(8 KiB 미만)와 FULL 모드, 마스킹 후 평문 유출 0건을 코드로 검증합니다.',
    build(el, A) {
      buildLabSlide(el, A, {
        id: 'lab-ch04',
        kicker: 'PART 3 · CHAPTER 04 HANDS-ON',
        heading: '실습 미션: <span class="hb">Gateway 헤더</span> 와 <span class="hr">PII 평문 0건</span> 검증',
        missionTitle: 'Zero-Code 게이트웨이 호출 + 마스킹 검증',
        duration: '45분',
        steps: [
          '<code>build_langfuse_v4_headers()</code> 로 환경·태그·세션·경량 메타데이터 헤더 생성',
          '헤더 직렬화 크기가 <b>8 KiB 미만</b> 이고 <code>FULL</code> 모드인지 확인',
          '주민번호·계좌·전화·연봉 질의가 <code>mask_pii()</code> 후 평문 0건인지 확인',
          '컨테이너 안에서 <code>01_langfuse_v4_stack_healthcheck.py</code> 로 서비스명 연결 진단',
        ],
        promptExamples: [
          '"01_langfuse_v4_stack_healthcheck.py를 실행해 Langfuse 구성 컨테이너의 포트 상태와 역할을 요약해 줘."',
          '"02_ai_gateway_zerocode_headers.py로 표준 HTTP 헤더 크기와 langfuse-trace-id 반환 여부를 확인해 줘."',
          '"03_pii_masking_before_ingestion.py로 주민번호·계좌번호·연봉 평문이 0건인지 검증해 줘."',
        ],
        runCmd: 'uv run python chapters/ch04_langfuse_v4_gateway_and_pii/03_pii_masking_before_ingestion.py',
        answerType: 'Tree + Code',
        answerSummary: '핵심: 마스킹은 게이트웨이 진입 전에 수행하고, 메타데이터 헤더에는 경량 식별자만 담습니다.',
        tree: `ch04_langfuse_v4_gateway_and_pii/
├── 01_langfuse_v4_stack_healthcheck.py
├── 02_ai_gateway_zerocode_headers.py
├── 03_pii_masking_before_ingestion.py
└── 04_visualize_demo.py`,
        answerCode: `raw    = "주민번호 901122-1357911 ... 계좌 110-482-993812 변경 문의"
masked, stats = paylaw_core.mask_pii(raw)
# → "주민번호 [RRN_MASKED] ... 계좌 [ACCOUNT_MASKED] 변경 문의"
# stats = {rrn: 1, phone: 0, account: 1, salary: 0}  → 평문 유출 0건`,
      });
    },
  });

  // Ch.05 원리 & 개선 + 비교표
  DECK.slide({
    id: 'ch05-principle',
    part: 'p3',
    chap: 'Ch.05 원리 · 개선',
    theme: 'white',
    title: 'Ch.05 원리와 개선: Gateway 단독(블랙박스) → W3C traceparent 하이브리드 단일 Trace',
    notes: '게이트웨이만으로는 LLM 입출력만 보입니다. 에이전트가 만든 W3C traceparent를 게이트웨이 요청 헤더로 전파하면 도구·RAG 스팬과 LLM Generation이 하나의 Trace로 병합됩니다. 하이브리드에서는 SDK 쪽 GENERATION 스팬을 끄지 않으면 비용이 2배로 집계됩니다.',
    build(el, A) {
      beforeAfter(el, A, {
        kicker: 'PART 3 · CH.05 PRINCIPLE & IMPROVEMENT',
        heading: '원리와 개선: <span class="hr">내부가 블랙박스</span> &rarr; <span class="hl">traceparent 단일 Trace</span>',
        h: 400,
        before: {
          title: '"왜 15.8초나 걸렸지?" 알 수 없다',
          items: [
            '• <b>Gateway 단독:</b> LLM 입출력만 보이고 도구·리트리버·루프는 안 보임',
            '• <b>이중 집계 함정:</b> SDK와 Gateway가 같은 LLM 호출을 각각 기록하면 토큰 비용 2배',
          ],
        },
        after: {
          title: '게이트웨이 거버넌스 + 내부 스팬 현미경',
          viz: [['Ch.05 시각화', 'viz/ch05_traceparent_waterfall.html']],
          items: [
            '• <b>traceparent:</b> <code>00-&lt;trace_id&gt;-&lt;span_id&gt;-01</code> 을 헤더로 전파 → 고유 Trace ID 1개',
            '• <b>병목 해부:</b> 15,812ms → <code>2,100ms</code> (-86.7%), 입력 토큰 16,420 → 1,030 (-93.7%)',
          ],
        },
        abbr: [
          ['W3C', 'World Wide Web Consortium'],
          ['OTLP', 'OpenTelemetry Protocol'],
          ['TTFT', 'Time To First Token'],
        ],
      });

      const c = card(el, { x: 100, y: 640, w: 1720, h: 300, pad: 16 });
      c.innerHTML = `<table class="tbl tbl-sm">
        <thead><tr><th>평가 항목</th><th>AI Gateway 단독</th><th>OTLP / SDK 단독</th><th>하이브리드 (Gateway + traceparent)</th></tr></thead>
        <tbody>
          <tr><td>내부 도구·RAG 스팬</td><td><span class="verdict block">관측 불가</span></td><td><span class="verdict pass">완전</span></td><td><span class="verdict pass">완전</span></td></tr>
          <tr><td>예산 Cap · 모델 화이트리스트</td><td><span class="verdict pass">중앙 강제</span></td><td><span class="verdict block">앱별 구현</span></td><td><span class="verdict pass">중앙 강제</span></td></tr>
          <tr><td>주의사항</td><td><code>FULL</code> 모드 필수</td><td>서비스별 키 배포</td><td><b>SDK의 GENERATION 스팬 OFF</b> (중복 방지)</td></tr>
        </tbody>
      </table>`;
      A(c, 'up', 0.32, { dur: 0.4 });
    },
  });

  // Ch.05 시각화
  DECK.slide({
    id: 'ch05-viz',
    part: 'p3',
    chap: 'Ch.05 시각화',
    theme: 'white',
    title: 'Ch.05 traceparent 병합 · 15.8초 병목 워터폴',
    notes: '우측 워터폴에서 top_k=20 과다 청크, 법령 중복 호출, 누적 컨텍스트 폭증이 병목이고 산식 도구는 12ms로 병목이 아님을 확인합니다.',
    build(el, A) {
      vizLayout(el, A, {
        kicker: 'PART 3 · CHAPTER 05 HANDS-ON',
        heading: '15.8초 병목 <span class="hb">워터폴 해부</span> 시연',
        bullets: [
          '• <code>02_hybrid_traceparent_propagation.py</code>: 단일 Trace 병합',
          '• <code>03_bottleneck_and_cost_profiler.py</code>: 병목 스팬 특정',
          '• 최적화: top_k 20→2 · 병렬 조회 · 결정론 엣지',
        ],
        cmds: [
          'uv run python chapters/ch05_otlp_callbacks_and_traceparent/02_hybrid_traceparent_propagation.py',
          'uv run python chapters/ch05_otlp_callbacks_and_traceparent/03_bottleneck_and_cost_profiler.py',
          'uv run python chapters/ch05_otlp_callbacks_and_traceparent/04_visualize_demo.py',
        ],
        href: 'viz/ch05_traceparent_waterfall.html',
        iframeTitle: 'Ch.05 traceparent 병목 워터폴',
        abbr: [['p95', '95th percentile latency']],
      });
    },
  });

  // Ch.06 원리 & 개선 + 라벨 정책표
  DECK.slide({
    id: 'ch06-principle',
    part: 'p3',
    chap: 'Ch.06 원리 · 개선',
    theme: 'white',
    title: 'Ch.06 원리와 개선: 코드 하드코딩·재배포 → 무배포 프롬프트 승격 · 예산 Cap · 급여일 Pulse',
    notes: '매년 1월 1일 최저임금과 비과세 한도가 바뀝니다. 파이썬 코드를 고쳐 재배포하는 대신 프롬프트 라벨(staging → production) 승격만으로 반영합니다. 원격 조회는 TTL 캐시와 로컬 폴백을 함께 둡니다. 매월 25일 급여일의 트래픽 스파이크는 Pulse 임계치로 탐지합니다.',
    build(el, A) {
      beforeAfter(el, A, {
        kicker: 'PART 3 · CH.06 PRINCIPLE & IMPROVEMENT',
        heading: '원리와 개선: <span class="hr">하드코딩·재배포</span> &rarr; <span class="hl">라벨 승격 + 중앙 거버넌스</span>',
        h: 400,
        before: {
          title: '최저임금 개정 = 코드 수정 + 컨테이너 재배포',
          items: [
            '• <b>자정 공백:</b> 1월 1일 전환 시점에 구법령(10,320원)으로 잘못된 안내',
            '• <b>무방비 25일:</b> 급여일 질의 폭주로 지연·에러·비용이 동시에 치솟아도 인지 불가',
          ],
        },
        after: {
          title: 'staging → production 무배포 승격',
          viz: [['Ch.06 시각화', 'viz/ch06_prompt_promotion_and_pulse.html']],
          items: [
            '• <b>정책 v1 → v2:</b> 2027 최저시급 <code>10,680원</code> · 식대 비과세 <code>30만원</code> 라벨만 승격, 프롬프트 토큰 -50%',
            '• <b>게이트웨이 통제:</b> 급여 기밀 태그는 사내 vLLM 강제, 월 예산 Cap 초과 시 로컬 모델 강등',
          ],
        },
        abbr: [
          ['TTL', 'Time To Live'],
          ['Pulse', 'Langfuse 이상치 모니터링'],
          ['Cap', '월 예산 한도'],
        ],
      });

      const c = card(el, { x: 100, y: 640, w: 1720, h: 300, pad: 16 });
      c.innerHTML = `<table class="tbl tbl-sm">
        <thead><tr><th>라벨 / 환경</th><th>대상 트래픽</th><th>허용 모델</th><th>월 예산 / 조치</th></tr></thead>
        <tbody>
          <tr><td><code>production</code></td><td>전 임직원 실시간 상담</td><td>급여 원장=<b>vLLM 강제</b> / 일반 법령=승인 상용</td><td>월 $300 — 100% 도달 시 로컬 vLLM 강등</td></tr>
          <tr><td><code>staging</code></td><td>인사팀·노무사 사전 검수</td><td>모든 후보 모델</td><td>월 $50</td></tr>
          <tr><td><code>eval</code></td><td>10장 CI 회귀 게이트</td><td>실험 대상 A/B 모델</td><td>PR당 $5 하드 캡</td></tr>
        </tbody>
      </table>`;
      A(c, 'up', 0.32, { dur: 0.4 });
    },
  });

  // Ch.06 시각화
  DECK.slide({
    id: 'ch06-viz',
    part: 'p3',
    chap: 'Ch.06 시각화',
    theme: 'white',
    title: 'Ch.06 프롬프트 승격 · 급여일(25일) Pulse 알람',
    notes: '25일 급여일에 3,840건·p95 6,420ms·에러율 4.7%·일 비용 $41.8로 세 임계치(p95 3,500ms, 에러 2%, 일 $25)가 동시에 경보됩니다.',
    build(el, A) {
      vizLayout(el, A, {
        kicker: 'PART 3 · CHAPTER 06 HANDS-ON',
        heading: '무배포 승격 &amp; <span class="hb">급여일 Pulse</span> 알람 시연',
        bullets: [
          '• <code>01_externalized_policy_prompts.py</code>: v1 → v2 승격',
          '• <code>02_gateway_budget_and_guardrails.py</code>: vLLM 강제',
          '• <code>03_payday_pulse_anomaly_detector.py</code>: 25일 스파이크',
        ],
        cmds: [
          'uv run python chapters/ch06_prompt_governance_and_pulse/01_externalized_policy_prompts.py',
          'uv run python chapters/ch06_prompt_governance_and_pulse/03_payday_pulse_anomaly_detector.py',
          'uv run python chapters/ch06_prompt_governance_and_pulse/04_visualize_demo.py',
        ],
        href: 'viz/ch06_prompt_promotion_and_pulse.html',
        iframeTitle: 'Ch.06 프롬프트 승격과 Pulse',
        abbr: [['vLLM', 'Virtual Large Language Model']],
      });
    },
  });
})();
