from __future__ import annotations

import logging
import os
from typing import Dict

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response

from .exporters import export_docx, export_pdf, export_txt
from .models import DocumentResult, ProcessOptions
from .ocr import OCRService
from .pipeline import process_document
from .translation import TranslatorService

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="DocBridge OCR")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"] ,
    allow_headers=["*"],
)

ocr_service = OCRService()
translator_service = TranslatorService(os.getenv("LIBRETRANSLATE_URL"))

DOCUMENT_STORE: Dict[str, DocumentResult] = {}


@app.post("/api/process")
async def process_file(
    file: UploadFile = File(...),
    language_hint: str | None = Form(None),
    translation_mode: str = Form("natural"),
    preprocess: bool = Form(True),
    return_preview: bool = Form(True),
) -> DocumentResult:
    logger.info("Processing file %s", file.filename)
    options = ProcessOptions(
        language_hint=language_hint,
        translation_mode=translation_mode,
        preprocess=preprocess,
        return_preview=return_preview,
    )
    file_bytes = await file.read()
    processed = process_document(
        file_bytes=file_bytes,
        filename=file.filename or "document",
        options=options,
        ocr_service=ocr_service,
        translator_service=translator_service,
    )
    DOCUMENT_STORE[processed.result.document_id] = processed.result
    return processed.result


@app.get("/api/export/{document_id}/{format}")
async def export_document(document_id: str, format: str) -> Response:
    document = DOCUMENT_STORE.get(document_id)
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")

    if format == "txt":
        content = export_txt(document)
        media_type = "text/plain"
        filename = f"{document.filename}.txt"
    elif format == "docx":
        content = export_docx(document)
        media_type = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        filename = f"{document.filename}.docx"
    elif format == "pdf":
        content = export_pdf(document)
        media_type = "application/pdf"
        filename = f"{document.filename}.pdf"
    else:
        raise HTTPException(status_code=400, detail="Unsupported format")

    return Response(
        content,
        media_type=media_type,
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


@app.get("/api/health")
async def health() -> dict:
    return {
        "status": "ok",
        "ocr_engine": ocr_service.engine_name,
        "translator": translator_service.name,
    }
