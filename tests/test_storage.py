"""Tests for SQLite storage layer."""

import tempfile
from pathlib import Path

from src.models import (
    AccessPath,
    AddressRange,
    ExtractionResult,
    Protocol,
    TransactionType,
)
from src.storage import Storage


def _make_result() -> ExtractionResult:
    return ExtractionResult(
        paths=[
            AccessPath(
                source_ip="CPU_A",
                target_address=AddressRange(
                    start="0x0001_0000", end="0x0001_FFFF"
                ),
                protocol=Protocol.AXI,
                allowed_transactions=[TransactionType.READ, TransactionType.WRITE],
                constraints=["low power read-only"],
                confidence=0.95,
                source_document="test.xlsx",
            )
        ],
        stats={"total_paths": 1, "documents_processed": 1},
    )


def test_save_and_query():
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / "test.db"
        storage = Storage(db_path)

        result = _make_result()
        saved = storage.save_paths(result, "run_001")
        assert saved == 1

        paths = storage.query_paths()
        assert len(paths) == 1
        assert paths[0].source_ip == "CPU_A"

        storage.close()


def test_query_by_source_ip():
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / "test.db"
        storage = Storage(db_path)

        result = _make_result()
        storage.save_paths(result, "run_001")

        paths = storage.query_paths(source_ip="CPU_A")
        assert len(paths) == 1

        paths = storage.query_paths(source_ip="CPU_B")
        assert len(paths) == 0

        storage.close()
