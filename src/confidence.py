"""Hybrid confidence scoring: structural checks + LLM self-reported."""

from __future__ import annotations

from src.models import AccessPath, ConfidenceLevel


def structural_checks(path: AccessPath) -> list[str]:
    """Run structural heuristics on an extracted path.

    Returns list of flagged issues (empty = passes all checks).
    """
    flags = []

    # Missing required fields
    if not path.source_ip:
        flags.append("missing_source_ip")
    if not path.target_address.start or not path.target_address.end:
        flags.append("missing_address_range")
    if not path.allowed_transactions:
        flags.append("missing_transaction_types")

    # Address range sanity
    try:
        start = int(path.target_address.start.replace("_", ""), 16)
        end = int(path.target_address.end.replace("_", ""), 16)
        if start > end:
            flags.append("address_range_inverted")
    except ValueError:
        flags.append("invalid_address_format")

    # Empty constraints (not necessarily wrong, but worth flagging)
    if not path.constraints:
        flags.append("no_constraints")

    return flags


def assess_confidence(path: AccessPath) -> ConfidenceLevel:
    """Hybrid confidence assessment combining structural checks + LLM score."""
    flags = structural_checks(path)

    # Structural flags lower effective confidence
    effective_confidence = path.confidence - (len(flags) * 0.15)

    if effective_confidence >= 0.8 and not flags:
        return ConfidenceLevel.HIGH
    elif effective_confidence >= 0.6 or len(flags) <= 1:
        return ConfidenceLevel.MEDIUM
    else:
        return ConfidenceLevel.LOW
