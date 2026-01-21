from __future__ import annotations

from typing import List, Optional
from pydantic import BaseModel, Field


class BoundingBox(BaseModel):
    x0: float
    y0: float
    x1: float
    y1: float


class OCRBlock(BaseModel):
    id: str
    text: str
    bbox: BoundingBox
    confidence: float = Field(ge=0, le=1)
    page_number: int


class OCRPage(BaseModel):
    page_number: int
    text: str
    blocks: List[OCRBlock]
    mean_confidence: float
    width: Optional[int] = None
    height: Optional[int] = None
    image_data_url: Optional[str] = None


class TranslationBlock(BaseModel):
    id: str
    original: str
    translated: str
    confidence: Optional[float] = None


class TranslationResult(BaseModel):
    mode: str
    language_source: str
    language_target: str = "pt-BR"
    blocks: List[TranslationBlock]


class DocumentResult(BaseModel):
    document_id: str
    filename: str
    detected_language: str
    pages: List[OCRPage]
    translation: TranslationResult


class GlossaryEntry(BaseModel):
    source: str
    target: str
    match_case: bool = False


class ProcessOptions(BaseModel):
    language_hint: Optional[str] = None
    translation_mode: str = "natural"
    glossary: List[GlossaryEntry] = []
    preprocess: bool = True
    return_preview: bool = True
