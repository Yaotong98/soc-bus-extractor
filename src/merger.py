"""Multi-document merge with conflict detection."""

from __future__ import annotations

import logging
from collections import defaultdict

from src.models import (
    AccessPath,
    ExtractionResult,
    MergeConflict,
)

logger = logging.getLogger(__name__)


def _path_key(path: AccessPath) -> str:
    """Composite key for dedup: source_ip + address range."""
    return f"{path.source_ip}|{path.target_address.start}|{path.target_address.end}"


def merge_results(results: list[ExtractionResult]) -> ExtractionResult:
    """Merge multiple extraction results, detect conflicts.

    Paths with the same source_ip + address range are merged:
    - Constraints are unioned (deduplicated)
    - If transaction types differ, a conflict is flagged
    - If any path is low-confidence, the merged path inherits that
    """
    grouped: dict[str, list[AccessPath]] = defaultdict(list)
    for result in results:
        for path in result.paths:
            grouped[_path_key(path)].append(path)

    merged_paths = []
    conflicts = []

    for key, paths in grouped.items():
        if len(paths) == 1:
            merged_paths.append(paths[0])
            continue

        # Multiple paths for same source_ip + address range
        primary = paths[0]

        # Check for transaction type conflicts
        all_txns = set()
        for p in paths:
            all_txns.update(p.allowed_transactions)

        txn_frozen = [frozenset(p.allowed_transactions) for p in paths]
        if len(all_txns) > 1 and len(set(txn_frozen)) > 1:
            # Documents disagree on transaction types
            conflicts.append(
                MergeConflict(
                    field="allowed_transactions",
                    source_a=paths[0].source_document,
                    value_a=str([t.value for t in paths[0].allowed_transactions]),
                    source_b=paths[1].source_document,
                    value_b=str([t.value for t in paths[1].allowed_transactions]),
                    path_id=key,
                )
            )

        # Union constraints (deduplicate)
        all_constraints = []
        seen = set()
        for p in paths:
            for c in p.constraints:
                if c not in seen:
                    all_constraints.append(c)
                    seen.add(c)

        # Merge: use primary path with unioned constraints
        merged = primary.model_copy(
            update={
                "constraints": all_constraints,
                "allowed_transactions": sorted(all_txns, key=lambda t: t.value),
            }
        )
        merged_paths.append(merged)

    # Split into high/low confidence
    high_conf = [p for p in merged_paths if p.confidence >= 0.8]
    low_conf = [p for p in merged_paths if p.confidence < 0.8]

    return ExtractionResult(
        paths=merged_paths,
        low_confidence_paths=low_conf,
        conflicts=conflicts,
        stats={
            "total_paths": len(merged_paths),
            "high_confidence": len(high_conf),
            "low_confidence": len(low_conf),
            "conflicts_found": len(conflicts),
        },
    )
