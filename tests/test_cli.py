"""Tests for CLI entry point."""

import json
import tempfile
from pathlib import Path
from unittest.mock import patch, MagicMock

from openpyxl import Workbook
from docx import Document

from src.cli import main
from src.models import (
    AccessPath,
    AddressRange,
    ExtractionResult,
    Protocol,
    TransactionType,
)


def _make_test_excel(path: Path):
    wb = Workbook()
    ws = wb.active
    ws.title = "BusMap"
    ws.append(["Source IP", "Target Start", "Target End", "Protocol"])
    ws.append(["CPU_A", "0x0001_0000", "0x0001_FFFF", "AXI"])
    wb.save(path)
    wb.close()


def _make_test_docx(path: Path):
    doc = Document()
    doc.add_paragraph("CPU_A accesses UART at 0x0003_0000 via APB")
    doc.save(path)


def _make_protocol_spec(path: Path):
    path.write_text("AXI protocol: burst transfers, 64-bit data bus", encoding="utf-8")


def _mock_extract(*args, **kwargs):
    return ExtractionResult(
        paths=[
            AccessPath(
                source_ip="CPU_A",
                target_address=AddressRange(start="0x0001_0000", end="0x0001_FFFF"),
                protocol=Protocol.AXI,
                allowed_transactions=[TransactionType.READ, TransactionType.WRITE],
                constraints=["test constraint"],
                confidence=0.9,
                source_document="test.xlsx",
            )
        ],
        stats={"total_paths": 1, "documents_processed": 1},
    )


def test_cli_basic():
    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir = Path(tmpdir)
        xlsx = tmpdir / "test.xlsx"
        docx = tmpdir / "test.docx"
        spec = tmpdir / "spec.txt"
        output = tmpdir / "result.json"
        db = tmpdir / "test.db"

        _make_test_excel(xlsx)
        _make_test_docx(docx)
        _make_protocol_spec(spec)

        with patch("src.cli.extract_paths", side_effect=_mock_extract):
            main([str(xlsx), str(docx), "--protocol-spec", str(spec),
                  "--output", str(output), "--db", str(db)])

        assert output.exists()
        data = json.loads(output.read_text(encoding="utf-8"))
        assert len(data["paths"]) == 1
        assert data["paths"][0]["source_ip"] == "CPU_A"


def test_cli_review_csv():
    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir = Path(tmpdir)
        xlsx = tmpdir / "test.xlsx"
        spec = tmpdir / "spec.txt"
        output = tmpdir / "result.json"
        db = tmpdir / "test.db"
        csv_path = tmpdir / "review.csv"

        _make_test_excel(xlsx)
        _make_protocol_spec(spec)

        # Return a low-confidence path
        def low_conf_extract(*args, **kwargs):
            return ExtractionResult(
                paths=[
                    AccessPath(
                        source_ip="CPU_A",
                        target_address=AddressRange(start="0x0001_0000", end="0x0001_FFFF"),
                        protocol=Protocol.AXI,
                        allowed_transactions=[TransactionType.READ],
                        constraints=[],
                        confidence=0.5,
                        source_document="test.xlsx",
                    )
                ],
                stats={"total_paths": 1, "documents_processed": 1},
            )

        with patch("src.cli.extract_paths", side_effect=low_conf_extract):
            main([str(xlsx), "--protocol-spec", str(spec),
                  "--output", str(output), "--db", str(db),
                  "--review-csv", str(csv_path)])

        assert csv_path.exists()
        content = csv_path.read_text(encoding="utf-8")
        assert "CPU_A" in content
        assert "pending" in content


def test_cli_missing_file():
    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir = Path(tmpdir)
        spec = tmpdir / "spec.txt"
        _make_protocol_spec(spec)

        try:
            main(["nonexistent.xlsx", "--protocol-spec", str(spec)])
            assert False, "Should have exited"
        except SystemExit as e:
            assert e.code == 1


def test_cli_missing_spec():
    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir = Path(tmpdir)
        xlsx = tmpdir / "test.xlsx"
        _make_test_excel(xlsx)

        try:
            main([str(xlsx), "--protocol-spec", "nonexistent.txt"])
            assert False, "Should have exited"
        except SystemExit as e:
            assert e.code == 1
