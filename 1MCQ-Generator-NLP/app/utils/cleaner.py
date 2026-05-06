"""
app/utils/cleaner.py — Cleans raw text extracted from files.

PDFs often produce messy text with:
  - Extra blank lines
  - Weird whitespace / line breaks mid-sentence
  - Page numbers and headers repeated on every page
  - Hyphenated words split across lines (e.g. "infor-\nmation")

This module normalizes all of that into readable, LLM-friendly text.
"""

import re


def clean_text(raw_text: str) -> str:
    """
    Cleans raw extracted text before it's chunked and sent to the LLM.

    Steps applied (in order):
      1. Re-join hyphenated words split across lines.
      2. Collapse multiple blank lines into a single blank line.
      3. Remove standalone page numbers (e.g. "- 12 -" or just "12").
      4. Strip leading/trailing whitespace from each line.
      5. Collapse multiple spaces into one.
      6. Strip overall leading/trailing whitespace.

    Args:
        raw_text: The raw string from the extractor.

    Returns:
        A cleaned, normalized string.
    """

    if not raw_text:
        return ""

    text = raw_text

    # ── Step 1: Re-join words hyphenated across lines ──────────────────────────
    # Matches: "infor-\nmation" → "information"
    text = re.sub(r"-\n(\w)", r"\1", text)

    # ── Step 2: Collapse 3+ consecutive newlines into 2 ───────────────────────
    text = re.sub(r"\n{3,}", "\n\n", text)

    # ── Step 3: Remove standalone page numbers ─────────────────────────────────
    # Matches lines that contain only digits (optionally surrounded by dashes/spaces)
    text = re.sub(r"^\s*[-–—]?\s*\d+\s*[-–—]?\s*$", "", text, flags=re.MULTILINE)

    # ── Step 4: Strip whitespace from start/end of each line ──────────────────
    lines = [line.strip() for line in text.splitlines()]
    text = "\n".join(lines)

    # ── Step 5: Collapse multiple spaces into one ──────────────────────────────
    text = re.sub(r" {2,}", " ", text)

    # ── Step 6: Final strip ────────────────────────────────────────────────────
    text = text.strip()

    return text


def remove_special_characters(text: str) -> str:
    """
    Optional: removes non-ASCII characters that may confuse the LLM.

    Only use this if you're seeing encoding-related errors.
    It may discard useful content like mathematical symbols.

    Args:
        text: Input string.

    Returns:
        String with non-ASCII characters removed.
    """
    return re.sub(r"[^\x00-\x7F]+", " ", text)
