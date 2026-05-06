"""
app/services/extractor.py — Extracts raw text from uploaded files.

Currently supports:
  ✅ PDF  (via pypdf)
  🔜 DOCX (coming later)
  🔜 XLSX (coming later)
  🔜 Video / audio (coming later)

The main function `extract_text()` acts as a dispatcher:
it looks at the file extension and calls the right sub-function.
"""

import os
from pypdf import PdfReader

from app.utils.cleaner import clean_text


def extract_text(file_path: str) -> str:
    """
    Reads a file and returns its cleaned text content.

    Args:
        file_path: Absolute or relative path to the uploaded file.

    Returns:
        A single string containing all extracted and cleaned text.

    Raises:
        FileNotFoundError: If the file doesn't exist.
        ValueError: If the file type is not supported.
    """

    if not os.path.exists(file_path):
        raise FileNotFoundError(f"File not found: {file_path}")

    # Get the lowercase file extension, e.g. ".pdf"
    _, ext = os.path.splitext(file_path)
    ext = ext.lower()

    # Dispatch to the correct extractor based on file type
    if ext == ".pdf":
        raw_text = _extract_from_pdf(file_path)
    else:
        raise ValueError(f"Unsupported file type: '{ext}'. Only PDF is supported for now.")

    # Always clean the text before returning it
    return clean_text(raw_text)


# ── Private helper functions ────────────────────────────────────────────────────

def _extract_from_pdf(file_path: str) -> str:
    """
    Extracts text from a PDF file using pypdf.

    pypdf reads each page and returns the text as a string.
    We join all pages with a newline separator.

    Args:
        file_path: Path to the PDF file.

    Returns:
        Combined raw text from all pages.
    """
    reader = PdfReader(file_path)
    pages_text = []

    for page_number, page in enumerate(reader.pages):
        page_text = page.extract_text()

        # Some pages may return None (e.g. image-only pages)
        if page_text:
            pages_text.append(page_text)
        else:
            print(f"[INFO] Page {page_number + 1} had no extractable text (possibly an image).")

    # Join all page texts with double newlines for readability
    return "\n\n".join(pages_text)


# ── Placeholder stubs for future file types ────────────────────────────────────
# Uncomment and implement when you're ready to support these types.

# def _extract_from_docx(file_path: str) -> str:
#     """Extract text from a Word .docx file using python-docx."""
#     from docx import Document
#     doc = Document(file_path)
#     return "\n".join([para.text for para in doc.paragraphs])

# def _extract_from_xlsx(file_path: str) -> str:
#     """Extract text from an Excel .xlsx file using openpyxl."""
#     import openpyxl
#     wb = openpyxl.load_workbook(file_path, read_only=True)
#     rows = []
#     for sheet in wb.worksheets:
#         for row in sheet.iter_rows(values_only=True):
#             rows.append(" | ".join(str(c) for c in row if c is not None))
#     return "\n".join(rows)
