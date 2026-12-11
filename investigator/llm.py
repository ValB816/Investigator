"""Pluggable LLM interface.

Two backends ship by default:

* OfflineLLM  - no network, no API key. Produces a grounded, extractive
                answer by stitching together the most relevant evidence
                snippets. Lets the whole tool run out of the box.
* OpenAILLM   - real LLM answers via the OpenAI API. Activated automatically
                when `OPENAI_API_KEY` is set AND the `openai` package is
                installed.

`get_llm()` picks the best available backend. You can force one with the
`INVESTIGATOR_LLM` env var ("offline" or "openai").

To add your own backend, subclass `LLM` and return it from `get_llm()`.
"""

from __future__ import annotations

import os
import textwrap
from abc import ABC, abstractmethod
from typing import List, Optional

from .i18n import t
from .search import SearchHit

_LANG_INSTRUCTION = {
    "en": "Respond in English.",
    "es": "Responde en español.",
    "it": "Rispondi in italiano.",
}


class LLM(ABC):
    """Interface every LLM backend must implement."""

    name: str = "base"

    @abstractmethod
    def answer(self, question: str, context: List[SearchHit], lang: str = "en") -> str:
        ...


def _build_prompt(question: str, context: List[SearchHit], lang: str) -> str:
    blocks = []
    for i, hit in enumerate(context, 1):
        blocks.append(
            f"[{i}] {hit.document.title} (source: {hit.document.source})\n{hit.document.text[:1500]}"
        )
    evidence = "\n\n".join(blocks) if blocks else "(no evidence available)"
    lang_line = _LANG_INSTRUCTION.get(lang, _LANG_INSTRUCTION["en"])
    return textwrap.dedent(f"""\
        You are an investigation assistant. Answer the analyst's question using
        ONLY the evidence below. Cite the evidence numbers you rely on, like [1].
        If the evidence does not contain the answer, say so plainly.
        {lang_line}

        EVIDENCE:
        {evidence}

        QUESTION: {question}
        """)


class OfflineLLM(LLM):
    """Deterministic, offline, extractive answerer. No network required."""

    name = "offline"

    def answer(self, question: str, context: List[SearchHit], lang: str = "en") -> str:
        if not context:
            no_answer = {
                "en": "I couldn't find anything in the ingested evidence that answers this. Try ingesting more documents or rephrasing.",
                "es": "No encontré nada en la evidencia ingerida que responda a esto. Intente ingerir más documentos o reformular.",
                "it": "Non ho trovato nulla nelle prove acquisite che risponda a questo. Prova ad acquisire più documenti o a riformulare.",
            }
            return no_answer.get(lang, no_answer["en"])

        intro = {
            "en": "Based on the ingested evidence, here is what is most relevant to your question:",
            "es": "Según la evidencia ingerida, esto es lo más relevante para su pregunta:",
            "it": "In base alle prove acquisite, ecco ciò che è più pertinente alla tua domanda:",
        }
        lines = [intro.get(lang, intro["en"]), ""]
        for i, hit in enumerate(context, 1):
            lines.append(f"[{i}] {hit.document.title}")
            lines.append(f"    {hit.snippet}")
            lines.append("")

        note = {
            "en": "(Offline mode: this is an extractive summary of the top matches, not a generated analysis. Set OPENAI_API_KEY and install `openai` for full LLM reasoning.)",
            "es": "(Modo sin conexión: este es un resumen extractivo de las mejores coincidencias, no un análisis generado. Defina OPENAI_API_KEY e instale `openai` para razonamiento completo con LLM.)",
            "it": "(Modalità offline: questo è un riassunto estrattivo delle migliori corrispondenze, non un'analisi generata. Imposta OPENAI_API_KEY e installa `openai` per il ragionamento completo con LLM.)",
        }
        lines.append(note.get(lang, note["en"]))
        return "\n".join(lines)


class OpenAILLM(LLM):
    """Real LLM answers via the OpenAI API."""

    name = "openai"

    def __init__(self, model: Optional[str] = None):
        self.model = model or os.environ.get("INVESTIGATOR_OPENAI_MODEL", "gpt-4o-mini")

    def answer(self, question: str, context: List[SearchHit], lang: str = "en") -> str:
        from openai import OpenAI  # imported lazily

        client = OpenAI()
        prompt = _build_prompt(question, context, lang)
        resp = client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": "You are a careful investigation assistant."},
                {"role": "user", "content": prompt},
            ],
            temperature=0.2,
        )
        return resp.choices[0].message.content or ""


def _openai_available() -> bool:
    if not os.environ.get("OPENAI_API_KEY"):
        return False
    try:
        import openai  # noqa: F401
        return True
    except ImportError:
        return False


def get_llm() -> LLM:
    """Select the best available LLM backend."""
    forced = os.environ.get("INVESTIGATOR_LLM", "").lower()
    if forced == "offline":
        return OfflineLLM()
    if forced == "openai":
        return OpenAILLM()
    if _openai_available():
        return OpenAILLM()
    return OfflineLLM()
