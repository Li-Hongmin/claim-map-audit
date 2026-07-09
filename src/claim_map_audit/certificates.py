"""Certificate JSON loading, validation and writing."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Iterable, Mapping

from .schema import load_schema


def load_certificate(path: Path | str) -> dict[str, Any]:
    certificate_path = Path(path)
    try:
        with certificate_path.open("r", encoding="utf-8") as handle:
            loaded = json.load(handle)
    except json.JSONDecodeError as exc:
        raise ValueError(f"malformed certificate JSON: {certificate_path}") from exc
    if not isinstance(loaded, dict):
        raise ValueError(f"certificate must be a JSON object: {certificate_path}")
    return loaded


def write_certificate(certificate: Mapping[str, Any], path: Path | str) -> None:
    certificate_path = Path(path)
    certificate_path.parent.mkdir(parents=True, exist_ok=True)
    certificate_path.write_text(
        json.dumps(certificate, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def _require_keys(data: Mapping[str, Any], keys: Iterable[str], context: str) -> list[str]:
    return [f"{context}: missing required key '{key}'" for key in keys if key not in data]


def _score_errors(scores: Any, required_scores: list[str]) -> list[str]:
    if not isinstance(scores, dict):
        return ["scores: must be an object"]

    errors = _require_keys(scores, required_scores, "scores")
    for name, block in scores.items():
        if not isinstance(block, dict):
            errors.append(f"scores.{name}: score block must be an object")
            continue
        errors.extend(_require_keys(block, ("value", "metric", "interpretation"), f"scores.{name}"))
    return errors


def validate_certificate(certificate: Mapping[str, Any]) -> list[str]:
    schema = load_schema()
    errors: list[str] = []

    if not isinstance(certificate, Mapping):
        return ["certificate: must be an object"]

    errors.extend(_require_keys(certificate, schema.get("required", []), "certificate"))

    expected_version = schema["properties"]["schema_version"]["const"]
    if certificate.get("schema_version") != expected_version:
        errors.append(f"unsupported schema_version '{certificate.get('schema_version')}'")

    allowed_claims = set(schema["properties"]["claim_family"]["enum"])
    if certificate.get("claim_family") not in allowed_claims:
        errors.append(f"invalid claim_family '{certificate.get('claim_family')}'")

    decision = certificate.get("decision", {})
    if not isinstance(decision, dict):
        errors.append("decision: must be an object")
    else:
        allowed_statuses = set(schema["properties"]["decision"]["properties"]["status"]["enum"])
        if decision.get("status") not in allowed_statuses:
            errors.append(f"invalid decision status '{decision.get('status')}'")
        errors.extend(_require_keys(decision, schema["properties"]["decision"]["required"], "decision"))

    errors.extend(_score_errors(certificate.get("scores", {}), schema["properties"]["scores"]["required"]))

    limitations = certificate.get("limitations")
    if not isinstance(limitations, list) or not limitations:
        errors.append("limitations: must be a non-empty list")

    return errors
