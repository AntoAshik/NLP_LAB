"""
app/utils/deduplicator.py — Removes duplicate MCQ questions from a list.

When generating MCQs from multiple chunks of the same document,
similar (or identical) questions may appear more than once.
This module filters them out.

Strategy: normalize question text → use a set to track seen questions.
For a more advanced approach, consider fuzzy string matching (e.g. fuzzywuzzy).
"""

import re


def remove_duplicate_questions(questions: list[dict]) -> list[dict]:
    """
    Filters a list of MCQ dicts to remove duplicates.

    Deduplication is based on the normalized question text.
    Two questions are considered duplicates if their question strings
    match after stripping punctuation, whitespace, and lowercasing.

    Args:
        questions: List of MCQ dicts, each with at least a "question" key.

    Returns:
        A new list with duplicates removed (preserving original order).

    Example:
        Input:  [{"question": "What is X?"}, {"question": "What is X?"}]
        Output: [{"question": "What is X?"}]
    """

    seen_questions = set()   # stores normalized question strings we've already added
    unique = []              # final deduplicated list

    for q in questions:
        question_text = q.get("question", "")
        normalized = _normalize(question_text)

        if not normalized:
            continue    # skip questions with no text

        if normalized not in seen_questions:
            seen_questions.add(normalized)
            unique.append(q)
        else:
            print(f"[INFO] Duplicate question removed: '{question_text[:60]}...'")

    return unique


# ── Private helper ─────────────────────────────────────────────────────────────

def _normalize(text: str) -> str:
    """
    Normalizes a string for comparison purposes.
    - Lowercases
    - Removes punctuation
    - Collapses whitespace

    Args:
        text: Raw question string.

    Returns:
        Normalized string for set-based comparison.
    """
    text = text.lower()
    text = re.sub(r"[^\w\s]", "", text)     # remove all punctuation
    text = re.sub(r"\s+", " ", text).strip()  # collapse whitespace
    return text
