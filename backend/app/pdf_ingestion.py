import re
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

import pymupdf

MAX_PDF_BYTES = 50 * 1024 * 1024
MAX_PAGES = 2000
SUPERSCRIPT_DIGITS = "⁰¹²³⁴⁵⁶⁷⁸⁹"


@dataclass(frozen=True)
class ExtractedPage:
    number: int
    label: str | None
    text: str
    spans: list[dict]
    review_flags: list[str]


def validate_pdf(path: Path) -> None:
    size = path.stat().st_size
    if not 12 <= size <= MAX_PDF_BYTES:
        raise ValueError("PDF must be nonempty and at most 50 MiB")
    with path.open("rb") as stream:
        header = stream.read(8)
        stream.seek(max(0, size - 2048))
        if not re.match(rb"%PDF-[12]\.\d", header) or not stream.read().rstrip().endswith(b"%%EOF"):
            raise ValueError("Missing PDF signature or final EOF marker")


def require_intact(document: pymupdf.Document) -> None:
    if not document.is_pdf or document.is_repaired or document.is_encrypted or document.needs_pass:
        raise ValueError("PDF is encrypted, repaired, or structurally invalid")
    if not 1 <= document.page_count <= MAX_PAGES:
        raise ValueError("Unsupported PDF page count")


def extract_pages(document: pymupdf.Document, expect_kannada: bool) -> Iterator[ExtractedPage]:
    for index in range(document.page_count):
        number = index + 1
        try:
            page = document[index]
            label = page.get_label() or None
            text = page.get_text()
            flags = pymupdf.TEXTFLAGS_DICT & ~pymupdf.TEXT_PRESERVE_IMAGES
            layout = page.get_text("dict", flags=flags)
            spans = [
                dict(span, block=block_index, line=line_index)
                for block_index, block in enumerate(layout["blocks"])
                for line_index, line in enumerate(block.get("lines", []))
                for span in line["spans"]
            ]
            review = []
            if len(text.strip()) < 20:
                image_area = max(
                    (pymupdf.Rect(image["bbox"]).get_area() for image in page.get_image_info()),
                    default=0,
                )
                review.append("image_only_or_sparse" if image_area >= page.rect.get_area() / 2 else "sparse_text")
            if "\ufffd" in text or "\x00" in text:
                review.append("unmapped_glyphs")
            if expect_kannada and len(text) > 100:
                legacy_chars = sum("\u00a1" <= char <= "\u00ff" for char in text)
                if legacy_chars / len(text) > 0.09:
                    review.append("possible_legacy_kannada")
            yield ExtractedPage(number, label, text, spans, review)
        except (RuntimeError, ValueError):
            yield ExtractedPage(number, None, "", [], ["page_extraction_failed"])


def has_superscript_candidate(span: dict) -> bool:
    return any(char in SUPERSCRIPT_DIGITS for char in span["text"]) or (
        bool(span["flags"] & pymupdf.TEXT_FONT_SUPERSCRIPT) and any(char.isdigit() for char in span["text"])
    )
