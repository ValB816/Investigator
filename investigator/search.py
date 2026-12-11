"""Lightweight keyword / TF-IDF search over ingested documents.

No external dependencies: a small in-memory TF-IDF ranker that is good enough
for grounding the agent's answers and for the `search` command. Matching is
accent- and case-insensitive so it works across EN/ES/IT text.
"""

from __future__ import annotations

import math
import re
import unicodedata
from collections import Counter
from dataclasses import dataclass
from typing import Dict, List

from .models import Document

_TOKEN_RE = re.compile(r"\w+", re.UNICODE)


def _normalize(text: str) -> str:
    """Lowercase and strip accents for robust cross-language matching."""
    text = text.lower()
    nfkd = unicodedata.normalize("NFKD", text)
    return "".join(c for c in nfkd if not unicodedata.combining(c))


def tokenize(text: str) -> List[str]:
    return _TOKEN_RE.findall(_normalize(text))


@dataclass
class SearchHit:
    document: Document
    score: float
    snippet: str


def _snippet(text: str, query_tokens: List[str], width: int = 160) -> str:
    """Return a short excerpt around the first query-token match."""
    norm = _normalize(text)
    pos = -1
    for tok in query_tokens:
        pos = norm.find(tok)
        if pos != -1:
            break
    if pos == -1:
        excerpt = text[:width]
    else:
        start = max(0, pos - width // 2)
        excerpt = text[start:start + width]
    excerpt = " ".join(excerpt.split())
    return excerpt + ("…" if len(text) > len(excerpt) else "")


class SearchIndex:
    """Builds a TF-IDF index over a set of documents."""

    def __init__(self, documents: List[Document]):
        self.documents = documents
        self._doc_tokens: List[List[str]] = [tokenize(d.text) for d in documents]
        self._doc_tf: List[Counter] = [Counter(toks) for toks in self._doc_tokens]
        self._idf: Dict[str, float] = self._compute_idf()

    def _compute_idf(self) -> Dict[str, float]:
        n = len(self.documents)
        df: Counter = Counter()
        for toks in self._doc_tokens:
            for term in set(toks):
                df[term] += 1
        return {
            term: math.log((1 + n) / (1 + freq)) + 1.0
            for term, freq in df.items()
        }

    def search(self, query: str, top_k: int = 5) -> List[SearchHit]:
        q_tokens = tokenize(query)
        if not q_tokens or not self.documents:
            return []

        hits: List[SearchHit] = []
        for doc, tf, toks in zip(self.documents, self._doc_tf, self._doc_tokens):
            if not toks:
                continue
            length = len(toks)
            score = 0.0
            for term in q_tokens:
                if term in tf:
                    tf_norm = tf[term] / length
                    score += tf_norm * self._idf.get(term, 1.0)
            if score > 0:
                hits.append(SearchHit(
                    document=doc,
                    score=round(score, 5),
                    snippet=_snippet(doc.text, q_tokens),
                ))

        hits.sort(key=lambda h: h.score, reverse=True)
        return hits[:top_k]
