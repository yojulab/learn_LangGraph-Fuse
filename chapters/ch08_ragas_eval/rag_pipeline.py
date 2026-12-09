"""Ch.08 취업규칙 + 근로기준법 하이브리드 RAG 파이프라인 (`rag_pipeline.py`).

`chunk_size` 설정(예: 300 vs 800)에 따라 `data/company_policy_nextwork.md`와
`data/labor_law_articles.json`을 청킹·검색하고 검색된 컨텍스트에만 근거한 답변을 생성한다.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parents[2]
POLICY_FILE = ROOT_DIR / "data" / "company_policy_nextwork.md"
LAW_FILE = ROOT_DIR / "data" / "labor_law_articles.json"

TOKEN_RE = re.compile(r"[가-힣A-Za-z0-9.%]+")


@dataclass
class DocumentChunk:
    chunk_id: str
    source: str
    article: str
    text: str


def _tokenize(text: str) -> set[str]:
    raw_tokens = {t.lower() for t in TOKEN_RE.findall(text) if len(t) >= 2}
    # 한국어 조사 결합 토큰("연장수당은" -> "연장수당", "연차휴가를" -> "연차") 보조 부분어근 추가
    stems: set[str] = set(raw_tokens)
    for tok in raw_tokens:
        if len(tok) >= 3:
            stems.add(tok[:2])
            stems.add(tok[:3])
    return stems


class PayLawRAGPipeline:
    """청크 크기(`chunk_size`) 실험을 지원하는 노동법 + 취업규칙 RAG 파이프라인."""

    def __init__(self, chunk_size: int = 800, top_k: int = 3) -> None:
        self.chunk_size = chunk_size
        self.top_k = top_k
        self.chunks: list[DocumentChunk] = self._build_chunks(chunk_size)

    def _build_chunks(self, chunk_size: int) -> list[DocumentChunk]:
        chunks: list[DocumentChunk] = []
        policy_md = POLICY_FILE.read_text(encoding="utf-8")

        # 1) 취업규칙 원문 전체를 고정 길이(chunk_size)로 슬라이싱:
        #    소형 청크(chunk_size=300)에서는 조문 본문과 하단 검증 노트·단서가 서로 다른 청크로 분절되며,
        #    대형 청크(chunk_size=800)에서는 조문과 예외·유리조건 단서가 한 청크 안에 온전히 보존됨.
        idx = 0
        step = max(120, chunk_size)
        for sec in policy_md.split("## "):
            sec = sec.strip()
            if not sec:
                continue
            for pos in range(0, len(sec), step):
                piece = sec[pos : pos + step].strip()
                if not piece:
                    continue
                idx += 1
                m = re.search(r"취업규칙\s*제\d+조", piece)
                art_label = m.group(0) if m else "취업규칙 일반"
                chunks.append(
                    DocumentChunk(
                        chunk_id=f"POL-{idx:03d}",
                        source="사내취업규칙",
                        article=art_label,
                        text=piece,
                    )
                )

        # 2) 근로기준법 JSON 조문 청킹
        laws: list[dict[str, Any]] = json.loads(LAW_FILE.read_text(encoding="utf-8"))
        for law in laws:
            art = f"{law['law_name']} {law['article']}"
            full_text = (
                f"[{art} {law['title']}] {law['content']} "
                f"(핵심키워드: {', '.join(law.get('keywords', []))})"
            )
            step = max(120, chunk_size)
            for pos in range(0, len(full_text), step):
                piece = full_text[pos : pos + step].strip()
                if piece:
                    idx += 1
                    chunks.append(
                        DocumentChunk(
                            chunk_id=f"LAW-{idx:03d}",
                            source="근로기준법",
                            article=art,
                            text=piece,
                        )
                    )
        return chunks

    def retrieve(self, query: str, top_k: int | None = None) -> list[DocumentChunk]:
        k = top_k or self.top_k
        q_tokens = _tokenize(query)
        scored: list[tuple[float, DocumentChunk]] = []
        for ch in self.chunks:
            c_tokens = _tokenize(ch.text)
            overlap = len(q_tokens & c_tokens)
            # 조문 번호 직접 매칭 시 가중치 부여
            bonus = 3.0 if ch.article in query else 0.0
            score = overlap / max(1.0, len(q_tokens) ** 0.5) + bonus
            scored.append((score, ch))

        scored.sort(key=lambda item: item[0], reverse=True)
        return [ch for _, ch in scored[:k]]

    def query(self, question: str) -> dict[str, Any]:
        retrieved = self.retrieve(question)
        contexts = [c.text for c in retrieved]
        # 검색된 컨텍스트에 존재하는 사실(claims)만 추출해 응답을 합성 (환각 억제)
        summary_sentences = []
        for c in retrieved[:2]:
            first_line = c.text.replace("\n", " ").strip()
            summary_sentences.append(first_line[:180])
        response = f"질문('{question}') 관련 규정 확인 결과: " + " / ".join(summary_sentences)
        return {
            "question": question,
            "chunk_size": self.chunk_size,
            "retrieved_chunks": retrieved,
            "retrieved_contexts": contexts,
            "response": response,
        }
