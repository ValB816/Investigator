"""Smoke tests covering the core agent workflow end to end."""

import os
from pathlib import Path

import pytest

from investigator.agent import Agent
from investigator.i18n import t
from investigator.llm import OfflineLLM, get_llm
from investigator.report import build_report
from investigator.search import SearchIndex
from investigator.store import Store


@pytest.fixture()
def agent(tmp_path):
    # Force offline LLM so tests never hit the network.
    os.environ["INVESTIGATOR_LLM"] = "offline"
    return Agent(store=Store(str(tmp_path / ".investigator")))


@pytest.fixture()
def samples():
    return str(Path(__file__).resolve().parents[1] / "examples" / "sample_case")


def test_new_case_and_active(agent):
    case = agent.new_case("Operation X", language="es")
    assert case.language == "es"
    assert agent.active_case().id == case.id


def test_ingest_all_formats(agent, samples):
    case = agent.new_case("Case", language="en")
    count, skipped = agent.ingest(case, samples)
    # txt, csv, json -> at least 3 ingested
    assert count >= 3
    kinds = {d.kind for d in case.documents}
    assert {"text", "csv", "json"}.issubset(kinds)


def test_search_finds_relevant_doc(agent, samples):
    case = agent.new_case("Case", language="en")
    agent.ingest(case, samples)
    hits = agent.search(case, "wire transfer Banca Rossi", top_k=5)
    assert hits
    assert hits[0].score > 0


def test_ask_offline_is_grounded(agent, samples):
    case = agent.new_case("Case", language="it")
    agent.ingest(case, samples)
    answer, hits = agent.ask(case, "transfer", top_k=3)
    assert isinstance(answer, str) and answer
    assert hits


def test_entity_mention_count(agent, samples):
    case = agent.new_case("Case", language="en")
    agent.ingest(case, samples)
    ent = agent.add_entity(case, "Maria Gomez", kind="person")
    assert ent.mentions >= 1


def test_report_contains_sections(agent, samples):
    case = agent.new_case("Case", language="es")
    agent.ingest(case, samples)
    agent.add_finding(case, "Acceso no autorizado detectado", importance="high")
    agent.add_event(case, "2024-03-01", "Login sospechoso desde Milan")
    report = build_report(case)
    assert t("report_findings", "es") in report
    assert "Acceso no autorizado" in report


def test_i18n_fallback():
    # Unknown language falls back to English template.
    assert t("no_results", "de") == t("no_results", "en")


def test_get_llm_offline_by_default(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.setenv("INVESTIGATOR_LLM", "offline")
    assert isinstance(get_llm(), OfflineLLM)
