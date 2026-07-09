"""Certificate JSON loading, validation and writing."""

from __future__ import annotations

from datetime import datetime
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

    return errors
