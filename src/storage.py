"""SQLite storage layer for extracted paths."""

from __future__ import annotations

import json
import logging
import sqlite3
from pathlib import Path

from src.models import AccessPath, ExtractionResult

logger = logging.getLogger(__name__)

SCHEMA = """
CREATE TABLE IF NOT EXISTS access_paths (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_ip TEXT NOT NULL,
    target_start TEXT NOT NULL,
    target_end TEXT NOT NULL,
    protocol TEXT NOT NULL,
    allowed_transactions TEXT NOT NULL,
    constraints TEXT NOT NULL DEFAULT '[]',
    confidence REAL NOT NULL,
    source_document TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(source_ip, target_start, target_end)
);

CREATE TABLE IF NOT EXISTS extraction_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id TEXT NOT NULL,
    subsystem TEXT,
    status TEXT NOT NULL DEFAULT 'in_progress',
    started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMP
);

CREATE TABLE IF NOT EXISTS merge_conflicts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id TEXT NOT NULL,
    path_id TEXT NOT NULL,
    field TEXT NOT NULL,
    source_a TEXT NOT NULL,
    value_a TEXT NOT NULL,
    source_b TEXT NOT NULL,
    value_b TEXT NOT NULL,
    resolved INTEGER DEFAULT 0,
    resolution TEXT
);
"""


class Storage:
    def __init__(self, db_path: Path):
        self.db_path = db_path
        self.conn = sqlite3.connect(str(db_path))
        self.conn.row_factory = sqlite3.Row
        self._init_schema()

    def _init_schema(self):
        self.conn.executescript(SCHEMA)
        self.conn.commit()

    def save_paths(self, result: ExtractionResult, run_id: str) -> int:
        """Save extracted paths to database. Returns count of new paths."""
        saved = 0
        for path in result.paths:
            try:
                self.conn.execute(
                    """INSERT OR REPLACE INTO access_paths
                       (source_ip, target_start, target_end, protocol,
                        allowed_transactions, constraints, confidence, source_document)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                    (
                        path.source_ip,
                        path.target_address.start,
                        path.target_address.end,
                        path.protocol.value,
                        json.dumps([t.value for t in path.allowed_transactions]),
                        json.dumps(path.constraints),
                        path.confidence,
                        path.source_document,
                    ),
                )
                saved += 1
            except sqlite3.Error as e:
                logger.error("Failed to save path %s: %s", path.source_ip, e)

        self.conn.commit()
        return saved

    def query_paths(self, source_ip: str | None = None) -> list[AccessPath]:
        """Query paths, optionally filtered by source IP."""
        if source_ip:
            rows = self.conn.execute(
                "SELECT * FROM access_paths WHERE source_ip = ?", (source_ip,)
            ).fetchall()
        else:
            rows = self.conn.execute("SELECT * FROM access_paths").fetchall()

        return [self._row_to_path(r) for r in rows]

    def _row_to_path(self, row: sqlite3.Row) -> AccessPath:
        from src.models import AddressRange, Protocol, TransactionType

        return AccessPath(
            source_ip=row["source_ip"],
            target_address=AddressRange(
                start=row["target_start"], end=row["target_end"]
            ),
            protocol=Protocol(row["protocol"]),
            allowed_transactions=[
                TransactionType(t) for t in json.loads(row["allowed_transactions"])
            ],
            constraints=json.loads(row["constraints"]),
            confidence=row["confidence"],
            source_document=row["source_document"],
        )

    def close(self):
        self.conn.close()
