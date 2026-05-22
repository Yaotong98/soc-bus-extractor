"""Tests for document parsers."""

import tempfile
from pathlib import Path

from openpyxl import Workbook
from docx import Document

from src.parser import parse_excel, parse_word, parse_document


def _make_excel(path: Path):
    wb = Workbook()
    ws = wb.active
    ws.title = "BusMap"
    ws.append(["Source IP", "Target Start", "Target End", "Protocol"])
    ws.append(["CPU_A", "0x0001_0000", "0x0001_FFFF", "AXI"])
    ws.append(["GPU_B", "0x0002_0000", "0x0002_FFFF", "AHB"])
    wb.save(path)
    wb.close()


def _make_excel_with_merged(path: Path):
    wb = Workbook()
    ws = wb.active
    ws.title = "Subsys"
    ws.append(["Subsystem", "Master", "Slave"])
    ws.merge_cells("A2:A3")
    ws["A2"] = "Subsys_A"
    ws["B2"] = "CPU"
    ws["B3"] = "DMA"
    ws["C2"] = "SRAM"
    ws["C3"] = "SRAM"
    wb.save(path)
    wb.close()


def _make_word(path: Path):
    doc = Document()
    doc.add_heading("Bus Access Map", level=1)
    doc.add_paragraph("The CPU can access the following peripherals:")
    table = doc.add_table(rows=3, cols=3)
    table.rows[0].cells[0].text = "Master"
    table.rows[0].cells[1].text = "Slave"
    table.rows[0].cells[2].text = "Protocol"
    table.rows[1].cells[0].text = "CPU_A"
    table.rows[1].cells[1].text = "UART"
    table.rows[1].cells[2].text = "APB"
    table.rows[2].cells[0].text = "CPU_A"
    table.rows[2].cells[1].text = "SPI"
    table.rows[2].cells[2].text = "APB"
    doc.save(path)


def test_parse_excel_basic():
    with tempfile.TemporaryDirectory() as tmpdir:
        path = Path(tmpdir) / "test.xlsx"
        _make_excel(path)
        text = parse_excel(path)
        assert "BusMap" in text
        assert "CPU_A" in text
        assert "AXI" in text
        assert "0x0001_0000" in text


def test_parse_excel_merged_cells():
    with tempfile.TemporaryDirectory() as tmpdir:
        path = Path(tmpdir) / "merged.xlsx"
        _make_excel_with_merged(path)
        text = parse_excel(path)
        assert "Subsys_A" in text
        assert "CPU" in text
        assert "DMA" in text


def test_parse_excel_empty():
    with tempfile.TemporaryDirectory() as tmpdir:
        path = Path(tmpdir) / "empty.xlsx"
        wb = Workbook()
        wb.save(path)
        text = parse_excel(path)
        assert "Empty" in text


def test_parse_word_basic():
    with tempfile.TemporaryDirectory() as tmpdir:
        path = Path(tmpdir) / "test.docx"
        _make_word(path)
        text = parse_word(path)
        assert "Bus Access Map" in text
        assert "CPU_A" in text
        assert "UART" in text
        assert "APB" in text
        # Check markdown table format
        assert "| Master" in text


def test_parse_word_empty():
    with tempfile.TemporaryDirectory() as tmpdir:
        path = Path(tmpdir) / "empty.docx"
        doc = Document()
        doc.save(path)
        text = parse_word(path)
        assert "Empty" in text


def test_parse_document_dispatch():
    with tempfile.TemporaryDirectory() as tmpdir:
        xlsx_path = Path(tmpdir) / "test.xlsx"
        _make_excel(xlsx_path)
        text = parse_document(xlsx_path)
        assert "CPU_A" in text

        docx_path = Path(tmpdir) / "test.docx"
        _make_word(docx_path)
        text = parse_document(docx_path)
        assert "CPU_A" in text


def test_parse_document_unsupported():
    with tempfile.TemporaryDirectory() as tmpdir:
        path = Path(tmpdir) / "test.csv"
        try:
            parse_document(path)
            assert False, "Should have raised ValueError"
        except ValueError as e:
            assert "Unsupported" in str(e)
