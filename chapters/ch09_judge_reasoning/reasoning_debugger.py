"""Ch.09 실패 Trace의 `content_blocks`(추론 요약) & 7단계 실행 로그 디버거 (`reasoning_debugger.py`).

도서 13.4절 [그림 13-3] 7단계 실행 흐름:
1.질문수신 -> 2.의도분류 -> 3.도구선택 -> 4.인자생성 -> 5.도구실행 -> 6.결과해석 -> 7.응답생성
을 파싱하여 실패 지점과 실패 택소노미를 자동 태깅한다.
"""

from __future__ import annotations

from typing import Any

import visualizer
from chapters.ch09_judge_reasoning.calibrate_judge import run_judge_calibration

SEVEN_STAGES = (
    "질문수신",
    "의도분류",
    "도구선택",
    "인자생성",
    "도구실행",
    "결과해석",
    "응답생성",
)


def extract_reasoning_summaries(content_blocks: list[dict[str, Any]] | None) -> list[str]:
    """모델 응답의 `content_blocks`에서 `type == 'reasoning'` 요약 텍스트를 추출한다."""
    if not content_blocks:
        return []
    texts: list[str] = []
    for block in content_blocks:
        if block.get("type") == "reasoning":
            for item in block.get("summary", []):
                txt = str(item.get("text", "")).strip()
                if txt:
                    texts.append(txt)
            direct_txt = str(block.get("text", "")).strip()
            if direct_txt:
                texts.append(direct_txt)
    return texts


def diagnose_failed_trace(trace_record: dict[str, Any]) -> dict[str, Any]:
    """실패 Trace의 `content_blocks`와 7단계 실행 로그를 대조해 최초 결함 단계와 택소노미를 자동 식별한다."""
    reasoning_texts = extract_reasoning_summaries(trace_record.get("content_blocks"))
    joined_reasoning = " ".join(reasoning_texts)
    steps: list[dict[str, Any]] = trace_record.get("execution_steps", [])
    expected: dict[str, Any] = trace_record.get("expected", {})

    for step in steps:
        stage = step.get("stage", "")
        status = step.get("status", "ok")
        detail = step.get("detail", {})

        # 2단계: 의도 분류 실패
        if stage == "의도분류":
            exp_intent = expected.get("intent")
            if status == "error" or (exp_intent and detail.get("predicted_intent") != exp_intent):
                return {
                    "trace_id": trace_record.get("trace_id", "unknown"),
                    "failed_stage": "의도분류",
                    "stage_index": 2,
                    "taxonomy": "INTENT_MISCLASSIFICATION",
                    "reasoning_evidence": joined_reasoning,
                    "remediation": "라우터 프롬프트에 도메인 경계 예시(급여수당 vs 연차휴가 vs 퇴직금)를 명시하세요.",
                }

        # 3단계: 도구 오선택 (Observation Eval 핵심)
        if stage == "도구선택":
            exp_tool = expected.get("tool")
            selected_tool = detail.get("selected_tool")
            if status == "error" or (exp_tool and selected_tool != exp_tool):
                return {
                    "trace_id": trace_record.get("trace_id", "unknown"),
                    "failed_stage": "도구선택",
                    "stage_index": 3,
                    "taxonomy": "TOOL_MISSELECTION",
                    "selected_tool": selected_tool,
                    "expected_tool": exp_tool,
                    "reasoning_evidence": joined_reasoning,
                    "remediation": f"도구 설명(docstring)에서 '{selected_tool}'과 '{exp_tool}'의 적용 조건을 분리하세요.",
                }

        # 4단계: 도구 인자 추출 오류
        if stage == "인자생성":
            exp_args = expected.get("tool_args", {})
            actual_args = detail.get("tool_args", {})
            for k, v in exp_args.items():
                if actual_args.get(k) != v:
                    return {
                        "trace_id": trace_record.get("trace_id", "unknown"),
                        "failed_stage": "인자생성",
                        "stage_index": 4,
                        "taxonomy": "ARGUMENT_EXTRACTION_ERROR",
                        "mismatched_arg": k,
                        "reasoning_evidence": joined_reasoning,
                        "remediation": f"인자 '{k}' 파싱 규칙(시간·시급·적용연도 기본값)을 정규화 파서로 보강하세요.",
                    }

        # 5단계: 도구 실행 런타임 오류/타임아웃
        if stage == "도구실행" and (status == "error" or detail.get("exception")):
            return {
                "trace_id": trace_record.get("trace_id", "unknown"),
                "failed_stage": "도구실행",
                "stage_index": 5,
                "taxonomy": "TOOL_EXECUTION_ERROR",
                "reasoning_evidence": joined_reasoning,
                "remediation": "외부 API/DB 타임아웃 및 Tenacity 재시도(ch12)를 적용하세요.",
            }

        # 6단계: 도구 결과 오해석
        if stage == "결과해석" and (status == "error" or detail.get("misinterpreted")):
            return {
                "trace_id": trace_record.get("trace_id", "unknown"),
                "failed_stage": "결과해석",
                "stage_index": 6,
                "taxonomy": "RESULT_MISINTERPRETATION",
                "reasoning_evidence": joined_reasoning,
                "remediation": "도구 반환 JSON 필드명을 명확히(total_allowance vs monthly_salary) 구분하세요.",
            }

        # 7단계: 최종 응답 환각 / 스키마 위반
        if stage == "응답생성" and (status == "error" or detail.get("hallucination")):
            return {
                "trace_id": trace_record.get("trace_id", "unknown"),
                "failed_stage": "응답생성",
                "stage_index": 7,
                "taxonomy": "RESPONSE_HALLUCINATION",
                "reasoning_evidence": joined_reasoning,
                "remediation": "with_structured_output(method='json_schema') 및 출력 가드레일을 강제하세요.",
            }

    return {
        "trace_id": trace_record.get("trace_id", "unknown"),
        "failed_stage": "NONE",
        "stage_index": 0,
        "taxonomy": "HEALTHY",
        "reasoning_evidence": joined_reasoning,
        "remediation": "결함 없음",
    }


