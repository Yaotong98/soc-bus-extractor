"""Document parser layer: Excel and Word extraction."""

from __future__ import annotations

import logging
from pathlib import Path

logger = logging.getLogger(__name__)


def parse_excel(path: Path) -> str:
    """Extract text content from an Excel workbook.

    Reads all sheets, converts tables to text representation
    suitable for LLM consumption.
    """
    raise NotImplementedError("Phase 1 implementation pending")


def parse_word(path: Path) -> str:
    """Extract text and table content from a Word document.

    Preserves table structure as markdown-style tables.
    """
    raise NotImplementedError("Phase 1 implementation pending")


def parse_document(path: Path) -> str:
    """Dispatch to the correct parser based on file extension."""
    suffix = path.suffix.lower()
    if suffix in (".xlsx", ".xls"):
        return parse_excel(path)
    elif suffix in (".docx", ".doc"):
        return parse_word(path)
    else:
        raise ValueError(f"Unsupported document format: {suffix}")
