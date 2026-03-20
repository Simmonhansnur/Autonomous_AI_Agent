"""
PDF processing utilities.

Handles text extraction from PDF files and intelligent text chunking
for embedding and retrieval.
"""

from __future__ import annotations

import io
import logging
from typing import List

from pypdf import PdfReader

logger = logging.getLogger(__name__)


def extract_text_from_pdf(file_bytes: bytes) -> str:
    """
    Extract all text content from a PDF file.

    Parameters
    ----------
    file_bytes : bytes
        Raw PDF file content.

    Returns
    -------
    str
        Concatenated text from all pages.
    """
    reader = PdfReader(io.BytesIO(file_bytes))
    pages: List[str] = []

    for i, page in enumerate(reader.pages):
        text = page.extract_text()
        if text:
            pages.append(text.strip())
        else:
            logger.debug("Page %d has no extractable text.", i + 1)

    full_text = "\n\n".join(pages)
    logger.info(
        "Extracted %d characters from %d pages.",
        len(full_text),
        len(reader.pages),
    )
    return full_text


def chunk_text(
    text: str,
    chunk_size: int = 1000,
    chunk_overlap: int = 200,
) -> List[str]:
    """
    Split *text* into overlapping chunks for embedding.

    Parameters
    ----------
    text : str
        The full document text.
    chunk_size : int
        Maximum number of characters per chunk.
    chunk_overlap : int
        Number of overlapping characters between consecutive chunks.

    Returns
    -------
    list[str]
        List of text chunks.
    """
    if not text or not text.strip():
        return []

    chunks: List[str] = []
    start = 0

    while start < len(text):
        end = start + chunk_size
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        start += chunk_size - chunk_overlap

    logger.info(
        "Split text into %d chunks (size=%d, overlap=%d).",
        len(chunks),
        chunk_size,
        chunk_overlap,
    )
    return chunks
