"""Tests for hybrid confidence scoring."""

from src.confidence import assess_confidence, structural_checks
from src.models import (
    AccessPath,
    AddressRange,
    ConfidenceLevel,
    Protocol,
    TransactionType,
)


def _make_path(**overrides) -> AccessPath:
    defaults = dict(
        source_ip="CPU_A",
        target_address=AddressRange(start="0x0001_0000", end="0x0001_FFFF"),
        protocol=Protocol.AXI,
        allowed_transactions=[TransactionType.READ, TransactionType.WRITE],
        constraints=["low power mode read-only"],
        confidence=0.9,
        source_document="test.xlsx",
    )
    defaults.update(overrides)
    return AccessPath(**defaults)


def test_structural_checks_pass():
    path = _make_path()
    flags = structural_checks(path)
    assert flags == []


def test_structural_checks_missing_source():
    path = _make_path(source_ip="")
    flags = structural_checks(path)
    assert "missing_source_ip" in flags


def test_structural_checks_inverted_range():
    path = _make_path(
        target_address=AddressRange(start="0x0001_FFFF", end="0x0001_0000")
    )
    flags = structural_checks(path)
    assert "address_range_inverted" in flags


def test_structural_checks_no_constraints():
    path = _make_path(constraints=[])
    flags = structural_checks(path)
    assert "no_constraints" in flags


def test_assess_high_confidence():
    path = _make_path(confidence=0.95)
    assert assess_confidence(path) == ConfidenceLevel.HIGH


def test_assess_medium_confidence():
    path = _make_path(confidence=0.7)
    assert assess_confidence(path) == ConfidenceLevel.MEDIUM


def test_assess_low_confidence_with_flags():
    path = _make_path(
        confidence=0.5,
        source_ip="",
        target_address=AddressRange(start="invalid", end="also_invalid"),
    )
    assert assess_confidence(path) == ConfidenceLevel.LOW
