"""Command-line interface for the investigation agent.

Run `investigator --help` for usage. All user-facing text is localized to the
active case's language (en/es/it).
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Optional

from . import __version__
from .agent import Agent
from .i18n import LANGUAGE_NAMES, SUPPORTED, t
from .models import Case
from .report import build_report
from .store import Store


def _get_active_or_exit(agent: Agent) -> Case:
    case = agent.active_case()
    if case is None:
        # Default to English for this error; no case means no language yet.
        print(t("no_case", "en"))
        sys.exit(1)
    return case


# ---- command handlers --------------------------------------------------
def cmd_new(agent: Agent, args: argparse.Namespace) -> None:
    case = agent.new_case(name=args.name, language=args.lang)
    print(t("case_created", case.language, name=case.name, id=case.id))


def cmd_cases(agent: Agent, args: argparse.Namespace) -> None:
    cases = agent.store.list_cases()
    active = agent.store.get_active_id()
    if not cases:
        print(t("no_case", "en"))
        return
    for c in cases:
        marker = "*" if c.id == active else " "
        print(f"{marker} {c.id}  [{c.language}]  {c.name}  "
              f"(docs={len(c.documents)}, findings={len(c.findings)})")


def cmd_use(agent: Agent, args: argparse.Namespace) -> None:
    case = agent.store.load(args.case_id)
    if case is None:
        print(t("no_case", "en"))
        sys.exit(1)
    agent.store.set_active(case.id)
    print(f"-> {case.id}  {case.name}")


def cmd_ingest(agent: Agent, args: argparse.Namespace) -> None:
    case = _get_active_or_exit(agent)
    count, skipped = agent.ingest(case, args.path)
    print(t("ingested", case.language, count=count))
    for s in skipped:
        print("  " + t("ingest_skipped", case.language, path=s))


def cmd_search(agent: Agent, args: argparse.Namespace) -> None:
    case = _get_active_or_exit(agent)
    if not case.documents:
        print(t("no_documents", case.language))
        return
    hits = agent.search(case, args.query, top_k=args.top)
    print(t("search_results", case.language, query=args.query))
    if not hits:
        print("  " + t("no_results", case.language))
        return
    for i, h in enumerate(hits, 1):
        print(f"  {i}. [{h.score}] {h.document.title}")
        print(f"     {h.snippet}")


def cmd_ask(agent: Agent, args: argparse.Namespace) -> None:
    case = _get_active_or_exit(agent)
    if not case.documents:
        print(t("no_documents", case.language))
        return
    answer, hits = agent.ask(case, args.question, top_k=args.top)
    print(f"[{agent.llm.name}] {t('answer_label', case.language)}:\n")
    print(answer)
    if hits:
        print(f"\n{t('sources_label', case.language)}:")
        for i, h in enumerate(hits, 1):
            print(f"  [{i}] {h.document.title} — {h.document.source}")


def cmd_finding(agent: Agent, args: argparse.Namespace) -> None:
    case = _get_active_or_exit(agent)
    tags = [tag.strip() for tag in (args.tags or "").split(",") if tag.strip()]
    finding = agent.add_finding(case, text=args.text, importance=args.importance, tags=tags)
    print(t("finding_added", case.language, id=finding.id))


def cmd_entity(agent: Agent, args: argparse.Namespace) -> None:
    case = _get_active_or_exit(agent)
    entity = agent.add_entity(case, name=args.name, kind=args.kind, notes=args.notes or "")
    print(t("entity_added", case.language, name=entity.name, id=entity.id))


def cmd_event(agent: Agent, args: argparse.Namespace) -> None:
    case = _get_active_or_exit(agent)
    event = agent.add_event(case, when=args.when, description=args.description)
    print(t("event_added", case.language, id=event.id))


def cmd_status(agent: Agent, args: argparse.Namespace) -> None:
    case = _get_active_or_exit(agent)
    lang = case.language
    print(f"{t('status_title', lang)}: {case.name} [{lang}]  ({case.id})")
    print(f"  {t('report_documents', lang)}: {len(case.documents)}")
    print(f"  {t('report_findings', lang)}: {len(case.findings)}")
    print(f"  {t('report_entities', lang)}: {len(case.entities)}")
    print(f"  {t('report_timeline', lang)}: {len(case.events)}")


def cmd_report(agent: Agent, args: argparse.Namespace) -> None:
    case = _get_active_or_exit(agent)
    content = build_report(case)
    out = Path(args.output) if args.output else Path(f"report_{case.id}.md")
    out.write_text(content, encoding="utf-8")
    print(t("report_written", case.language, path=str(out)))


# ---- parser ------------------------------------------------------------
def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="investigator",
        description="A trilingual (EN/ES/IT) CLI investigation assistant agent.",
    )
    p.add_argument("--version", action="version", version=f"investigator {__version__}")
    p.add_argument("--home", help="Storage directory (default: .investigator or $INVESTIGATOR_HOME)")
    sub = p.add_subparsers(dest="command", required=True)

    sp = sub.add_parser("new", help="Create a new case and make it active")
    sp.add_argument("name")
    sp.add_argument("--lang", choices=SUPPORTED, default="en",
                    help=f"Case language: {', '.join(f'{k}={v}' for k, v in LANGUAGE_NAMES.items())}")
    sp.set_defaults(func=cmd_new)

    sp = sub.add_parser("cases", help="List all cases")
    sp.set_defaults(func=cmd_cases)

    sp = sub.add_parser("use", help="Switch the active case")
    sp.add_argument("case_id")
    sp.set_defaults(func=cmd_use)

    sp = sub.add_parser("ingest", help="Ingest a file or directory of evidence")
    sp.add_argument("path")
    sp.set_defaults(func=cmd_ingest)

    sp = sub.add_parser("search", help="Keyword search across ingested evidence")
    sp.add_argument("query")
    sp.add_argument("--top", type=int, default=5)
    sp.set_defaults(func=cmd_search)

    sp = sub.add_parser("ask", help="Ask the agent a question about the evidence")
    sp.add_argument("question")
    sp.add_argument("--top", type=int, default=5)
    sp.set_defaults(func=cmd_ask)

    sp = sub.add_parser("finding", help="Record a finding")
    sp.add_argument("text")
    sp.add_argument("--importance", choices=["low", "medium", "high"], default="medium")
    sp.add_argument("--tags", help="Comma-separated tags")
    sp.set_defaults(func=cmd_finding)

    sp = sub.add_parser("entity", help="Add an entity of interest")
    sp.add_argument("name")
    sp.add_argument("--kind", choices=["person", "org", "place", "account", "other"], default="person")
    sp.add_argument("--notes")
    sp.set_defaults(func=cmd_entity)

    sp = sub.add_parser("event", help="Add an event to the timeline")
    sp.add_argument("when", help="Date/time (free-form or ISO, e.g. 2024-03-01)")
    sp.add_argument("description")
    sp.set_defaults(func=cmd_event)

    sp = sub.add_parser("status", help="Show a summary of the active case")
    sp.set_defaults(func=cmd_status)

    sp = sub.add_parser("report", help="Write a Markdown report for the active case")
    sp.add_argument("--output", "-o", help="Output path (default: report_<case_id>.md)")
    sp.set_defaults(func=cmd_report)

    return p


def main(argv: Optional[list] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    store = Store(args.home) if getattr(args, "home", None) else Store()
    agent = Agent(store=store)
    args.func(agent, args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
