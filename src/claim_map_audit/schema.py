"""Access to the packaged certificate schema."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


SCHEMA_FILENAME = "semantic_fidelity_certificate.schema.json"


def schema_path() -> Path:
    path = Path(__file__).resolve().parent / "data" / SCHEMA_FILENAME
    if not path.exists():
        raise FileNotFoundError(f"certificate schema not found: {path}")
    return path


def load_schema() -> dict[str, Any]:
    with schema_path().open("r", encoding="utf-8") as handle:
        return json.load(handle)
