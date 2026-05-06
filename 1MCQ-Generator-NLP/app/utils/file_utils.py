"""
app/utils/file_utils.py — Helper functions for file validation.

Keeps file-related utility logic out of the route files
so routes stay clean and readable.
"""

import os


def allowed_file(filename: str, allowed_extensions: set) -> bool:
    """
    Checks whether a filename has an allowed extension.

    Args:
        filename:           The uploaded filename, e.g. "lecture_notes.pdf".
        allowed_extensions: A set of permitted extensions, e.g. {"pdf", "docx"}.

    Returns:
        True if the file extension is in the allowed set, False otherwise.

    Examples:
        allowed_file("notes.pdf", {"pdf"})    → True
        allowed_file("image.jpg", {"pdf"})    → False
        allowed_file("noextension", {"pdf"})  → False
    """

    # A valid filename must contain at least one dot
    if "." not in filename:
        return False

    # Extract the extension after the last dot, lowercased
    extension = filename.rsplit(".", 1)[1].lower()

    return extension in allowed_extensions


def get_file_extension(filename: str) -> str:
    """
    Returns the lowercase extension of a filename, without the dot.

    Args:
        filename: e.g. "MyDocument.PDF"

    Returns:
        e.g. "pdf"
    """
    _, ext = os.path.splitext(filename)
    return ext.lstrip(".").lower()


def get_file_size_mb(file_path: str) -> float:
    """
    Returns the size of a file in megabytes (MB).

    Args:
        file_path: Path to the file.

    Returns:
        File size in MB, rounded to 2 decimal places.
    """
    size_bytes = os.path.getsize(file_path)
    return round(size_bytes / (1024 * 1024), 2)
