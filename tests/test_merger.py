"""Tests for multi-document merge with conflict detection."""

from src.merger import merge_results
from src.models import (
    AccessPath,
    AddressRange,
    ExtractionResult,
    Protocol,
    TransactionType,
)


def _make_path(**overrides) -> AccessPath:
    defaults = dict(
        source_ip="CPU_A",
        target_address=AddressRange(start="0x0001_0000", end="0x0001_FFFF"),
        protocol=Protocol.AXI,
        allowed_transactions=[TransactionType.READ, TransactionType.WRITE],
        constraints=[],
        confidence=0.9,
        source_document="test.xlsx",
    )
    defaults.update(overrides)
    return AccessPath(**defaults)


def test_merge_single_result():
    result = ExtractionResult(paths=[_make_path()])
    merged = merge_results([result])
    assert len(merged.paths) == 1
    assert merged.conflicts == []


def test_merge_identical_paths():
    path_a = _make_path(source_document="doc_a.xlsx")
    path_b = _make_path(source_document="doc_b.xlsx")
    merged = merge_results(
        [ExtractionResult(paths=[path_a]), ExtractionResult(paths=[path_b])]
    )
    # Same path from two docs → merged into one
    assert len(merged.paths) == 1
    assert merged.conflicts == []


def test_merge_different_paths():
    path_a = _make_path(
        source_ip="CPU_A",
        target_address=AddressRange(start="0x0001_0000", end="0x0001_FFFF"),
        source_document="doc_a.xlsx",
    )
    path_b = _make_path(
        source_ip="CPU_B",
        target_address=AddressRange(start="0x0002_0000", end="0x0002_FFFF"),
        source_document="doc_b.xlsx",
    )
    merged = merge_results(
        [ExtractionResult(paths=[path_a]), ExtractionResult(paths=[path_b])]
    )
    assert len(merged.paths) == 2
    assert merged.conflicts == []


def test_merge_conflicting_transactions():
    path_a = _make_path(
        allowed_transactions=[TransactionType.READ],
        source_document="doc_a.xlsx",
    )
    path_b = _make_path(
        allowed_transactions=[TransactionType.WRITE],
        source_document="doc_b.xlsx",
    )
    merged = merge_results(
        [ExtractionResult(paths=[path_a]), ExtractionResult(paths=[path_b])]
    )
    assert len(merged.conflicts) == 1
    assert merged.conflicts[0].field == "allowed_transactions"


def test_merge_constraints_union():
    path_a = _make_path(
        constraints=["power domain A"],
        source_document="doc_a.xlsx",
    )
    path_b = _make_path(
        constraints=["security level 2"],
        source_document="doc_b.xlsx",
    )
    merged = merge_results(
        [ExtractionResult(paths=[path_a]), ExtractionResult(paths=[path_b])]
    )
    assert len(merged.paths) == 1
    assert "power domain A" in merged.paths[0].constraints
    assert "security level 2" in merged.paths[0].constraints
