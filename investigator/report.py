"""Generate a Markdown investigation report from a Case."""

from __future__ import annotations

from datetime import datetime
from typing import List

from .i18n import t
from .models import Case

_IMPORTANCE_ORDER = {"high": 0, "medium": 1, "low": 2}


def build_report(case: Case) -> str:
    lang = case.language
    lines: List[str] = []

    lines.append(f"# {t('report_title', lang)}: {case.name}")
    lines.append("")
    lines.append(f"*{t('report_generated', lang, date=datetime.now().strftime('%Y-%m-%d %H:%M'))}*")
    lines.append("")

    # Overview
    lines.append(f"## {t('report_overview', lang)}")
    lines.append("")
    lines.append(f"- **ID:** {case.id}")
    lines.append(f"- Documents: {len(case.documents)}")
    lines.append(f"- Findings: {len(case.findings)}")
    lines.append(f"- Entities: {len(case.entities)}")
    lines.append(f"- Events: {len(case.events)}")
    lines.append("")

    # Findings (sorted by importance)
    lines.append(f"## {t('report_findings', lang)}")
    lines.append("")
    if case.findings:
        for f in sorted(case.findings, key=lambda x: _IMPORTANCE_ORDER.get(x.importance, 1)):
            tags = f" _({', '.join(f.tags)})_" if f.tags else ""
            lines.append(f"- **[{f.importance.upper()}]** {f.text}{tags}")
    else:
        lines.append(t("none_yet", lang))
    lines.append("")

    # Timeline (sorted by the 'when' string)
    lines.append(f"## {t('report_timeline', lang)}")
    lines.append("")
    if case.events:
        for e in sorted(case.events, key=lambda x: x.when):
            lines.append(f"- **{e.when}** — {e.description}")
    else:
        lines.append(t("none_yet", lang))
    lines.append("")

    # Entities
    lines.append(f"## {t('report_entities', lang)}")
    lines.append("")
    if case.entities:
        for ent in sorted(case.entities, key=lambda x: x.mentions, reverse=True):
            note = f" — {ent.notes}" if ent.notes else ""
            lines.append(f"- **{ent.name}** ({ent.kind}), mentions: {ent.mentions}{note}")
    else:
        lines.append(t("none_yet", lang))
    lines.append("")

    # Documents
    lines.append(f"## {t('report_documents', lang)}")
    lines.append("")
    if case.documents:
        for d in case.documents:
            lines.append(f"- **{d.title}** ({d.kind}) — `{d.source}`")
    else:
        lines.append(t("none_yet", lang))
    lines.append("")

    return "\n".join(lines)
