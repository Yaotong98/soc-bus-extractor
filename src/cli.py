"""CLI entry point for bus-extract command."""

from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path

from src.extractor import extract_paths
from src.merger import merge_results
from src.models import ExtractionResult
from src.parser import parse_document
from src.review import export_for_review
from src.storage import Storage


def main(argv: list[str] | None = None):
    parser = argparse.ArgumentParser(
        description="SOC Bus Verification Document Extractor"
    )
    parser.add_argument(
        "documents",
        nargs="+",
        type=Path,
        help="Design documents to extract from (Excel/Word)",
    )
    parser.add_argument(
        "--protocol-spec",
        type=Path,
        required=True,
        help="Path to bus protocol specification (AXI/AHB/APB)",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("extraction_result.json"),
        help="Output JSON file path",
    )
    parser.add_argument(
        "--db",
        type=Path,
        default=Path("extraction.db"),
        help="SQLite database path",
    )
    parser.add_argument(
        "--review-csv",
        type=Path,
        help="Export low-confidence paths to CSV for review",
    )
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Enable verbose logging",
    )

    args = parser.parse_args(argv)

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s %(name)s %(levelname)s %(message)s",
    )
    logger = logging.getLogger("cli")

    # Validate inputs
    for doc in args.documents:
        if not doc.exists():
            print(f"Error: document not found: {doc}", file=sys.stderr)
            sys.exit(1)

    if not args.protocol_spec.exists():
        print(
            f"Error: protocol spec not found: {args.protocol_spec}",
            file=sys.stderr,
        )
        sys.exit(1)

    # Read protocol spec
    protocol_spec = args.protocol_spec.read_text(encoding="utf-8")
    logger.info("Loaded protocol spec: %s (%d chars)", args.protocol_spec, len(protocol_spec))

    # Process each document
    results: list[ExtractionResult] = []
    for doc_path in args.documents:
        logger.info("Processing %s...", doc_path.name)
        content = parse_document(doc_path)
        result = extract_paths(
            document_content=content,
            protocol_spec=protocol_spec,
            document_name=doc_path.name,
        )
        results.append(result)
        logger.info("Extracted %d paths from %s", len(result.paths), doc_path.name)

    # Merge results
    merged = merge_results(results) if results else ExtractionResult()
    logger.info(
        "Merged: %d paths (%d high confidence, %d low confidence, %d conflicts)",
        len(merged.paths),
        len([p for p in merged.paths if p.confidence >= 0.8]),
        len(merged.low_confidence_paths),
        len(merged.conflicts),
    )

    # Save JSON output
    output_data = {
        "paths": [p.model_dump(mode="json") for p in merged.paths],
        "conflicts": [c.model_dump(mode="json") for c in merged.conflicts],
        "stats": merged.stats.model_dump(),
    }
    args.output.write_text(
        json.dumps(output_data, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    logger.info("Saved results to %s", args.output)

    # Save to SQLite
    storage = Storage(args.db)
    storage.save_paths(merged, "cli_run")
    storage.close()
    logger.info("Saved to database %s", args.db)

    # Export review CSV if requested
    if args.review_csv:
        count = export_for_review(merged, args.review_csv)
        logger.info("Exported %d low-confidence paths to %s", count, args.review_csv)

    # Print summary
    print(f"\nExtraction complete:")
    print(f"  Documents processed: {len(args.documents)}")
    print(f"  Total paths: {len(merged.paths)}")
    print(f"  Conflicts: {len(merged.conflicts)}")
    print(f"  Output: {args.output}")
    print(f"  Database: {args.db}")
    if args.review_csv:
        print(f"  Review CSV: {args.review_csv}")


if __name__ == "__main__":
    main()
