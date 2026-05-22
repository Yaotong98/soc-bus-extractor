"""Extraction pipeline with checkpointing."""

from __future__ import annotations

import json
import logging
from pathlib import Path

from anthropic import Anthropic

from src.extractor import extract_paths
from src.merger import merge_results
from src.models import ExtractionResult
from src.parser import parse_document
from src.review import export_for_review
from src.storage import Storage

logger = logging.getLogger(__name__)


def extract_subsystem(
    doc_paths: list[Path],
    protocol_spec: str,
    subsystem_name: str,
    db_path: Path,
    checkpoint_dir: Path,
) -> ExtractionResult:
    """Extract all paths from a subsystem's document set.

    Supports checkpointing: if interrupted, resumes from last completed document.
    """
    checkpoint_file = checkpoint_dir / f"{subsystem_name}_checkpoint.json"
    storage = Storage(db_path)
    client = Anthropic()

    # Load checkpoint if exists
    completed_docs = set()
    if checkpoint_file.exists():
        checkpoint = json.loads(checkpoint_file.read_text())
        completed_docs = set(checkpoint.get("completed_docs", []))
        logger.info(
            "Resuming %s from checkpoint (%d docs completed)",
            subsystem_name,
            len(completed_docs),
        )

    results = []
    for doc_path in doc_paths:
        if doc_path.name in completed_docs:
            logger.info("Skipping %s (already completed)", doc_path.name)
            continue

        logger.info("Processing %s...", doc_path.name)
        content = parse_document(doc_path)
        result = extract_paths(
            document_content=content,
            protocol_spec=protocol_spec,
            document_name=doc_path.name,
            client=client,
        )
        results.append(result)

        # Save checkpoint
        completed_docs.add(doc_path.name)
        checkpoint_file.write_text(
            json.dumps({"completed_docs": list(completed_docs)})
        )

    # Merge all results for this subsystem
    merged = merge_results(results) if results else ExtractionResult()

    # Save to database
    run_id = f"{subsystem_name}_latest"
    storage.save_paths(merged, run_id)
    storage.close()

    return merged
