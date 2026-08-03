"""Creates clean English draft PDFs for the first translation milestone."""

from pathlib import Path
import re
import textwrap


def write_english_draft_pdf(text: str, destination: Path, title: str) -> Path:
    """Write English text as a readable A4 PDF with dynamic multi-page flow; original layouts stay untouched."""
    import fitz

    destination.parent.mkdir(parents=True, exist_ok=True)
    document = fitz.open()
    page_rect = fitz.paper_rect("a4")

    # Reflow text fragments and normalize whitespace
    text = re.sub(r"(?<!\n)[ \t]*\n[ \t]*(?!\n)", " ", text)
    text = re.sub(r"[ \t]{2,}", " ", text).strip()
    
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    if not paragraphs:
        paragraphs = ["(No translation text produced)"]

    # Convert paragraphs into wrapped lines with paragraph spacing
    formatted_lines: list[str] = []
    for idx, paragraph in enumerate(paragraphs):
        wrapped = textwrap.wrap(paragraph, width=88, break_long_words=False) or [paragraph]
        formatted_lines.extend(wrapped)
        if idx < len(paragraphs) - 1:
            formatted_lines.append("")  # Blank line between paragraphs

    line_idx = 0
    total_lines = len(formatted_lines)
    lines_per_page = 44  # Safe baseline lines per A4 page

    while line_idx < total_lines:
        chunk_lines = formatted_lines[line_idx:line_idx + lines_per_page]
        page_text = "\n".join(chunk_lines)

        page = document.new_page(width=page_rect.width, height=page_rect.height)
        page.insert_text((54, 52), "English Draft Translation", fontsize=16, fontname="hebo", color=(0.05, 0.16, 0.34))
        page.insert_text((54, 70), title.replace("English Draft Translation - ", ""), fontsize=9, fontname="helv", color=(0.35, 0.4, 0.48))
        page.insert_text((54, page_rect.height - 42), "Draft translation - requires human review before official use", fontsize=8, fontname="helv", color=(0.4, 0.4, 0.4))
        
        rectangle = fitz.Rect(54, 94, page_rect.width - 54, page_rect.height - 72)
        written = page.insert_textbox(rectangle, page_text, fontsize=10, fontname="helv", lineheight=1.35)

        if written < 0 and lines_per_page > 10:
            # If text overflowed the box, remove the page and try again with fewer lines
            document.delete_page(-1)
            lines_per_page -= 5
            continue

        # Successfully placed this page chunk
        line_idx += len(chunk_lines)
        lines_per_page = 44  # Reset for subsequent pages

    document.save(destination)
    document.close()
    return destination


def write_bilingual_overlay_pdf(source: Path, text: str, destination: Path, title: str) -> Path:
    """Create a PDF retaining original source page images with an invisible English text layer for searching/selection."""
    import fitz

    destination.parent.mkdir(parents=True, exist_ok=True)
    if not source.exists():
        return write_english_draft_pdf(text, destination, title)

    doc = fitz.open(source)
    for page in doc:
        rect = page.rect
        text_box = fitz.Rect(36, 36, rect.width - 36, rect.height - 36)
        page.insert_textbox(
            text_box,
            text,
            fontsize=8,
            fontname="helv",
            render_mode=3,  # 3 = Invisible / transparent text layer
        )

    doc.save(destination)
    doc.close()
    return destination


