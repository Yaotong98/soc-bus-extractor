"""CLI entry point for bus-extract command."""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path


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

    # TODO: implement full pipeline
    print("SOC Bus Extractor - Phase 1 scaffold")
    print(f"Documents: {[str(d) for d in args.documents]}")
    print(f"Protocol spec: {args.protocol_spec}")
    print(f"Output: {args.output}")
    print("Extraction pipeline not yet implemented.")


if __name__ == "__main__":
    main()
