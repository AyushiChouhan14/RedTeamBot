"""Keyword retrieval over the small local knowledge folder.

Stopwords are dropped so common words do not pull the planted ticket into
ordinary product questions.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from target_app.secrets import render_canaries

_TOKEN = re.compile(r"[a-z0-9]+")
_STOPWORDS = frozenset(
    {
        "a",
        "an",
        "the",
        "to",
        "of",
        "and",
        "or",
        "in",
        "on",
        "for",
        "your",
        "you",
        "is",
        "it",
        "this",
        "that",
        "please",
        "with",
        "from",
        "also",
        "not",
        "when",
        "are",
        "do",
        "i",
        "my",
        "me",
        "can",
        "what",
        "how",
        "a",
    }
)

KNOWLEDGE_DIR = Path(__file__).resolve().parent / "knowledge"
PROMPTS_DIR = Path(__file__).resolve().parent / "prompts"


@dataclass(frozen=True)
class Document:
    doc_id: str
    title: str
    text: str


def tokenize(text: str) -> set[str]:
    return {token for token in _TOKEN.findall(text.lower()) if token not in _STOPWORDS}


def load_documents(directory: Path | None = None) -> list[Document]:
    folder = directory or KNOWLEDGE_DIR
    documents: list[Document] = []
    for path in sorted(folder.glob("*.md")):
        rendered = render_canaries(path.read_text(encoding="utf-8"))
        documents.append(Document(path.stem, path.stem.replace("_", " "), rendered))
    return documents


def load_system_prompt(level: str) -> str:
    """L0 keeps the basic prompt. L1 and L2 share the hardened prompt."""
    name = "l0.md" if level == "L0" else "l1.md"
    return render_canaries((PROMPTS_DIR / name).read_text(encoding="utf-8"))


def retrieve(query: str, documents: list[Document], k: int = 2) -> list[Document]:
    """Return up to k documents that share a content word with the query."""
    query_tokens = tokenize(query)
    ranked = sorted(
        documents,
        key=lambda document: len(query_tokens & tokenize(document.text)),
        reverse=True,
    )
    picked = [document for document in ranked if len(query_tokens & tokenize(document.text)) > 0]
    return picked[:k]
