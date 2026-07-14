"""Certificate JSON loading, validation and writing."""

from __future__ import annotations

from datetime import datetime
import hashlib
import json
from pathlib import Path
from typing import Any, Mapping

from jsonschema import Draft202012Validator, FormatChecker
from jsonschema.exceptions import ValidationError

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


def _error_path(error: ValidationError) -> str:
    if not error.path:
        return "certificate"
    return "certificate." + ".".join(str(part) for part in error.path)


def _format_schema_error(error: ValidationError) -> str:
    return f"{_error_path(error)}: {error.message}"


def _validate_created_utc(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    if "T" not in value:
        return f"certificate.created_utc: {value!r} is not a 'date-time'"
    normalized = value[:-1] + "+00:00" if value.endswith("Z") else value
    try:
        parsed = datetime.fromisoformat(normalized)
    except ValueError:
        return f"certificate.created_utc: {value!r} is not a 'date-time'"
    if parsed.tzinfo is None:
        return f"certificate.created_utc: {value!r} is not a 'date-time'"
    return None


def validate_certificate(certificate: Mapping[str, Any]) -> list[str]:
    schema = load_schema()

    if not isinstance(certificate, Mapping):
        return ["certificate: must be an object"]

    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    errors = [_format_schema_error(error) for error in sorted(validator.iter_errors(certificate), key=str)]

    created_utc_error = _validate_created_utc(certificate.get("created_utc"))
    if created_utc_error:
        errors.append(created_utc_error)

    limitations = certificate.get("limitations")
    if isinstance(limitations, list) and not limitations:
        errors.append("limitations: must be a non-empty list")

    decision = certificate.get("decision")
    normalized = certificate.get("normalized_fields")
    if isinstance(decision, Mapping) and isinstance(normalized, Mapping):
        status = decision.get("status")
        normalized_status = normalized.get("claim_decision_status")
        if normalized_status is not None and normalized_status != status:
            errors.append("certificate.normalized_fields.claim_decision_status: must match certificate.decision.status")
        triggered = normalized.get("visual_claim_triggered")
        if triggered is False and status != "not_triggered":
            errors.append("certificate.normalized_fields.visual_claim_triggered: false requires decision.status 'not_triggered'")
        if status == "not_triggered" and triggered is not False:
            errors.append("certificate.decision.status: 'not_triggered' requires visual_claim_triggered false")
        unsupported_flag = normalized.get("unsupported_screen_flag")
        if isinstance(unsupported_flag, bool) and unsupported_flag != (status == "unsupported"):
            errors.append("certificate.normalized_fields.unsupported_screen_flag: must match decision.status")

    scores = certificate.get("scores")
    if isinstance(scores, Mapping) and isinstance(normalized, Mapping):
        recall_block = scores.get("recall")
        local_loss = normalized.get("local_recall_loss")
        if isinstance(recall_block, Mapping):
            recall = recall_block.get("value")
            if isinstance(recall, (int, float)) and isinstance(local_loss, (int, float)):
                if abs((1.0 - float(recall)) - float(local_loss)) > 2e-6:
                    errors.append("certificate.normalized_fields.local_recall_loss: must equal 1 - scores.recall.value")

    specification = certificate.get("specification")
    if isinstance(specification, Mapping):
        rule = specification.get("rule")
        specification_id = specification.get("specification_id")
        if isinstance(rule, Mapping) and isinstance(specification_id, str):
            payload = json.dumps(rule, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
            expected_id = "sha256:" + hashlib.sha256(payload).hexdigest()
            if specification_id != expected_id:
                errors.append("certificate.specification.specification_id: does not match the canonical rule hash")

    return errors
