(function () {
  const { beforeAfter, cmdWin, buildLabSlide } = UI;

  // Ch.04 Zero-Code AI Gateway
  DECK.slide({
    id: 'ch04-principle',
    part: 'p2',
    chap: 'Ch.04 Zero-Code Gateway',
    theme: 'white',
    title: 'Ch.04 Zero-Code Langfuse AI Gateway (FULL 모드) 및 표준 헤더 8 KiB 가드',
    notes: '앱 코드에 import langfuse를 한 줄도 넣지 않고 OPENAI_BASE_URL과 표준 헤더만으로 중앙 관측성을 확보합니다.',
    build(el, A) {
      beforeAfter(el, A, {
        kicker: 'PART 2 · CH.04 ZERO-CODE AI GATEWAY',
        heading: 'Ch.04: <span class="hr">컨테이너별 SDK 강결합</span> &rarr; <span class="hl">Zero-Code AI Gateway</span>',
        h: 440,
        before: {
          title: '모든 마이크로서비스에 관측 SDK 직접 침투',
          items: [
            '• <b>배포 결합도 폭발:</b> SDK 메이저 업그레이드마다 전사 에이전트 컨테이너 재빌드 필요',
            '• <b>헤더 오버플로우:</b> 비대해진 메타데이터 헤더로 Nginx 400 Bad Request 장애 유발',
          ],
        },
        after: {
          title: 'base_url + 표준 헤더(<= 8 KiB) + FULL 모드',
          viz: [['Ch.04 시각화', 'viz/ch04_langfuse_gateway.html']],
          items: [
            '• <b>Zero-Code 연동:</b> <code>import langfuse</code> 0줄, <code>openai.OpenAI(base_url=..., default_headers=...)</code>',
            '• <b>표준 헤더 거버넌스:</b> <code>langfuse-environment</code>, <code>langfuse-tags</code>, <code>langfuse-metadata</code>(8 KiB 검증), <code>langfuse-session-id</code>',
          ],
        },
        abbr: [['AST', 'Abstract Syntax Tree'], ['KiB', 'Kibibyte (1,024 Bytes)']],
      });
      cmdWin(el, A, {
        y: 680, h: 245, title: 'Ch.04 실행 & AST 무임포트 검증',
        lines: [
          ['uv run python -m chapters.ch04_langfuse_gateway.gateway_client', 'Gateway FULL 호출 & trace-id 추출'],
          ['uv run pytest chapters/ch04_langfuse_gateway/test_ch04.py -v', 'SDK 미임포트 & 8 KiB 상한 검증'],
        ],
      });
    },
  });

  // Ch.05 OTLP v4 + W3C traceparent
  DECK.slide({
    id: 'ch05-principle',
    part: 'p2',
    chap: 'Ch.05 하이브리드 Trace',
    theme: 'paper',
    title: 'Ch.05 OTLP(x-langfuse-ingestion-version=4) + W3C traceparent 단일 병합',
    notes: '앱 내부 RAG/산식 Span과 중앙 AI Gateway의 LLM Generation을 W3C traceparent로 병합하고 중복 Generation 집계를 제거합니다.',
    build(el, A) {
      beforeAfter(el, A, {
        kicker: 'PART 2 · CH.05 HYBRID DISTRIBUTED TRACING',
        heading: 'Ch.05: <span class="hr">트레이스 파편화·이중 집계</span> &rarr; <span class="hl">W3C traceparent 단일 트리</span>',
        h: 440,
        before: {
          title: 'Gateway 로그와 앱 내부 도구 Span이 분리됨',
          items: [
            '• <b>블랙박스 내부 지연:</b> 6초 지연 중 RAG가 느린지 LLM TTFT가 느린지 식별 불가',
            '• <b>중복 비용 집계:</b> 앱에 <code>langfuse.openai</code>까지 켜면 동일 호출 토큰이 2배로 왜곡',
          ],
        },
        after: {
          title: '[Trace] → [Graph Span] → [Tool] + [Gateway Gen]',
          viz: [['Ch.05 시각화', 'viz/ch05_trace_hybrid.html']],
          items: [
            '• <b>OTLP v4 표준:</b> <code>x-langfuse-ingestion-version=4</code> 헤더 + <code>traceparent</code> 전파로 단일 32-hex ID 병합',
            '• <b>워터폴 분석기:</b> <code>waterfall_analyzer.py</code>로 RAG vs Tool vs LLM TTFT 지연 비중 콘솔 시각화',
          ],
        },
        abbr: [['W3C', 'World Wide Web Consortium'], ['TTFT', 'Time To First Token']],
      });
      cmdWin(el, A, {
        y: 680, h: 245, title: 'Ch.05 하이브리드 워터폴 분석 실행',
        lines: [
          ['uv run python -m chapters.ch05_trace_hybrid.waterfall_analyzer', '단일 Trace 워터폴 콘솔 표 출력'],
          ['uv run pytest chapters/ch05_trace_hybrid/test_ch05.py -v', '단일 트리 병합 & 중복 0건 테스트'],
        ],
      });
    },
  });

  // Ch.06 Prompt Governance
  DECK.slide({
    id: 'ch06-lab',
    part: 'p2',
    chap: 'Ch.06 프롬프트 거버넌스',
    theme: 'white',
    title: 'Ch.06 실습: 무배포 프롬프트 라벨 승격 (2026 → 2027 최저임금 즉시 전환)',
    notes: 'A 키를 누르면 seed_prompts.py와 prompt_loader.py 모범 답안을 확인할 수 있습니다.',
    build(el, A) {
      buildLabSlide(el, A, {
        id: 'lab-ch06',
        kicker: 'PART 2 · CHAPTER 06 HANDS-ON',
        heading: '실습: <span class="hb">Prompt Management</span> 무배포 라벨 승격',
        missionTitle: '코드 0줄 수정으로 2027 최저임금 고시 반영하기',
        duration: '30분',
        steps: [
          '<code>seed_prompts.py</code> 로 v1(2026년 10,320원 · <code>production</code>)과 v2(2027년 10,750원 · <code>staging</code>) 등록',
          '월급 2,200,000원 질의 시 <code>production</code>(적법) vs <code>staging</code>(46,750원 미달) 비교',
          '<code>promote_prompt_label(version=2, label="production")</code> 승격 후 코드 재배포 없이 즉시 전환 확인',
        ],
        promptExamples: [
          '"prompt_loader.py를 실행해 v2 라벨 승격 전후 월급 220만 원의 최저임금 판정 변화를 표로 보여줘."',
        ],
        runCmd: 'uv run python -m chapters.ch06_prompt_governance.prompt_loader',
        answerType: 'Tree + Code',
        answerSummary: '핵심: langfuse.get_prompt("paylaw-system", label=APP_ENV)로 코드와 법령 개정 주기를 분리합니다.',
        tree: `chapters/ch06_prompt_governance/
├── README.md
├── seed_prompts.py
├── prompt_loader.py
└── test_ch06.py`,
        codeCaption: 'prompt_loader.py 런타임 라벨 조회',
        answerCode: `governed = client.get_prompt(
    "paylaw-system",
    label=os.getenv("APP_ENV", "production"),
)
year = int(governed.config["effective_year"])
mw = check_minimum_wage(monthly_salary, weekly_hours=40.0, year=year)`,
      });
    },
  });
})();
