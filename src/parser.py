"""Document parser layer: Excel and Word extraction."""

from __future__ import annotations

import logging
from pathlib import Path

from openpyxl import load_workbook
from openpyxl.cell.cell import MergedCell
from docx import Document

logger = logging.getLogger(__name__)


def _table_to_markdown(headers: list[str], rows: list[list[str]]) -> str:
    """Convert table data to markdown format."""
    if not headers and not rows:
        return ""
    if not headers:
        headers = [f"Col{i}" for i in range(len(rows[0]))] if rows else []

    lines = ["| " + " | ".join(headers) + " |"]
    lines.append("| " + " | ".join(["---"] * len(headers)) + " |")
    for row in rows:
        padded = row + [""] * (len(headers) - len(row))
        lines.append("| " + " | ".join(padded[: len(headers)]) + " |")
    return "\n".join(lines)


def _resolve_merged_cells(ws) -> dict[tuple[int, int], str]:
    """Build a map from merged cell positions to their displayed value.

    Returns dict keyed by (row, col) 1-indexed, mapping to the top-left
    cell's value for merged regions, or the cell's own value otherwise.
    """
    merged_map: dict[tuple[int, int], str] = {}
    for merge_range in ws.merged_cells.ranges:
        min_row, min_col = merge_range.min_row, merge_range.min_col
        value = ws.cell(min_row, min_col).value
        value_str = str(value) if value is not None else ""
        for row in range(min_row, merge_range.max_row + 1):
            for col in range(min_col, merge_range.max_col + 1):
                merged_map[(row, col)] = value_str
    return merged_map


def parse_excel(path: Path) -> str:
    """Extract text content from an Excel workbook.

    Reads all sheets, converts tables to markdown-style text
    suitable for LLM consumption.
    """
    wb = load_workbook(path, data_only=True)
    sections: list[str] = []

    for sheet_name in wb.sheetnames:
        ws = wb[sheet_name]
        merged_map = _resolve_merged_cells(ws)

        rows: list[list[str]] = []
        for row in ws.iter_rows():
            cells = []
            for cell in row:
                key = (cell.row, cell.column)
                if key in merged_map:
                    val = merged_map[key]
                elif cell.value is not None:
                    val = str(cell.value)
                else:
                    val = ""
                cells.append(val)
            rows.append(cells)

        if not rows:
            continue

        # Trim trailing empty rows
        while rows and all(c == "" for c in rows[-1]):
            rows.pop()

        if not rows:
            continue

        # First row as headers, rest as data
        headers = rows[0]
        data = rows[1:] if len(rows) > 1 else []

        md = _table_to_markdown(headers, data)
        sections.append(f"## Sheet: {sheet_name}\n\n{md}")

    wb.close()

    if not sections:
        logger.warning("No content extracted from %s", path)
        return f"[Empty document: {path.name}]"

    return "\n\n".join(sections)


def parse_word(path: Path) -> str:
    """Extract text and table content from a Word document.

    Preserves table structure as markdown-style tables.
    """
    doc = Document(path)
    parts: list[str] = []

    # Collect table elements to skip them in paragraph iteration
    table_elements = {t._tbl for t in doc.tables}

    for para in doc.paragraphs:
        text = para.text.strip()
        if text:
            parts.append(text)

    for table in doc.tables:
        headers = [cell.text.strip() for cell in table.rows[0].cells]
        data = []
        for row in table.rows[1:]:
            data.append([cell.text.strip() for cell in row.cells])
        md = _table_to_markdown(headers, data)
        parts.append(md)

    if not parts:
        logger.warning("No content extracted from %s", path)
        return f"[Empty document: {path.name}]"

    return "\n\n".join(parts)


def parse_document(path: Path) -> str:
    """Dispatch to the correct parser based on file extension."""
    suffix = path.suffix.lower()
    if suffix in (".xlsx", ".xls"):
        return parse_excel(path)
    elif suffix in (".docx", ".doc"):
        return parse_word(path)
    else:
        raise ValueError(f"Unsupported document format: {suffix}")
