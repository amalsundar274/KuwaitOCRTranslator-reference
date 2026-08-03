"""Safe, read-only PDF inspection using PyMuPDF."""

from dataclasses import dataclass
from pathlib import Path

import fitz


@dataclass(frozen=True)
class PdfInspection:
    page_count: int
    has_selectable_text: bool
    text_characters: int

    @property
    def summary(self) -> str:
        if self.has_selectable_text:
            return f"{self.page_count} page(s), searchable text found"
        return f"{self.page_count} page(s), OCR may be required"


def inspect_pdf(path: Path) -> PdfInspection:
    """Return lightweight document facts without altering the original PDF."""
    with fitz.open(path) as document:
        if document.page_count == 0:
            raise ValueError("The PDF has no pages.")

        # Sample across the document to detect selectable text even with scanned cover pages
        total_pages = document.page_count
        if total_pages <= 10:
            pages_to_check = list(range(total_pages))
        else:
            mid = total_pages // 2
            indices = {0, 1, 2, mid - 1, mid, mid + 1, total_pages - 3, total_pages - 2, total_pages - 1}
            pages_to_check = sorted(list(indices & set(range(total_pages))))

        text_characters = sum(
            len(document.load_page(page_number).get_text("text").strip())
            for page_number in pages_to_check
        )
        return PdfInspection(
            page_count=document.page_count,
            has_selectable_text=text_characters > 20,
            text_characters=text_characters,
        )



def extract_text(path: Path) -> str:
    """Extract all selectable text from a searchable PDF."""
    with fitz.open(path) as document:
        return "\n\n".join(page.get_text("text").strip() for page in document if page.get_text("text").strip())
