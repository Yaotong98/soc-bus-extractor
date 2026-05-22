"""CSV export for human review and feedback import."""

from __future__ import annotations

import csv
import logging
from io import StringIO
from pathlib import Path

from src.models import ExtractionResult

logger = logging.getLogger(__name__)

CSV_COLUMNS = [
    "path_id",
    "source_ip",
    "target_start",
    "target_end",
    "protocol",
    "allowed_transactions",
    "constraints",
    "confidence",
    "source_document",
    "status",
    "corrected_fields",
]


def export_for_review(result: ExtractionResult, output_path: Path) -> int:
    """Export low-confidence paths to CSV for human review.

    Returns count of exported rows.
    """
    rows = []
    for i, path in enumerate(result.low_confidence_paths):
        rows.append(
            {
                "path_id": f"P{i+1:04d}",
                "source_ip": path.source_ip,
                "target_start": path.target_address.start,
                "target_end": path.target_address.end,
                "protocol": path.protocol.value,
                "allowed_transactions": ",".join(
                    t.value for t in path.allowed_transactions
                ),
                "constraints": "; ".join(path.constraints),
                "confidence": f"{path.confidence:.2f}",
                "source_document": path.source_document,
                "status": "pending",
                "corrected_fields": "",
            }
        )

    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_COLUMNS)
        writer.writeheader()
        writer.writerows(rows)

    logger.info("Exported %d paths for review to %s", len(rows), output_path)
    return len(rows)
