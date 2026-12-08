"""Ch.03 - 02: MCP(Model Context Protocol) 기반 국가법령정보 & 사내 HR 정책 Read-Only 어댑터."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import config  # noqa: E402
import paylaw_core  # noqa: E402
import visualizer  # noqa: E402

FORBIDDEN_MUTATION_RE = re.compile(r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|TRUNCATE|GRANT)\b", re.IGNORECASE)


class ReadOnlyPayLawMCPServer:
    """Standardized Read-Only MCP tool registry for National Labor Law & NextWork HR DB."""

    def list_tools(self) -> list[dict[str, Any]]:
        return [
            {
                "name": "mcp_search_national_labor_law",
                "description": "국가법령정보 근로기준법·최저임금법·퇴직급여보장법 최신 조문 조회 (Read-Only)",
                "readOnlyHint": True,
            },
            {
                "name": "mcp_search_company_hr_policy",
                "description": "(주)넥스트워크 사내 취업규칙 및 복지 정책 조항 조회 (Read-Only)",
                "readOnlyHint": True,
            },
            {
                "name": "mcp_get_masked_worklog",
                "description": "사내 근태 DB에서 비식별화(PII 마스킹)된 근로시간·근속개월 조회 (Read-Only)",
                "readOnlyHint": True,
            },
        ]

    def call_tool(self, tool_name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        raw_arg_str = json.dumps(arguments, ensure_ascii=False)
        if FORBIDDEN_MUTATION_RE.search(raw_arg_str):
            return {
                "isError": True,
                "error": "READ_ONLY_GUARDRAIL_VIOLATION: MCP 어댑터는 데이터 변경(INSERT/UPDATE/DELETE/DROP)을 허용하지 않습니다.",
            }

        if tool_name == "mcp_search_national_labor_law":
            return {"isError": False, "content": paylaw_core.search_labor_law(arguments.get("query", ""), top_k=2)}
        if tool_name == "mcp_search_company_hr_policy":
            return {"isError": False, "content": paylaw_core.search_company_policy(arguments.get("query", ""), top_k=2)}
        if tool_name == "mcp_get_masked_worklog":
            emp_id = arguments.get("emp_id", "NW-1001")
            records = json.loads((config.RAW_DATAS_DIR / "hr_employees_sample.json").read_text(encoding="utf-8"))
            rec = next((r for r in records if r["emp_id"] == emp_id), records[0])
            # 최소 권한 원칙: 성명 마스킹 후 근태 수치만 반환
            safe_rec = {**rec, "name": rec["name"][0] + "**"}
            return {"isError": False, "content": safe_rec}

        return {"isError": True, "error": f"Unknown MCP tool: {tool_name}"}


if __name__ == "__main__":
    mcp = ReadOnlyPayLawMCPServer()
    t1 = mcp.call_tool("mcp_search_national_labor_law", {"query": "제56조 야간근로"})
    t2 = mcp.call_tool("mcp_get_masked_worklog", {"emp_id": "NW-1001"})
    t3 = mcp.call_tool("mcp_get_masked_worklog", {"emp_id": "NW-1001; UPDATE hr_salary SET hourly_wage=999999"})

    visualizer.render_cli_table(
        "[Ch.03-02] Read-Only MCP 법령·HR 어댑터 호출 및 쓰기 차단 검증",
        ["호출 도구", "에러 여부", "반환 요약"],
        [
            ["mcp_search_national_labor_law", str(t1["isError"]), t1["content"][0]["article_id"]],
            ["mcp_get_masked_worklog (정상)", str(t2["isError"]), str(t2["content"])[:85]],
            ["mcp_get_masked_worklog (UPDATE 인젝션)", str(t3["isError"]), t3["error"]],
        ],
    )