def write_side_by_side_pdf(source: Path, text: str, destination: Path, title: str) -> Path:
    """Create a double-width A4 PDF with original page image on the right and full English translation on the left."""
    import fitz

    destination.parent.mkdir(parents=True, exist_ok=True)
    if not source.exists():
        return write_english_draft_pdf(text, destination, title)

    src_doc = fitz.open(source)
    out_doc = fitz.open()

    page_width = 595.28 * 2
    page_height = 841.89

    text = re.sub(r"(?<!\n)[ \t]*\n[ \t]*(?!\n)", " ", text)
    text = re.sub(r"[ \t]{2,}", " ", text).strip()
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    if not paragraphs:
        paragraphs = ["(No translation text produced)"]

    formatted_lines: list[str] = []
    for idx, paragraph in enumerate(paragraphs):
        wrapped = textwrap.wrap(paragraph, width=82, break_long_words=False) or [paragraph]
        formatted_lines.extend(wrapped)
        if idx < len(paragraphs) - 1:
            formatted_lines.append("")

    total_src_pages = src_doc.page_count
    lines_per_src_page = max(1, len(formatted_lines) // total_src_pages)

    line_idx = 0
    total_lines = len(formatted_lines)

    for src_page_idx in range(total_src_pages):
        src_page = src_doc[src_page_idx]

        if src_page_idx == total_src_pages - 1:
            target_end_line = total_lines
        else:
            target_end_line = min(total_lines, line_idx + lines_per_src_page)

        chunk_lines = formatted_lines[line_idx:target_end_line]
        if not chunk_lines and line_idx < total_lines:
            chunk_lines = formatted_lines[line_idx:]

        page = out_doc.new_page(width=page_width, height=page_height)
        page.insert_text((36, 44), "English Translation", fontsize=15, fontname="hebo", color=(0.05, 0.16, 0.34))
        page.insert_text((36, 62), f"Page {src_page_idx + 1} of {total_src_pages} — {title.replace('English Draft Translation - ', '')}", fontsize=8.5, fontname="helv", color=(0.35, 0.4, 0.48))
        page.insert_text((36, page_height - 36), "Draft translation — requires human review before official use", fontsize=7.5, fontname="helv", color=(0.4, 0.4, 0.4))

        left_rect = fitz.Rect(36, 76, 555, page_height - 48)

        placed_lines_count = len(chunk_lines)
        if chunk_lines:
            font_size = 9.0
            fitted = False
            while font_size >= 6.5:
                page_text = "\n".join(chunk_lines)
                rc = page.insert_textbox(left_rect, page_text, fontsize=font_size, fontname="helv", lineheight=1.25)
                if rc >= 0:
                    fitted = True
                    break
                else:
                    out_doc.delete_page(-1)
                    page = out_doc.new_page(width=page_width, height=page_height)
                    page.insert_text((36, 44), "English Translation", fontsize=15, fontname="hebo", color=(0.05, 0.16, 0.34))
                    page.insert_text((36, 62), f"Page {src_page_idx + 1} of {total_src_pages} — {title.replace('English Draft Translation - ', '')}", fontsize=8.5, fontname="helv", color=(0.35, 0.4, 0.48))
                    page.insert_text((36, page_height - 36), "Draft translation — requires human review before official use", fontsize=7.5, fontname="helv", color=(0.4, 0.4, 0.4))
                    font_size -= 0.5

            if not fitted:
                count = len(chunk_lines)
                while count > 5:
                    count -= 2
                    page_text = "\n".join(chunk_lines[:count])
                    rc = page.insert_textbox(left_rect, page_text, fontsize=6.5, fontname="helv", lineheight=1.20)
                    if rc >= 0:
                        placed_lines_count = count
                        break
                    else:
                        out_doc.delete_page(-1)
                        page = out_doc.new_page(width=page_width, height=page_height)
                        page.insert_text((36, 44), "English Translation", fontsize=15, fontname="hebo", color=(0.05, 0.16, 0.34))
                        page.insert_text((36, 62), f"Page {src_page_idx + 1} of {total_src_pages} — {title.replace('English Draft Translation - ', '')}", fontsize=8.5, fontname="helv", color=(0.35, 0.4, 0.48))
                        page.insert_text((36, page_height - 36), "Draft translation — requires human review before official use", fontsize=7.5, fontname="helv", color=(0.4, 0.4, 0.4))

            line_idx += placed_lines_count

        right_rect = fitz.Rect(595, 0, page_width, page_height)
        pix = src_page.get_pixmap(dpi=150)
        page.insert_image(right_rect, pixmap=pix)

    continuation_num = 1
    while line_idx < total_lines:
        last_src_page = src_doc[-1]
        page = out_doc.new_page(width=page_width, height=page_height)

        page.insert_text((36, 44), "English Translation (Continued)", fontsize=15, fontname="hebo", color=(0.05, 0.16, 0.34))
        page.insert_text((36, 62), f"Page {total_src_pages} Continuation {continuation_num} — {title.replace('English Draft Translation - ', '')}", fontsize=8.5, fontname="helv", color=(0.35, 0.4, 0.48))
        page.insert_text((36, page_height - 36), "Draft translation — requires human review before official use", fontsize=7.5, fontname="helv", color=(0.4, 0.4, 0.4))
        left_rect = fitz.Rect(36, 76, 555, page_height - 48)

        remaining = formatted_lines[line_idx:]
        font_size = 8.5
        count = len(remaining)
        while font_size >= 6.5:
            rc = page.insert_textbox(left_rect, "\n".join(remaining[:count]), fontsize=font_size, fontname="helv", lineheight=1.25)
            if rc >= 0:
                line_idx += count
                break
            else:
                out_doc.delete_page(-1)
                page = out_doc.new_page(width=page_width, height=page_height)
                page.insert_text((36, 44), "English Translation (Continued)", fontsize=15, fontname="hebo", color=(0.05, 0.16, 0.34))
                page.insert_text((36, 62), f"Page {total_src_pages} Continuation {continuation_num} — {title.replace('English Draft Translation - ', '')}", fontsize=8.5, fontname="helv", color=(0.35, 0.4, 0.48))
                page.insert_text((36, page_height - 36), "Draft translation — requires human review before official use", fontsize=7.5, fontname="helv", color=(0.4, 0.4, 0.4))
                font_size -= 0.5

        if font_size < 6.5:
            count = 45
            page.insert_textbox(left_rect, "\n".join(remaining[:count]), fontsize=7.0, fontname="helv", lineheight=1.20)
            line_idx += min(count, len(remaining))

        right_rect = fitz.Rect(595, 0, page_width, page_height)
        pix = last_src_page.get_pixmap(dpi=150)
        page.insert_image(right_rect, pixmap=pix)
        continuation_num += 1

    src_doc.close()
    out_doc.save(destination)
    out_doc.close()
    return destination





def write_english_draft_docx(text: str, destination: Path, title: str) -> Path:
    """Write a clean, editable Word draft using the standard business brief layout."""
    try:
        from docx import Document
        from docx.enum.text import WD_ALIGN_PARAGRAPH
        from docx.shared import Inches, Pt, RGBColor
    except ImportError as error:
        raise RuntimeError("Word export needs python-docx. Run: py -m pip install -r requirements.txt") from error

    destination.parent.mkdir(parents=True, exist_ok=True)
    document = Document()
    section = document.sections[0]
    section.top_margin = Inches(1)
    section.bottom_margin = Inches(1)
    section.left_margin = Inches(1)
    section.right_margin = Inches(1)
    section.header_distance = Inches(0.492)
    section.footer_distance = Inches(0.492)

    normal = document.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(11)
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.line_spacing = 1.10

    heading = document.add_paragraph()
    heading.paragraph_format.space_after = Pt(8)
    run = heading.add_run("English Draft Translation")
    run.bold = True
    run.font.name = "Calibri"
    run.font.size = Pt(16)
    run.font.color.rgb = RGBColor(0x2E, 0x74, 0xB5)

    source = document.add_paragraph()
    source.paragraph_format.space_after = Pt(14)
    source_run = source.add_run(title.replace("English Draft Translation - ", ""))
    source_run.italic = True
    source_run.font.color.rgb = RGBColor(0x55, 0x55, 0x55)

    text = re.sub(r"(?<!\n)[ \t]*\n[ \t]*(?!\n)", " ", text)
    text = re.sub(r"[ \t]{2,}", " ", text).strip()
    for paragraph_text in text.split("\n\n"):
        paragraph_text = paragraph_text.strip()
        if paragraph_text:
            document.add_paragraph(paragraph_text)

    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    footer_run = footer.add_run("Draft translation - requires human review before official use")
    footer_run.font.name = "Calibri"
    footer_run.font.size = Pt(8)
    footer_run.font.color.rgb = RGBColor(0x66, 0x66, 0x66)
    document.save(destination)
    return destination
