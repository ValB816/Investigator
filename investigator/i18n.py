"""Trilingual (English / Spanish / Italian) message catalog.

Usage:
    from .i18n import t
    print(t("case_created", "es", name="Operation X"))

Languages: "en", "es", "it". Falls back to English if a key or language is
missing.
"""

from __future__ import annotations

from typing import Dict

SUPPORTED = ("en", "es", "it")

LANGUAGE_NAMES: Dict[str, str] = {
    "en": "English",
    "es": "Español",
    "it": "Italiano",
}

# key -> { lang -> template }
_CATALOG: Dict[str, Dict[str, str]] = {
    "case_created": {
        "en": "Case '{name}' created (id: {id}).",
        "es": "Caso '{name}' creado (id: {id}).",
        "it": "Caso '{name}' creato (id: {id}).",
    },
    "no_case": {
        "en": "No case found. Create one with: investigator new \"<name>\"",
        "es": "No se encontró ningún caso. Cree uno con: investigator new \"<nombre>\"",
        "it": "Nessun caso trovato. Creane uno con: investigator new \"<nome>\"",
    },
    "ingested": {
        "en": "Ingested {count} document(s).",
        "es": "Se ingirieron {count} documento(s).",
        "it": "Acquisiti {count} documento/i.",
    },
    "ingest_skipped": {
        "en": "Skipped (unsupported or unreadable): {path}",
        "es": "Omitido (no compatible o ilegible): {path}",
        "it": "Saltato (non supportato o illeggibile): {path}",
    },
    "no_documents": {
        "en": "No documents ingested yet. Use: investigator ingest <path>",
        "es": "Aún no hay documentos. Use: investigator ingest <ruta>",
        "it": "Nessun documento acquisito. Usa: investigator ingest <percorso>",
    },
    "search_results": {
        "en": "Search results for '{query}':",
        "es": "Resultados de búsqueda para '{query}':",
        "it": "Risultati della ricerca per '{query}':",
    },
    "no_results": {
        "en": "No results found.",
        "es": "No se encontraron resultados.",
        "it": "Nessun risultato trovato.",
    },
    "finding_added": {
        "en": "Finding added (id: {id}).",
        "es": "Hallazgo agregado (id: {id}).",
        "it": "Risultanza aggiunta (id: {id}).",
    },
    "entity_added": {
        "en": "Entity '{name}' added (id: {id}).",
        "es": "Entidad '{name}' agregada (id: {id}).",
        "it": "Entità '{name}' aggiunta (id: {id}).",
    },
    "event_added": {
        "en": "Event added to timeline (id: {id}).",
        "es": "Evento agregado a la línea de tiempo (id: {id}).",
        "it": "Evento aggiunto alla cronologia (id: {id}).",
    },
    "report_written": {
        "en": "Report written to: {path}",
        "es": "Informe escrito en: {path}",
        "it": "Rapporto scritto in: {path}",
    },
    "answer_label": {
        "en": "Answer",
        "es": "Respuesta",
        "it": "Risposta",
    },
    "sources_label": {
        "en": "Sources",
        "es": "Fuentes",
        "it": "Fonti",
    },
    "status_title": {
        "en": "Case status",
        "es": "Estado del caso",
        "it": "Stato del caso",
    },
    # Report section headings
    "report_title": {
        "en": "Investigation Report",
        "es": "Informe de Investigación",
        "it": "Rapporto di Indagine",
    },
    "report_overview": {
        "en": "Overview",
        "es": "Resumen",
        "it": "Panoramica",
    },
    "report_documents": {
        "en": "Evidence / Documents",
        "es": "Evidencia / Documentos",
        "it": "Prove / Documenti",
    },
    "report_findings": {
        "en": "Findings",
        "es": "Hallazgos",
        "it": "Risultanze",
    },
    "report_entities": {
        "en": "Entities",
        "es": "Entidades",
        "it": "Entità",
    },
    "report_timeline": {
        "en": "Timeline",
        "es": "Línea de Tiempo",
        "it": "Cronologia",
    },
    "report_generated": {
        "en": "Generated on {date}",
        "es": "Generado el {date}",
        "it": "Generato il {date}",
    },
    "none_yet": {
        "en": "(none yet)",
        "es": "(ninguno aún)",
        "it": "(nessuno ancora)",
    },
}


def t(key: str, lang: str = "en", **kwargs) -> str:
    """Translate a message key into the given language, formatting kwargs."""
    lang = lang if lang in SUPPORTED else "en"
    entry = _CATALOG.get(key)
    if not entry:
        return key
    template = entry.get(lang) or entry.get("en") or key
    try:
        return template.format(**kwargs)
    except (KeyError, IndexError):
        return template
