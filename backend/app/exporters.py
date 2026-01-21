from __future__ import annotations

import io
from typing import List

from docx import Document
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

from .models import DocumentResult


def export_txt(document: DocumentResult, include_original: bool = True) -> bytes:
    lines: List[str] = [f"Documento: {document.filename}", ""]
    for page in document.pages:
        lines.append(f"Página {page.page_number}")
        if include_original:
            lines.append("Original:")
            lines.append(page.text)
        translation_block = document.translation.blocks[page.page_number - 1]
        lines.append("Tradução:")
        lines.append(translation_block.translated)
        lines.append("")
    return "\n".join(lines).encode("utf-8")


def export_docx(document: DocumentResult, include_original: bool = True, side_by_side: bool = True) -> bytes:
    doc = Document()
    doc.add_heading(f"Documento: {document.filename}", level=1)
    for page in document.pages:
        doc.add_heading(f"Página {page.page_number}", level=2)
        translation_block = document.translation.blocks[page.page_number - 1]
        if side_by_side and include_original:
            table = doc.add_table(rows=1, cols=2)
            table.style = "Light List"
            row = table.rows[0].cells
            row[0].text = page.text
            row[1].text = translation_block.translated
        else:
            if include_original:
                doc.add_paragraph("Original:")
                doc.add_paragraph(page.text)
            doc.add_paragraph("Tradução:")
            doc.add_paragraph(translation_block.translated)
    buffer = io.BytesIO()
    doc.save(buffer)
    return buffer.getvalue()


def export_pdf(document: DocumentResult) -> bytes:
    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4
    y = height - 50
    pdf.setFont("Helvetica-Bold", 14)
    pdf.drawString(50, y, f"Documento: {document.filename}")
    pdf.setFont("Helvetica", 10)
    y -= 30
    for page in document.pages:
        if y < 100:
            pdf.showPage()
            y = height - 50
        pdf.drawString(50, y, f"Página {page.page_number}")
        y -= 20
        translation_block = document.translation.blocks[page.page_number - 1]
        for line in translation_block.translated.splitlines():
            if y < 80:
                pdf.showPage()
                y = height - 50
            pdf.drawString(50, y, line[:100])
            y -= 14
        y -= 10
    pdf.save()
    return buffer.getvalue()
