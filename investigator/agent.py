"""The investigation agent: orchestrates ingestion, search, Q&A, and case state.

This is the layer the CLI (and any future UI) talks to. It ties together the
store, the search index, and the LLM backend.
"""

from __future__ import annotations

from typing import List, Optional, Tuple

from .ingest import ingest_path
from .llm import LLM, get_llm
from .models import Case, Entity, Event, Finding
from .search import SearchHit, SearchIndex
from .store import Store


class Agent:
    def __init__(self, store: Optional[Store] = None, llm: Optional[LLM] = None):
        self.store = store or Store()
        self.llm = llm or get_llm()

    # ---- case lifecycle ------------------------------------------------
    def new_case(self, name: str, language: str = "en") -> Case:
        case = Case.create(name=name, language=language)
        self.store.save(case)
        self.store.set_active(case.id)
        return case

    def active_case(self) -> Optional[Case]:
        return self.store.get_active()

    # ---- ingestion -----------------------------------------------------
    def ingest(self, case: Case, path: str) -> Tuple[int, List[str]]:
        docs, skipped = ingest_path(path)
        case.documents.extend(docs)
        self.store.save(case)
        return len(docs), skipped

    # ---- search & Q&A --------------------------------------------------
    def search(self, case: Case, query: str, top_k: int = 5) -> List[SearchHit]:
        index = SearchIndex(case.documents)
        return index.search(query, top_k=top_k)

    def ask(self, case: Case, question: str, top_k: int = 5) -> Tuple[str, List[SearchHit]]:
        hits = self.search(case, question, top_k=top_k)
        answer = self.llm.answer(question, hits, lang=case.language)
        return answer, hits

    # ---- case annotations ----------------------------------------------
    def add_finding(self, case: Case, text: str, importance: str = "medium",
                    tags: Optional[List[str]] = None) -> Finding:
        finding = Finding.create(text=text, importance=importance, tags=tags)
        case.findings.append(finding)
        self.store.save(case)
        return finding

    def add_entity(self, case: Case, name: str, kind: str = "person",
                   notes: str = "") -> Entity:
        entity = Entity.create(name=name, kind=kind, notes=notes)
        # Count mentions across ingested documents.
        lowered = name.lower()
        entity.mentions = sum(d.text.lower().count(lowered) for d in case.documents)
        case.entities.append(entity)
        self.store.save(case)
        return entity

    def add_event(self, case: Case, when: str, description: str) -> Event:
        event = Event.create(when=when, description=description)
        case.events.append(event)
        self.store.save(case)
        return event
