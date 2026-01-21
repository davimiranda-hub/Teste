from __future__ import annotations

import io
from dataclasses import dataclass

from PIL import Image

from app.models import ProcessOptions
from app.pipeline import process_document


@dataclass
class DummyOCRResult:
    text: str
    blocks: list
    mean_confidence: float
    width: int
    height: int


class DummyOCRService:
    engine_name = "dummy"

    def run(self, image, lang, page_number, return_preview):
        class DummyPage:
            def __init__(self) -> None:
                self.ocr = DummyOCRResult(
                    text="漢字 測試",
                    blocks=[],
                    mean_confidence=0.9,
                    width=100,
                    height=100,
                )
                self.preview_data_url = None

        return DummyPage()


class DummyTranslatorService:
    name = "dummy"

    def translate(self, blocks, config, glossary):
        from app.models import TranslationBlock

        return [
            TranslationBlock(id="t0", original=blocks[0], translated="[PT-BR] 漢字 測試", confidence=0.8)
        ]


def test_process_document_image() -> None:
    options = ProcessOptions(language_hint="zh-Hant", translation_mode="natural")
    dummy_ocr = DummyOCRService()
    dummy_translator = DummyTranslatorService()
    buffer = io.BytesIO()
    Image.new("RGB", (10, 10), color="white").save(buffer, format="PNG")
    result = process_document(
        file_bytes=buffer.getvalue(),
        filename="sample.png",
        options=options,
        ocr_service=dummy_ocr,
        translator_service=dummy_translator,
    )

    assert result.result.detected_language == "zh-Hant"
    assert result.result.pages[0].text == "漢字 測試"
    assert result.result.translation.blocks[0].translated.startswith("[PT-BR]")
