"""
app/services/chunker.py — Splits a large block of text into smaller chunks.

Why chunking?
  LLMs have a limited context window (the amount of text they can read at once).
  Splitting the text into overlapping chunks ensures:
    1. We never exceed the model's token limit.
    2. Questions near chunk boundaries are not missed (due to overlap).

Strategy used here: simple character-based sliding window.
  For production, consider sentence-aware splitting (e.g., spaCy or NLTK).
"""


def split_into_chunks(text: str, chunk_size: int = 1500, overlap: int = 150) -> list[str]:
    """
    Splits a string into overlapping chunks of a fixed character length.

    Args:
        text:       The full text to split.
        chunk_size: Maximum number of characters per chunk. Default: 1500.
        overlap:    Number of characters to repeat between consecutive chunks.
                    This helps capture context at chunk boundaries. Default: 150.

    Returns:
        A list of text chunk strings. Empty if the text is blank.

    Example:
        text = "ABCDEFGHIJ"  (10 chars)
        chunk_size = 4, overlap = 1
        → ["ABCD", "DEFG", "GHIJ"]
    """

    text = text.strip()

    if not text:
        return []

    # Clamp overlap to be less than chunk_size to avoid infinite loops
    if overlap >= chunk_size:
        overlap = chunk_size // 4

    chunks = []
    start = 0                  # current starting character index
    text_length = len(text)

    while start < text_length:
        end = start + chunk_size

        # Slice the chunk from text
        chunk = text[start:end].strip()

        if chunk:              # only add non-empty chunks
            chunks.append(chunk)

        # Move the start forward by (chunk_size - overlap)
        # so the next chunk repeats the last `overlap` characters
        start += chunk_size - overlap

    return chunks


def split_by_sentences(text: str, max_sentences: int = 10) -> list[str]:
    """
    Alternative chunker: splits text into groups of sentences.

    This is more "natural" than character-based splitting because
    it never cuts a sentence in half.

    Args:
        text:           The full text to split.
        max_sentences:  How many sentences per chunk. Default: 10.

    Returns:
        A list of chunk strings.

    Note: Uses a simple period-based split. For better accuracy,
    consider using NLTK's sent_tokenize() in production.
    """
    import re

    # Split on sentence-ending punctuation followed by whitespace
    sentences = re.split(r'(?<=[.!?])\s+', text.strip())
    sentences = [s.strip() for s in sentences if s.strip()]

    chunks = []
    for i in range(0, len(sentences), max_sentences):
        group = sentences[i: i + max_sentences]
        chunks.append(" ".join(group))

    return chunks
