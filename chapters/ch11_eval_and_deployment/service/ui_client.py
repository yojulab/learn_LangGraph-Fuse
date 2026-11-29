"""Ch 11-4: Streamlit 경량 클라이언트 (스트리밍 응답 및 피드백 버튼 포함)."""

from __future__ import annotations

import os

import httpx
import streamlit as st

API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000")

st.set_page_config(page_title="LangGraph + LangFuse Agent", page_icon="🧭")
st.title("🧭 실무형 AI 에이전트 콘솔 (Ch 11)")

query = st.text_input("질문을 입력하세요", placeholder="예: 제주도 해산물 맛집과 어울리는 와인 추천해줘")
session_id = st.text_input("세션 ID", value="streamlit-demo")

if st.button("실행", type="primary") and query:
    with st.spinner("멀티 에이전트 그래프 실행 중..."):
        try:
            with httpx.stream(
                "POST",
                f"{API_BASE_URL}/chat/stream",
                json={"query": query, "session_id": session_id},
                timeout=30.0,
            ) as resp:
                events: list[str] = []
                for line in resp.iter_lines():
                    if line.startswith("data: ") and line != "data: [DONE]":
                        events.append(line.removeprefix("data: "))
                st.success("실행 완료")
                st.json(events)
        except Exception as exc:
            st.error(f"API 호출 실패: {exc}")

col1, col2 = st.columns(2)
with col1:
    if st.button("👍 도움됨 (Score 1.0)"):
        st.info("피드백(1.0) 기록 요청 준비 완료")
with col2:
    if st.button("👎 개선필요 (Score 0.0)"):
        st.warning("피드백(0.0) 기록 요청 준비 완료")
