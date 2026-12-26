(function () {
  const { beforeAfter, cmdWin, vizLayout, buildLabSlide } = UI;

  // =========================================================================
  // Ch.04 (3 Slides): Principle -> Architecture/Viz -> Hands-on Lab
  // =========================================================================
  DECK.slide({
    id: 'ch04-principle',
    part: 'p2',
    chap: 'Ch.04 Zero-Code Gateway (1/3)',
    theme: 'white',
    title: 'Zero-Code Langfuse AI Gateway (FULL 모드) 및 표준 헤더 8 KiB 가드',
    notes: '앱 코드에 import langfuse를 한 줄도 넣지 않고 OPENAI_BASE_URL과 표준 헤더만으로 중앙 관측성을 확보합니다.',
    build(el, A) {
      beforeAfter(el, A, {
        kicker: 'PART 2 · CH.04 ZERO-CODE AI GATEWAY · PRINCIPLE',
        heading: '<span class="hr">컨테이너별 SDK 강결합</span> &rarr; <span class="hl">Zero-Code AI Gateway</span>',
        h: 455,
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
            '• <b>표준 헤더 거버넌스:</b> <code>langfuse-environment</code>, <code>tags</code>, <code>metadata</code>(8 KiB), <code>session-id</code>',
          ],
        },
        abbr: [['AST', 'Abstract Syntax Tree'], ['KiB', 'Kibibyte (1,024 Bytes)']],
      });
      cmdWin(el, A, {
        y: 695, h: 230, title: 'Ch.04 실행 & AST 무임포트 검증',
        lines: [
          ['uv run python -m chapters.ch04_langfuse_gateway.gateway_client', 'Gateway FULL 호출 & trace-id 추출'],
          ['uv run pytest chapters/ch04_langfuse_gateway/test_ch04.py -v', 'SDK 미임포트 & 8 KiB 상한 검증'],
        ],
      });
    },
  });

  DECK.slide({
    id: 'ch04-arch',
    part: 'p2',
    chap: 'Ch.04 아키텍처 & 시각화 (2/3)',
    theme: 'paper',
    title: '중앙 AI Gateway 수집 구조와 8 KiB 메타데이터 가드 시각화',
    notes: '앱 컨테이너 -> AI Gateway(:8080/openai/v1) -> LLM & Langfuse 중앙 수집 구조를 확인합니다.',
    build(el, A) {
      vizLayout(el, A, {
        kicker: 'PART 2 · CH.04 ARCHITECTURE & VIZ',
        heading: '<span class="hb">Zero-Code Gateway</span> 중앙 수집 아키텍처',
        href: 'viz/ch04_langfuse_gateway.html',
        iframeTitle: 'Ch.04 Zero-Code AI Gateway 시각화',
        bullets: [
          '• <b>SDK 비침투:</b> 앱 코드 <code>import langfuse</code> 0줄 유지(AST 검증)',
          '• <b>FULL 수집 모드:</b> 프롬프트·응답·토큰·지연 중앙 자동 적재',
          '• <b>8 KiB 상한 가드:</b> 초과 메타데이터는 요청 전 <code>ValueError</code> 차단',
          '• <b>응답 헤더 추출:</b> <code>langfuse-trace-id</code>로 이후 채점 API 연계',
        ],
        cmds: [
          'uv run python -m chapters.ch04_langfuse_gateway.gateway_client',
          'uv run pytest chapters/ch04_langfuse_gateway/test_ch04.py -v',
        ],
        abbr: [['SDK', 'Software Development Kit']],
      });
    },
  });

  DECK.slide({
    id: 'ch04-lab',
    part: 'p2',
    chap: 'Ch.04 실습 (3/3)',
    theme: 'white',
    title: '실습: 표준 HTTP 헤더 주입 및 8 KiB 가드 구현',
    notes: 'A 키를 누르면 gateway_client.py 핵심 헤더 빌더 코드를 확인할 수 있습니다.',
    build(el, A) {
      buildLabSlide(el, A, {
        id: 'lab-ch04',
        kicker: 'PART 2 · CH.04 HANDS-ON LAB',
        heading: '실습: <span class="hb">Zero-Code 헤더</span> &amp; <span class="hl">8 KiB 가드</span>',
        missionTitle: 'SDK 의존성 없는 중앙 관측 클라이언트 구축',
        duration: '30분',
        steps: [
          '<code>build_gateway_headers()</code> 로 환경·태그·세션·메타데이터 표준 헤더 생성',
          'UTF-8 바이트 길이가 <code>8 * 1024</code> 초과 시 <code>ValueError</code> 를 발생시키는 가드 작성',
          '<code>test_ch04.py</code> AST 검사로 <code>import langfuse</code> 0건 검증',
        ],
        promptExamples: [
          '"gateway_client.py에서 9 KiB 메타데이터를 주입했을 때 예외가 발생하는지 확인해 줘."',
          '"test_ch04.py로 Zero-Code AST 검증과 FULL 모드 응답 헤더를 점검해 줘."',
        ],
        runCmd: 'uv run pytest chapters/ch04_langfuse_gateway/test_ch04.py -v',
        answerType: 'Tree + Code',
        answerSummary: '핵심: langfuse-metadata 크기를 전송 전에 차단해 Nginx 헤더 오버플로우 400 장애를 예방합니다.',
        tree: `chapters/ch04_langfuse_gateway/
├── README.md
├── docker-compose.app.yml
├── gateway_client.py
└── test_ch04.py`,
        codeCaption: 'gateway_client.py 8 KiB 가드',
        answerCode: `encoded = json.dumps(metadata, ensure_ascii=False, separators=(",", ":"))
byte_len = len(encoded.encode("utf-8"))
if byte_len > MAX_LANGFUSE_METADATA_BYTES:
    raise ValueError(
        f"langfuse-metadata exceeds 8 KiB limit: {byte_len} bytes"
    )
headers["langfuse-metadata"] = encoded`,
      });
    },
  });

  // =========================================================================
  // Ch.05 (3 Slides): Principle -> Architecture/Viz -> Hands-on Lab
  // =========================================================================
  DECK.slide({
    id: 'ch05-principle',
    part: 'p2',
    chap: 'Ch.05 하이브리드 Trace (1/3)',
    theme: 'paper',
    title: 'OTLP(x-langfuse-ingestion-version=4) + W3C traceparent 단일 병합',
    notes: '앱 내부 RAG/산식 Span과 중앙 AI Gateway의 LLM Generation을 W3C traceparent로 병합하고 중복 Generation 집계를 제거합니다.',
    build(el, A) {
      beforeAfter(el, A, {
        kicker: 'PART 2 · CH.05 HYBRID DISTRIBUTED TRACING · PRINCIPLE',
        heading: '<span class="hr">트레이스 파편화·이중 집계</span> &rarr; <span class="hl">W3C traceparent 단일 트리</span>',
        h: 455,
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
            '• <b>OTLP v4 표준:</b> <code>x-langfuse-ingestion-version=4</code> + <code>traceparent</code> 단일 32-hex 병합',
            '• <b>워터폴 분석기:</b> <code>waterfall_analyzer.py</code>로 RAG vs Tool vs LLM TTFT 지연 비중 시각화',
          ],
        },
        abbr: [['W3C', 'World Wide Web Consortium'], ['TTFT', 'Time To First Token']],
      });
      cmdWin(el, A, {
        y: 695, h: 230, title: 'Ch.05 하이브리드 워터폴 분석 실행',
        lines: [
          ['uv run python -m chapters.ch05_trace_hybrid.waterfall_analyzer', '단일 Trace 워터폴 콘솔 표 출력'],
          ['uv run pytest chapters/ch05_trace_hybrid/test_ch05.py -v', '단일 트리 병합 & 중복 0건 테스트'],
        ],
      });
    },
  });

  DECK.slide({
    id: 'ch05-arch',
    part: 'p2',
    chap: 'Ch.05 아키텍처 & 시각화 (2/3)',
    theme: 'white',
    title: '단일 32-hex Trace 트리 병합 및 워터폴 지연 시각화',
    notes: '동일 trace_id 아래 LangGraph Span, Tool Span, Gateway Generation이 단일 트리로 묶이는 구조를 확인합니다.',
    build(el, A) {
      vizLayout(el, A, {
        kicker: 'PART 2 · CH.05 ARCHITECTURE & VIZ',
        heading: '<span class="hb">단일 Trace 병합</span>과 워터폴 병목 분석',
        href: 'viz/ch05_trace_hybrid.html',
        iframeTitle: 'Ch.05 하이브리드 Trace 시각화',
        bullets: [
          '• <b>OTLP v4 헤더:</b> <code>x-langfuse-ingestion-version: 4</code> 필수 포함',
          '• <b>컨텍스트 전파:</b> <code>00-{32hex}-{16hex}-01</code> 헤더로 Gateway 연결',
          '• <b>중복 0건 원칙:</b> <code>langfuse.openai</code> 래퍼 이중 적용 금지',
          '• <b>병목 분해:</b> RAG 검색 vs Python 산식 vs LLM TTFT 비중 즉시 파악',
        ],
        cmds: [
          'uv run python -m chapters.ch05_trace_hybrid.waterfall_analyzer',
          'uv run pytest chapters/ch05_trace_hybrid/test_ch05.py -v',
        ],
        abbr: [['OTLP', 'OpenTelemetry Protocol']],
      });
    },
  });

  DECK.slide({
    id: 'ch05-lab',
    part: 'p2',
    chap: 'Ch.05 실습 (3/3)',
    theme: 'paper',
    title: '실습: OTLP v4 Exporter 및 W3C traceparent 전파 구현',
    notes: 'A 키를 누르면 hybrid_tracing.py 핵심 헤더·포맷터 코드를 확인할 수 있습니다.',
    build(el, A) {
      buildLabSlide(el, A, {
        id: 'lab-ch05',
        kicker: 'PART 2 · CH.05 HANDS-ON LAB',
        heading: '실습: <span class="hb">OTLP v4</span> + <span class="hl">traceparent</span> 병합',
        missionTitle: '단일 Trace 워터폴과 중복 Generation 0건 검증',
        duration: '35분',
        steps: [
          '<code>build_langfuse_otlp_headers()</code> 에 Basic Auth + <code>x-langfuse-ingestion-version=4</code> 설정',
          '<code>format_w3c_traceparent()</code> 로 현재 Span을 Gateway HTTP 요청 헤더로 전파',
          '<code>waterfall_analyzer.py</code> 로 병합 트리와 토큰 중복 0건 여부 출력',
        ],
        promptExamples: [
          '"waterfall_analyzer.py를 실행해 Graph Span과 Gateway Generation이 단일 Trace ID로 묶이는지 보여줘."',
        ],
        runCmd: 'uv run pytest chapters/ch05_trace_hybrid/test_ch05.py -v',
        answerType: 'Tree + Code',
        answerSummary: '핵심: OTLP v4 헤더와 W3C traceparent를 결합하면 비용 왜곡 없이 엔드투엔드 지연 병목을 분해할 수 있습니다.',
        tree: `chapters/ch05_trace_hybrid/
├── README.md
├── hybrid_tracing.py
├── waterfall_analyzer.py
└── test_ch05.py`,
        codeCaption: 'hybrid_tracing.py 헤더 & traceparent',
        answerCode: `def build_langfuse_otlp_headers(public_key=None, secret_key=None):
    basic = base64.b64encode(f"{pub}:{sec}".encode()).decode("ascii")
    return {
        "Authorization": f"Basic {basic}",
        "x-langfuse-ingestion-version": "4",
    }

def format_w3c_traceparent(trace_id_int: int, span_id_int: int) -> str:
    return f"00-{trace_id_int:032x}-{span_id_int:016x}-01"`,
      });
    },
  });

  // =========================================================================
  // Ch.06 (3 Slides): Principle -> Architecture/Viz -> Hands-on Lab
  // =========================================================================
  DECK.slide({
    id: 'ch06-principle',
    part: 'p2',
    chap: 'Ch.06 프롬프트 거버넌스 (1/3)',
    theme: 'white',
    title: '코드 하드코딩 재배포 vs 무배포 프롬프트 라벨 승격',
    notes: '연도별 최저임금 개정 시 애플리케이션 코드를 재배포하지 않고 Langfuse Prompt Management 라벨(staging -> production)만 전환합니다.',
    build(el, A) {
      beforeAfter(el, A, {
        kicker: 'PART 2 · CH.06 PROMPT GOVERNANCE · PRINCIPLE',
        heading: '<span class="hr">프롬프트 코드 하드코딩</span> &rarr; <span class="hl">무배포 라벨 승격</span>',
        h: 455,
        before: {
          title: '최저임금 개정 때마다 코드 수정·재배포',
          items: [
            '• <b>배포 지연:</b> 2026년 10,320원 → 2027년 10,750원 전환에 PR·빌드·재배포 필요',
            '• <b>롤백 불가:</b> 운영 오답 발생 시 Git 되돌리기 전까지 즉시 복구 수단 부재',
          ],
        },
        after: {
          title: 'Langfuse Prompt Management 라벨(staging → production)',
          viz: [['Ch.06 시각화', 'viz/ch06_prompt_governance.html']],
          items: [
            '• <b>버전 분리:</b> 코드와 법령 개정 주기를 분리해 v1/v2 버전·config 동시 관리',
            '• <b>즉시 승격·롤백:</b> <code>label="production"</code> 전환 즉시 최저임금 기준 실시간 반영',
          ],
        },
        abbr: [['PR', 'Pull Request'], ['APP_ENV', 'Application Environment']],
      });
      cmdWin(el, A, {
        y: 695, h: 230, title: 'Ch.06 시딩 & 무배포 라벨 전환 테스트',
        lines: [
          ['uv run python -m chapters.ch06_prompt_governance.prompt_loader', 'v1(2026) vs v2(2027) 승격 비교'],
          ['uv run pytest chapters/ch06_prompt_governance/test_ch06.py -v', '무배포 전환 & 최저임금 판정 검증'],
        ],
      });
    },
  });

  DECK.slide({
    id: 'ch06-arch',
    part: 'p2',
    chap: 'Ch.06 아키텍처 & 시각화 (2/3)',
    theme: 'paper',
    title: '프롬프트 버전 관리 및 라벨 승격 라이프사이클 시각화',
    notes: 'staging 검증 완료 후 production 라벨을 이동하면 컨테이너 재시작 없이 최신 정책이 적용됩니다.',
    build(el, A) {
      vizLayout(el, A, {
        kicker: 'PART 2 · CH.06 ARCHITECTURE & VIZ',
        heading: '<span class="hb">Prompt Management</span> 라벨 승격 흐름',
        href: 'viz/ch06_prompt_governance.html',
        iframeTitle: 'Ch.06 프롬프트 거버넌스 시각화',
        bullets: [
          '• <b>버전 v1 (production):</b> 2026년 최저임금 10,320원 config 연결',
          '• <b>버전 v2 (staging):</b> 2027년 최저임금 10,750원 사전 검증',
          '• <b>승격/롤백:</b> <code>promote_prompt_label()</code>로 코드 0줄 전환',
          '• <b>감사 추적:</b> 어떤 Trace가 몇 번 버전 프롬프트로 응답했는지 연결',
        ],
        cmds: [
          'uv run python -m chapters.ch06_prompt_governance.seed_prompts',
          'uv run python -m chapters.ch06_prompt_governance.prompt_loader',
        ],
        abbr: [['Config', 'Prompt Configuration Metadata']],
      });
    },
  });

  DECK.slide({
    id: 'ch06-lab',
    part: 'p2',
    chap: 'Ch.06 실습 (3/3)',
    theme: 'white',
    title: '실습: 무배포 프롬프트 라벨 승격 (2026 → 2027 최저임금 즉시 전환)',
    notes: 'A 키를 누르면 seed_prompts.py와 prompt_loader.py 모범 답안을 확인할 수 있습니다.',
    build(el, A) {
      buildLabSlide(el, A, {
        id: 'lab-ch06',
        kicker: 'PART 2 · CH.06 HANDS-ON LAB',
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
