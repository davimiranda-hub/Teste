from __future__ import annotations

import io
import logging
import uuid
from dataclasses import dataclass
from typing import List, Tuple

import fitz  # PyMuPDF
from langdetect import detect
from PIL import Image

from .models import DocumentResult, OCRPage, ProcessOptions, TranslationResult
from .ocr import OCRService, detect_chinese_variant
from .translation import TranslationConfig, TranslatorService

logger = logging.getLogger(__name__)

MIN_TEXT_THRESHOLD = 40


@dataclass
class ProcessedDocument:
    result: DocumentResult
    raw_blocks: List[str]


def _detect_language_from_text(text: str) -> str:
    chinese_variant = detect_chinese_variant(text)
    if chinese_variant != "zh":
        return chinese_variant
    try:
        detected = detect(text)
    except Exception:  # noqa: BLE001
        return "unknown"
    if detected == "zh-cn":
        return "zh-Hans"
    if detected == "zh-tw":
        return "zh-Hant"
    return detected


def _render_pdf_page(page: fitz.Page, zoom: float = 2.0) -> Image.Image:
    matrix = fitz.Matrix(zoom, zoom)
    pix = page.get_pixmap(matrix=matrix, alpha=False)
    return Image.open(io.BytesIO(pix.tobytes("png")))


def process_document(
    file_bytes: bytes,
    filename: str,
    options: ProcessOptions,
    ocr_service: OCRService,
    translator_service: TranslatorService,
) -> ProcessedDocument:
    document_id = str(uuid.uuid4())
    pages: List[OCRPage] = []
    all_blocks: List[str] = []

    if filename.lower().endswith(".pdf"):
        doc = fitz.open(stream=file_bytes, filetype="pdf")
        for page_index in range(doc.page_count):
            page = doc.load_page(page_index)
            text = page.get_text("text")
            if len(text.strip()) >= MIN_TEXT_THRESHOLD:
                blocks = []
                pages.append(
                    OCRPage(
                        page_number=page_index + 1,
                        text=text.strip(),
                        blocks=blocks,
                        mean_confidence=1.0,
                        width=int(page.rect.width),
                        height=int(page.rect.height),
                    )
                )
                all_blocks.append(text.strip())
                continue

            image = _render_pdf_page(page)
            ocr_page = ocr_service.run(
                image=image,
                lang=options.language_hint or "zh",
                page_number=page_index + 1,
                return_preview=options.return_preview,
            )
            pages.append(
                OCRPage(
                    page_number=page_index + 1,
                    text=ocr_page.ocr.text,
                    blocks=ocr_page.ocr.blocks,
                    mean_confidence=ocr_page.ocr.mean_confidence,
                    width=ocr_page.ocr.width,
                    height=ocr_page.ocr.height,
                    image_data_url=ocr_page.preview_data_url,
                )
            )
            all_blocks.append(ocr_page.ocr.text)
    else:
        image = Image.open(io.BytesIO(file_bytes))
        ocr_page = ocr_service.run(
            image=image,
            lang=options.language_hint or "zh",
            page_number=1,
            return_preview=options.return_preview,
        )
        pages.append(
            OCRPage(
                page_number=1,
                text=ocr_page.ocr.text,
                blocks=ocr_page.ocr.blocks,
                mean_confidence=ocr_page.ocr.mean_confidence,
                width=ocr_page.ocr.width,
                height=ocr_page.ocr.height,
                image_data_url=ocr_page.preview_data_url,
            )
        )
        all_blocks.append(ocr_page.ocr.text)

    detected_language = options.language_hint or _detect_language_from_text("\n".join(all_blocks))

    translation_blocks = translator_service.translate(
        all_blocks,
        TranslationConfig(
            mode=options.translation_mode,
            source_language=detected_language,
            target_language="pt-BR",
        ),
        options.glossary,
    )

    translation_result = TranslationResult(
        mode=options.translation_mode,
        language_source=detected_language,
        blocks=translation_blocks,
    )

    document_result = DocumentResult(
        document_id=document_id,
        filename=filename,
        detected_language=detected_language,
        pages=pages,
        translation=translation_result,
    )

    return ProcessedDocument(result=document_result, raw_blocks=all_blocks)
