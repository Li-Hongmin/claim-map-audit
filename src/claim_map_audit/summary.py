"""Decision summaries for certificate collections."""

from __future__ import annotations

from collections import Counter
from typing import Any, Iterable, Mapping


def decision_counts(certificates: Iterable[Mapping[str, Any]]) -> dict[str, int]:
    counts: Counter[str] = Counter()
    for certificate in certificates:
        decision = certificate.get("decision", {})
        status = decision.get("status") if isinstance(decision, Mapping) else None
        counts[str(status)] += 1
    return dict(sorted(counts.items()))


def summarize_certificates(certificates: Iterable[Mapping[str, Any]]) -> dict[str, Any]:
    certs = list(certificates)
    return {
        "total_certificates": len(certs),
        "decision_counts": decision_counts(certs),
        "claim_families": sorted({str(c.get("claim_family")) for c in certs}),
        "schema_versions": sorted({str(c.get("schema_version")) for c in certs}),
    }
