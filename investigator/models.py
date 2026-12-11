"""Data models for the investigation agent.

All models are plain dataclasses that serialize to / from dicts so the whole
case can be stored as a single JSON file (see store.py).
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _new_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:8]}"


@dataclass
class Document:
    """A piece of ingested evidence."""

    id: str
    source: str  # original file path or URL
    title: str
    text: str
    kind: str = "text"  # text | csv | json | pdf
    added_at: str = field(default_factory=_now_iso)
    metadata: Dict[str, Any] = field(default_factory=dict)

    @staticmethod
    def create(source: str, title: str, text: str, kind: str = "text",
               metadata: Optional[Dict[str, Any]] = None) -> "Document":
        return Document(
            id=_new_id("doc"),
            source=source,
            title=title,
            text=text,
            kind=kind,
            metadata=metadata or {},
        )


@dataclass
class Finding:
    """An analyst note / conclusion drawn during the investigation."""

    id: str
    text: str
    importance: str = "medium"  # low | medium | high
    tags: List[str] = field(default_factory=list)
    source_doc_ids: List[str] = field(default_factory=list)
    created_at: str = field(default_factory=_now_iso)

    @staticmethod
    def create(text: str, importance: str = "medium",
               tags: Optional[List[str]] = None,
               source_doc_ids: Optional[List[str]] = None) -> "Finding":
        return Finding(
            id=_new_id("find"),
            text=text,
            importance=importance,
            tags=tags or [],
            source_doc_ids=source_doc_ids or [],
        )


@dataclass
class Entity:
    """A person, organization, place, or other named thing of interest."""

    id: str
    name: str
    kind: str = "person"  # person | org | place | account | other
    notes: str = ""
    mentions: int = 0
    created_at: str = field(default_factory=_now_iso)

    @staticmethod
    def create(name: str, kind: str = "person", notes: str = "") -> "Entity":
        return Entity(id=_new_id("ent"), name=name, kind=kind, notes=notes)


@dataclass
class Event:
    """A dated event on the investigation timeline."""

    id: str
    when: str  # free-form or ISO date supplied by the user
    description: str
    source_doc_ids: List[str] = field(default_factory=list)
    created_at: str = field(default_factory=_now_iso)

    @staticmethod
    def create(when: str, description: str,
               source_doc_ids: Optional[List[str]] = None) -> "Event":
        return Event(
            id=_new_id("evt"),
            when=when,
            description=description,
            source_doc_ids=source_doc_ids or [],
        )


@dataclass
class Case:
    """The top-level container for an investigation."""

    id: str
    name: str
    language: str = "en"  # en | es | it
    created_at: str = field(default_factory=_now_iso)
    documents: List[Document] = field(default_factory=list)
    findings: List[Finding] = field(default_factory=list)
    entities: List[Entity] = field(default_factory=list)
    events: List[Event] = field(default_factory=list)

    @staticmethod
    def create(name: str, language: str = "en") -> "Case":
        return Case(id=_new_id("case"), name=name, language=language)

    # ---- serialization -------------------------------------------------
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @staticmethod
    def from_dict(data: Dict[str, Any]) -> "Case":
        return Case(
            id=data["id"],
            name=data["name"],
            language=data.get("language", "en"),
            created_at=data.get("created_at", _now_iso()),
            documents=[Document(**d) for d in data.get("documents", [])],
            findings=[Finding(**f) for f in data.get("findings", [])],
            entities=[Entity(**e) for e in data.get("entities", [])],
            events=[Event(**e) for e in data.get("events", [])],
        )