def main() -> None:
    cal = run_judge_calibration()
    sample_failed_trace = {
        "trace_id": "trace-fail-tool-001",
        "content_blocks": [
            {
                "type": "reasoning",
                "summary": [
                    {
                        "text": (
                            "사용자가 '월급 210만 원 최저임금 미달 여부'를 물었다. 급여 관련 질문이므로 "
                            "일단 calc_overtime_pay 도구를 호출해 계산해 보자."
                        )
                    }
                ],
            }
        ],
        "expected": {"intent": "minimum_wage", "tool": "check_minimum_wage"},
        "execution_steps": [
            {"stage": "질문수신", "status": "ok", "detail": {"query": "월급 210만 원 주 40시간 최저임금 위반인가요?"}},
            {"stage": "의도분류", "status": "ok", "detail": {"predicted_intent": "minimum_wage"}},
            {"stage": "도구선택", "status": "ok", "detail": {"selected_tool": "calc_overtime_pay"}},
            {"stage": "인자생성", "status": "ok", "detail": {"tool_args": {"hourly_wage": 2100000}}},
        ],
    }
    diag = diagnose_failed_trace(sample_failed_trace)

    visualizer.render_cli_table(
        f"Ch.09 Reasoning 디버거 & Judge 보정 (일치율={cal['agreement_rate']*100:.1f}%, Kappa={cal['cohens_kappa']:.3f})",
        ["Trace ID", "식별된 실패 단계", "택소노미 태그", "추론 블록 증거 요약", "자동 개선 가이드"],
        [
            [
                diag["trace_id"],
                f"{diag['stage_index']}단계: {diag['failed_stage']}",
                diag["taxonomy"],
                diag["reasoning_evidence"][:48] + "...",
                diag["remediation"],
            ]
        ],
    )
    visualizer.save_mermaid_html(
        "ch09_judge_reasoning.html",
        "Ch.09 LLM-as-a-Judge 캘리브레이션(Kappa) & 7단계 Reasoning 디버거",
        'flowchart LR\n'
        '  S1["1.질문수신"] --> S2["2.의도분류"] --> S3["3.도구선택"] --> S4["4.인자생성"] --> S5["5.도구실행"] --> S6["6.결과해석"] --> S7["7.응답생성"]\n'
        '  S3 -. "content_blocks 분석\\nTOOL_MISSELECTION 탐지" .-> T["자동 실패 택소노미 태깅"]',
        note="최종 오답만 보는 대신 content_blocks 추론 요약과 7단계 의사결정 로그를 결합해 어느 단계에서 틀어졌는지 즉시 태깅합니다.",
    )


if __name__ == "__main__":
    main()
