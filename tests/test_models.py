"""Tests for data models."""

from src.models import (
    AccessPath,
    AddressRange,
    ExtractionResult,
    MergeConflict,
    Protocol,
    TransactionType,
)


def test_access_path_creation():
    path = AccessPath(
        source_ip="CPU_A",
        target_address=AddressRange(start="0x0001_0000", end="0x0001_FFFF"),
        protocol=Protocol.AXI,
        allowed_transactions=[TransactionType.READ, TransactionType.WRITE],
        constraints=["低功耗模式下仅支持 read"],
        confidence=0.95,
        source_document="subsys_A_bus_map_v2.3.pdf",
    )
    assert path.source_ip == "CPU_A"
    assert path.protocol == Protocol.AXI
    assert len(path.allowed_transactions) == 2
    assert path.confidence == 0.95


def test_extraction_result_defaults():
    result = ExtractionResult()
    assert result.paths == []
    assert result.low_confidence_paths == []
    assert result.conflicts == []
    assert result.stats.total_paths == 0


def test_merge_conflict():
    conflict = MergeConflict(
        field="allowed_transactions",
        source_a="doc_a.xlsx",
        value_a="['read']",
        source_b="doc_b.xlsx",
        value_b="['write']",
        path_id="CPU_A|0x0001_0000|0x0001_FFFF",
    )
    assert conflict.field == "allowed_transactions"
    assert conflict.source_a != conflict.source_b
