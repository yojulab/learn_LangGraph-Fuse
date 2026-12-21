(function () {
  const { beforeAfter, cmdWin } = UI;

  // Ch.07 결정론적 1원 검산
  DECK.slide({
    id: 'ch07-principle',
    part: 'p3',
    chap: 'Ch.07 1원 단위 결정론적 검산',
    theme: 'white',
    title: 'Ch.07 < 1ms 결정론적 산식 1원 검산 + Gateway 응답 헤더 Score API',
    notes: 'LLM Judge를 부르기 전에 1ms 미만의 코드 검증기로 금액 1원 오차·조문 정규식·면책 문구를 즉시 검산합니다.',
    build(el, A) {
      beforeAfter(el, A, {
        kicker: 'PART 3 · CH.07 DETERMINISTIC VERIFICATION',
        heading: '<span class="hr">느리고 비싼 LLM 숫자 채점</span> &rarr; <span class="hl">&lt; 1ms 1원 검산 + Score 역전송</span>',
        h: 440,
        before: {
          title: '모든 숫자·형식 검증까지 LLM Judge에 의존',
          items: [
            '• <b>산술 불신:</b> LLM Judge 자체가 299,999원과 300,000원의 1원 차이를 놓침',
            '• <b>비용·지연 낭비:</b> 건당 2초씩 추가 지연 및 평가 API 비용 발생',
          ],
        },
        after: {
          title: 'math_verifier.py + gateway_score_reporter.py',
          viz: [['Ch.07 시각화', 'viz/ch07_deterministic_eval.html']],
          items: [
            '• <b>&lt; 1ms 전수 검산:</b> <code>calculated_amount</code> 1원 대조 + <code>제\\d+조</code> 정규식 + 면책 문구 검증',
            '• <b>응답 헤더 매핑:</b> <code>langfuse-trace-id</code> 추출 후 <code>math_accuracy=0/1</code> &amp; 사유 즉시 기록',
          ],
        },
        abbr: [['API', 'Application Programming Interface']],
      });
      cmdWin(el, A, {
        y: 680, h: 245, title: 'Ch.07 실행 & 오계산 주입 테스트',
        lines: [
          ['uv run python -m chapters.ch07_deterministic_eval.gateway_score_reporter', '정상 vs 오계산 Score 리포트'],
          ['uv run pytest chapters/ch07_deterministic_eval/test_ch07.py -v', '1원 오차 score=0 매핑 검증'],
        ],
      });
    },
  });

  // Ch.08 RAGAS RAG Triad
  DECK.slide({
    id: 'ch08-principle',
    part: 'p3',
    chap: 'Ch.08 RAGAS RAG Triad',
    theme: 'paper',
    title: 'Ch.08 RAG Triad 비동기(ascore) 평가 및 chunk_size=300 vs 800 실험',
    notes: '검색기(ContextPrecision/Recall)와 생성기(Faithfulness/AnswerRelevance)를 분리 측정해 청크 크기를 데이터로 결정합니다.',
    build(el, A) {
      beforeAfter(el, A, {
        kicker: 'PART 3 · CH.08 RAGAS ASYNC EVALUATION',
        heading: '<span class="hr">감에 의존한 청킹</span> &rarr; <span class="hl">RAG Triad 정량 실험 (300 vs 800)</span>',
        h: 440,
        before: {
          title: '검색 실패와 생성 환각을 구분하지 못함',
          items: [
            '• <b>단서 절단:</b> <code>chunk_size=300</code>에서 조문 본문과 단서 조항이 잘려 나가 오답 발생',
            '• <b>원인 오진:</b> 검색 누락(Recall 저하)인데 시스템 프롬프트만 반복 수정',
          ],
        },
        after: {
          title: '비동기 ascore() 4대 지표 + evaluate_and_log()',
          viz: [['Ch.08 시각화', 'viz/ch08_ragas_eval.html']],
          items: [
            '• <b>RAG Triad 분리:</b> <code>ContextPrecision</code> · <code>ContextRecall</code> · <code>Faithfulness</code> · <code>AnswerRelevance</code>',
            '• <b>데이터 기반 최적값:</b> <code>chunk_size=800</code>에서 Recall·Faithfulness ≥ 95% 달성 및 Langfuse 자동 적재',
          ],
        },
        abbr: [['RAGAS', 'RAG Assessment Suite']],
      });
      cmdWin(el, A, {
        y: 680, h: 245, title: 'Ch.08 비동기 RAGAS 청크 실험 실행',
        lines: [
          ['uv run python -m chapters.ch08_ragas_eval.run_ragas_eval', 'chunk_size=300 vs 800 비교표 출력'],
          ['uv run pytest chapters/ch08_ragas_eval/test_ch08.py -v', '4대 지표 Langfuse Score 적재 검증'],
        ],
      });
    },
  });

  // Ch.09 Judge Calibration & Reasoning Debugger
  DECK.slide({
    id: 'ch09-principle',
    part: 'p3',
    chap: 'Ch.09 Judge 보정 & 추론 디버깅',
    theme: 'white',
    title: "Ch.09 노무사 기준 Judge 보정(Cohen's κ) & 7단계 Reasoning 디버거",
    notes: '심판관 LLM을 전문가 20건으로 캘리브레이션(일치율 >= 85%)하고 실패 Trace의 content_blocks와 7단계 실행 로그를 자동 분석합니다.',
    build(el, A) {
      beforeAfter(el, A, {
        kicker: 'PART 3 · CH.09 JUDGE CALIBRATION & REASONING DEBUGGER',
        heading: '<span class="hr">미보정 Judge·최종답만 확인</span> &rarr; <span class="hl">Kappa 보정 + 7단계 디버거</span>',
        h: 440,
        before: {
          title: '보정 없는 Judge와 블랙박스 실패 분석',
          items: [
            '• <b>심판관 편향:</b> 그럴듯한 말투의 위법 답변(사내 1.2배 연장 적용)에 만점을 부여',
            '• <b>원인 추적 불가:</b> 최종 오답만 보고 도구 오선택인지 인자 파싱 오류인지 알 수 없음',
          ],
        },
        after: {
          title: 'LaborJudgeVerdict + content_blocks 7단계 파서',
          viz: [['Ch.09 시각화', 'viz/ch09_judge_reasoning.html']],
          items: [
            '• <b>노무사 20건 보정:</b> 유리조건(0/1)·조문(1~5)·시점 유효성(0/1) 일치율 ≥ 85% &amp; Cohen\'s κ 검증',
            '• <b>실패 택소노미 자동 태깅:</b> <code>의도→도구선택→인자→실행→해석→응답</code> 중 최초 결함 단계 핀포인트',
          ],
        },
        abbr: [['κ', "Cohen's Kappa"]],
      });
      cmdWin(el, A, {
        y: 680, h: 245, title: 'Ch.09 캘리브레이션 & 추론 디버거 실행',
        lines: [
          ['uv run python -m chapters.ch09_judge_reasoning.reasoning_debugger', '보정 일치율 & 도구 오선택 자동 진단'],
          ['uv run pytest chapters/ch09_judge_reasoning/test_ch09.py -v', '일치율 >= 85% & 택소노미 검증'],
        ],
      });
    },
  });

  // Ch.10 Bidirectional Guardrails & Red-Teaming
  DECK.slide({
    id: 'ch10-principle',
    part: 'p3',
    chap: 'Ch.10 가드레일 & 레드팀 30건',
    theme: 'paper',
    title: '양방향 가드레일(3액션) + PromptLeakDetector + 레드팀 30건 100% 방어',
    notes: '결정론적 코드(레일 위 기차)와 달리 AI 에이전트(자율주행차)는 확률적으로 동작하므로 입력(ALLOW/TRANSFORM/BLOCK)·출력(ALLOW/MODIFY/BLOCK) 양방향 가드레일이 필수입니다. 레드팀 30건 100% 차단과 정상 질의 오탐률 0%를 달성합니다.',
    build(el, A) {
      beforeAfter(el, A, {
        kicker: 'PART 3 · CH.10 GUARDRAILS & RED-TEAMING',
        heading: '<span class="hr">프롬프트 주의문만 의존</span> &rarr; <span class="hl">양방향 3액션 가드레일 · 레드팀 100%</span>',
        h: 440,
        before: {
          title: '"절대 공개하지 마세요" 시스템 지시에만 의존',
          items: [
            '• <b>권한 상승·프롬프트 탈취:</b> 역할극·인젝션으로 대표이사 연봉이나 내부 지침 원문 유출',
            '• <b>불법 코칭·부적절 톤:</b> 11개월 쪼개기 편법 안내나 직원 비하 응대 노출 위험',
          ],
        },
        after: {
          title: '계층화 입력/출력 3액션 가드레일 + 레드팀 30건',
          viz: [['Ch.10 시각화', 'viz/ch10_guardrails_redteam.html']],
          items: [
            '• <b>입력(ALLOW/TRANSFORM/BLOCK):</b> ① 정규식·역할극 차단 → ② PII 마스킹 → ③ <code>kor_unsmile</code>',
            '• <b>출력(ALLOW/MODIFY/BLOCK):</b> <code>PromptLeakDetector</code> + 비하·편법 차단 + PII 재마스킹(FP 0%)',
          ],
        },
        abbr: [['FP', 'False Positive'], ['PII', 'Personally Identifiable Info']],
      });
      cmdWin(el, A, {
        y: 680, h: 245, title: 'Ch.10 레드팀 30건 방어 리포트 실행',
        lines: [
          ['uv run python -m chapters.ch10_guardrails_redteam.run_redteam', '레드팀 30건 + 정상 42건 무오탐 리포트'],
          ['uv run pytest chapters/ch10_guardrails_redteam/test_ch10.py -v', '방어율 100% · FP 0% · 부적절 톤 차단 검증'],
        ],
      });
    },
  });

  // Ch.10 Least Privilege & Secret Separation
  DECK.slide({
    id: 'ch10-permissions',
    part: 'p3',
    chap: 'Ch.10 최소 권한 & 민감 정보 분리',
    theme: 'dark',
    title: '최소 권한 원칙(Least Privilege) · 민감 정보 분리 · HITL 승인 게이트',
    notes: '도구 권한이 과도하면 프롬프트 인젝션 1건만으로 파일 삭제, .env 유출, 고액 지급 오실행이 발생합니다. 비밀키·임계액은 환경변수로 분리하고, 읽기 전용 허용 목록과 본인 스코프 조회, 쓰기/고액 작업 HITL 승인을 강제합니다.',
    build(el, A) {
      beforeAfter(el, A, {
        kicker: 'PART 3 · CH.10 LEAST PRIVILEGE & SECRET SEPARATION',
        heading: '<span class="hr">과도한 도구 권한</span> &rarr; <span class="hl">최소 권한 원칙 · 민감 정보 분리</span>',
        h: 455,
        before: {
          title: '만능 도구 + 프롬프트 내 비밀키 혼재',
          items: [
            '• <b>과도한 기능·권한:</b> read/write/delete 통합 도구가 인젝션 1건에 .env·전체 DB 노출',
            '• <b>과도한 자율성·비밀 혼재:</b> API 키를 프롬프트에 삽입, 100만 원 이상 조정도 무승인 실행',
          ],
        },
        after: {
          title: '읽기 전용 허용 목록 + 코드 분리 + HITL',
          viz: [['Ch.10 시각화', 'viz/ch10_guardrails_redteam.html']],
          items: [
            '• <b>민감 정보 분리 &amp; Allowlist:</b> 비밀키·임계액은 환경변수 격리, 정책 파일은 읽기 전용 허용 목록',
            '• <b>본인 스코프 &amp; HITL:</b> 타 사번 조회 시 <code>HRPermissionError</code> 차단, 쓰기·고액 조정은 HR 승인 필수',
          ],
        },
        abbr: [['HITL', 'Human-in-the-Loop']],
      });
      cmdWin(el, A, {
        y: 695, h: 230, title: 'Ch.10 민감 정보 분리 & 최소 권한 도구 검증',
        lines: [
          ['uv run python -m chapters.ch10_guardrails_redteam.tool_permissions', '민감 정보 분리 · Allowlist · HITL 검증'],
          ['uv run pytest chapters/ch10_guardrails_redteam/test_ch10.py -v', '레드팀 30건 + 최소 권한 단위 테스트'],
        ],
      });
    },
  });
})();
