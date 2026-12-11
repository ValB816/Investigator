# Investigator 🔍

A trilingual (**English / Español / Italiano**) command-line **investigation assistant agent**.

Ingest evidence of almost any kind, search it, ask the agent questions grounded in that evidence, track findings / entities / a timeline, and export a report — all from the terminal. It runs **offline out of the box** (no API key needed) and upgrades to a real LLM when you add one.

## Features

- **Ingest any evidence** — `.txt` / `.md` / `.log`, `.csv`, `.json`, and `.pdf`. Point it at a file or a whole folder.
- **Search** — accent- and case-insensitive TF-IDF ranking that works across EN/ES/IT text.
- **Ask the agent** — question answering grounded in your evidence, with cited sources.
- **Case tracking** — record findings (with importance + tags), entities of interest (with automatic mention counts), and a timeline of events.
- **Reports** — export a clean Markdown report, localized to the case language.
- **Multilingual** — every message, and the agent's answers, in English, Spanish, or Italian.
- **Pluggable LLM** — offline extractive mode by default; drop in OpenAI (or your own backend) when you want generated analysis.

## Install

```bash
cd investigator
pip install -e .
```

This installs the `investigator` command. (Only dependency: `pypdf`, for PDF ingestion.)

## Quick start

```bash
# 1. Create a case (choose the language: en | es | it)
investigator new "Project Nightingale" --lang en

# 2. Ingest evidence (a file or a whole directory)
investigator ingest examples/sample_case

# 3. Search
investigator search "wire transfer Banca Rossi"

# 4. Ask the agent a question
investigator ask "Who approved the suspicious transfer and from where?"

# 5. Track what you learn
investigator finding "Maria Gomez's account was used from Milan while she was in Madrid" --importance high --tags access,anomaly
investigator entity "Maria Gomez" --kind person --notes "On vacation in Madrid at time of login"
investigator event "2024-03-01T09:14" "Unauthorized login from Milan IP"

# 6. See the state of the case
investigator status

# 7. Export a report
investigator report -o nightingale.md
```

### Try it in Spanish or Italian

```bash
investigator new "Operación X" --lang es
investigator ingest examples/sample_case
investigator ask "¿Quién aprobó la transferencia sospechosa?"
```

```bash
investigator new "Operazione X" --lang it
investigator ingest examples/sample_case
investigator ask "Chi ha approvato il trasferimento sospetto?"
```

## Commands

| Command | Description |
|---|---|
| `new <name> [--lang en\|es\|it]` | Create a case and make it active |
| `cases` | List all cases (active marked with `*`) |
| `use <case_id>` | Switch the active case |
| `ingest <path>` | Ingest a file or directory of evidence |
| `search <query> [--top N]` | Keyword search across evidence |
| `ask <question> [--top N]` | Ask the agent, grounded in evidence |
| `finding <text> [--importance] [--tags]` | Record a finding |
| `entity <name> [--kind] [--notes]` | Add an entity of interest |
| `event <when> <description>` | Add a timeline event |
| `status` | Summary of the active case |
| `report [-o FILE]` | Export a Markdown report |

## Enabling a real LLM

By default the agent answers in **offline mode**: a grounded, extractive summary of the top evidence matches — no network, no key. To get full generated analysis:

```bash
pip install openai
export OPENAI_API_KEY=sk-...
# optional: export INVESTIGATOR_OPENAI_MODEL=gpt-4o-mini
investigator ask "Summarize the likely attack chain."
```

The backend is selected automatically. Force one with `INVESTIGATOR_LLM=offline` or `INVESTIGATOR_LLM=openai`.

### Add your own backend

Subclass `LLM` in `investigator/llm.py` and return it from `get_llm()`:

```python
class MyLLM(LLM):
    name = "mybackend"
    def answer(self, question, context, lang="en") -> str:
        ...
```

## Where data is stored

Cases are stored as JSON under `.investigator/` in the current directory (override with `--home` or `$INVESTIGATOR_HOME`). Everything is local and inspectable.

## Project layout

```
investigator/
├── investigator/
│   ├── cli.py        # command-line interface
│   ├── agent.py      # orchestration
│   ├── models.py     # Case, Document, Finding, Entity, Event
│   ├── store.py      # JSON persistence
│   ├── ingest.py     # file ingestion (txt/csv/json/pdf)
│   ├── search.py     # TF-IDF search
│   ├── llm.py        # pluggable LLM (offline + OpenAI)
│   ├── report.py     # Markdown report generation
│   └── i18n.py       # EN/ES/IT message catalog
├── examples/sample_case/   # sample evidence to try
└── tests/test_smoke.py
```

## Running tests

```bash
pip install -e ".[dev]"
pytest
```

## Notes & limitations

- Offline search is lexical (TF-IDF), not semantic. For semantic retrieval, plug in embeddings via a custom backend.
- Entity extraction is manual (you add entities); mention counting is automatic.
- This is a local analyst tool for legitimate investigations. Handle sensitive evidence according to your organization's policies.

## License

MIT
