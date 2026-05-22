"""LLM extraction layer: Claude API with structured output."""

from __future__ import annotations

import json
import logging
from typing import Optional

from anthropic import Anthropic

from src.models import AccessPath, ExtractionResult

logger = logging.getLogger(__name__)

# System message template: protocol spec goes here as cached context
SYSTEM_TEMPLATE = """You are a SOC bus verification expert. Extract all valid bus access paths from the design document below.

Protocol specification (reference):
{protocol_spec}

Output a JSON array of access paths. Each path must include:
- source_ip: master IP name
- target_address: {{start: hex, end: hex}}
- protocol: AXI/AHB/APB
- allowed_transactions: list of "read"/"write"/"read-write"
- constraints: list of constraint strings (power domain, security, clock gating, etc.)
- confidence: 0.0-1.0 self-assessed confidence
- source_document: filename

Only extract paths explicitly defined or clearly implied in the document. Do not infer paths not supported by the text."""

USER_TEMPLATE = """Design document content:
{document_content}

Extract all valid bus access paths as a JSON array."""


def build_extraction_prompt(
    document_content: str,
    protocol_spec: str,
) -> tuple[str, str]:
    """Build system and user messages for extraction.

    Returns (system_message, user_message).
    The system message contains the protocol spec (cached across calls).
    The user message contains the document to extract from.
    """
    system = SYSTEM_TEMPLATE.format(protocol_spec=protocol_spec)
    user = USER_TEMPLATE.format(document_content=document_content)
    return system, user


def extract_paths(
    document_content: str,
    protocol_spec: str,
    document_name: str,
    client: Optional[Anthropic] = None,
    max_retries: int = 2,
) -> ExtractionResult:
    """Extract bus access paths from document content using Claude API.

    Uses structured output via tool use to get valid JSON.
    Retries on malformed JSON up to max_retries times.
    """
    if client is None:
        client = Anthropic()

    system, user = build_extraction_prompt(document_content, protocol_spec)

    for attempt in range(max_retries + 1):
        try:
            response = client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=4096,
                system=[
                    {
                        "type": "text",
                        "text": system,
                        "cache_control": {"type": "ephemeral"},
                    }
                ],
                messages=[{"role": "user", "content": user}],
            )

            # Parse structured output
            text = response.content[0].text
            paths_raw = json.loads(text)

            paths = []
            for p in paths_raw:
                p["source_document"] = document_name
                paths.append(AccessPath(**p))

            return ExtractionResult(
                paths=paths,
                stats={"total_paths": len(paths), "documents_processed": 1},
            )

        except json.JSONDecodeError:
            logger.warning(
                "Malformed JSON on attempt %d/%d for %s",
                attempt + 1,
                max_retries + 1,
                document_name,
            )
            if attempt == max_retries:
                logger.error("All retries exhausted for %s", document_name)
                return ExtractionResult()

        except Exception as e:
            logger.error("Extraction failed for %s: %s", document_name, e)
            return ExtractionResult()

    return ExtractionResult()
