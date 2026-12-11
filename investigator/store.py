"""Persistence for cases.

A case is stored as a single JSON file. By default everything lives under a
`.investigator/` directory in the current working directory, with the
"active" case tracked in `.investigator/active`.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import List, Optional

from .models import Case


class Store:
    def __init__(self, root: Optional[str] = None):
        self.root = Path(root or os.environ.get("INVESTIGATOR_HOME", ".investigator"))
        self.cases_dir = self.root / "cases"
        self.active_file = self.root / "active"

    def _ensure(self) -> None:
        self.cases_dir.mkdir(parents=True, exist_ok=True)

    def _case_path(self, case_id: str) -> Path:
        return self.cases_dir / f"{case_id}.json"

    # ---- active case ---------------------------------------------------
    def set_active(self, case_id: str) -> None:
        self._ensure()
        self.active_file.write_text(case_id, encoding="utf-8")

    def get_active_id(self) -> Optional[str]:
        if self.active_file.exists():
            cid = self.active_file.read_text(encoding="utf-8").strip()
            return cid or None
        return None

    def get_active(self) -> Optional[Case]:
        cid = self.get_active_id()
        if not cid:
            return None
        return self.load(cid)

    # ---- CRUD ----------------------------------------------------------
    def save(self, case: Case) -> None:
        self._ensure()
        path = self._case_path(case.id)
        path.write_text(
            json.dumps(case.to_dict(), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def load(self, case_id: str) -> Optional[Case]:
        path = self._case_path(case_id)
        if not path.exists():
            return None
        data = json.loads(path.read_text(encoding="utf-8"))
        return Case.from_dict(data)

    def list_cases(self) -> List[Case]:
        if not self.cases_dir.exists():
            return []
        cases = []
        for p in sorted(self.cases_dir.glob("*.json")):
            try:
                cases.append(Case.from_dict(json.loads(p.read_text(encoding="utf-8"))))
            except (json.JSONDecodeError, KeyError):
                continue
        return cases
