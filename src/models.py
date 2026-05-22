"""Data models for bus access path extraction."""

from __future__ import annotations

from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class TransactionType(str, Enum):
    READ = "read"
    WRITE = "write"
    READ_WRITE = "read-write"


class Protocol(str, Enum):
    AXI = "AXI"
    AHB = "AHB"
    APB = "APB"


class AddressRange(BaseModel):
    start: str = Field(description="Hex start address, e.g. 0x0001_0000")
    end: str = Field(description="Hex end address, e.g. 0x0001_FFFF")


class AccessPath(BaseModel):
    source_ip: str = Field(description="Master IP name, e.g. CPU_A")
    target_address: AddressRange
    protocol: Protocol
    allowed_transactions: list[TransactionType]
    constraints: list[str] = Field(default_factory=list)
    confidence: float = Field(ge=0.0, le=1.0, description="LLM self-reported confidence")
    source_document: str = Field(description="Filename this path was extracted from")


class MergeConflict(BaseModel):
    field: str = Field(description="Which field conflicts, e.g. allowed_transactions")
    source_a: str = Field(description="Document A filename")
    value_a: str = Field(description="Value from document A")
    source_b: str = Field(description="Document B filename")
    value_b: str = Field(description="Value from document B")
    path_id: str = Field(description="Composite key: source_ip + target_address")


class ExtractionResult(BaseModel):
    paths: list[AccessPath] = Field(default_factory=list)
    low_confidence_paths: list[AccessPath] = Field(default_factory=list)
    conflicts: list[MergeConflict] = Field(default_factory=list)
    stats: ExtractionStats = Field(default_factory=lambda: ExtractionStats())


class ExtractionStats(BaseModel):
    total_paths: int = 0
    high_confidence: int = 0
    low_confidence: int = 0
    conflicts_found: int = 0
    documents_processed: int = 0


class ConfidenceLevel(str, Enum):
    HIGH = "high"       # >= 0.8, no structural flags
    MEDIUM = "medium"   # >= 0.6 or one structural flag
    LOW = "low"         # < 0.6 or multiple structural flags
