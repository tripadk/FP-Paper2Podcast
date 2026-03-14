import re
from typing import List

from pypdf import PdfReader


def _clean_page_text(text: str) -> str:
    if not text:
        return ""

    cleaned = text.replace("\r", "\n")
    cleaned = re.sub(r"(?<=\w)-\n(?=\w)", "", cleaned)
    cleaned = re.sub(r"(?<!\n)\n(?!\n)", " ", cleaned)
    cleaned = re.sub(r"[ \t]+", " ", cleaned)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
    return cleaned.strip()


def extract_text_by_page(path: str) -> List[str]:
    reader = PdfReader(path)
    pages: List[str] = []
    for page in reader.pages:
        raw_text = page.extract_text() or ""
        pages.append(_clean_page_text(raw_text))
    return pages


def extract_text_from_pdf(path: str) -> str:
    page_texts = extract_text_by_page(path)
    non_empty_pages = [text for text in page_texts if text]
    return "\n\n".join(non_empty_pages).strip()
