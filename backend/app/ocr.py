from __future__ import annotations

import base64
import io
import logging
from dataclasses import dataclass
from typing import List, Optional, Tuple

from PIL import Image, ImageOps

from .models import BoundingBox, OCRBlock

logger = logging.getLogger(__name__)


@dataclass
class OCRResult:
    text: str
    blocks: List[OCRBlock]
    mean_confidence: float
    width: int
    height: int


def _image_to_data_url(image: Image.Image) -> str:
    buffered = io.BytesIO()
    image.save(buffered, format="PNG")
    encoded = base64.b64encode(buffered.getvalue()).decode("utf-8")
    return f"data:image/png;base64,{encoded}"


def preprocess_image(image: Image.Image) -> Image.Image:
    grayscale = ImageOps.grayscale(image)
    enhanced = ImageOps.autocontrast(grayscale)
    return enhanced


def detect_chinese_variant(text: str) -> str:
    simplified_markers = set("汉龙马风云国东业广")
    traditional_markers = set("漢龍馬風雲國東業廣")
    simplified_count = sum(1 for char in text if char in simplified_markers)
    traditional_count = sum(1 for char in text if char in traditional_markers)
    if simplified_count > traditional_count:
        return "zh-Hans"
    if traditional_count > simplified_count:
        return "zh-Hant"
    return "zh"


class BaseOCREngine:
    name = "base"

    def ocr_image(self, image: Image.Image, lang: str, page_number: int) -> OCRResult:
        raise NotImplementedError


class PaddleOCREngine(BaseOCREngine):
    name = "paddleocr"

    def __init__(self) -> None:
        try:
            from paddleocr import PaddleOCR
        except ImportError as exc:
            raise RuntimeError("PaddleOCR not installed") from exc
        self._ocr = PaddleOCR(use_angle_cls=True, lang="ch")

    def ocr_image(self, image: Image.Image, lang: str, page_number: int) -> OCRResult:
        result = self._ocr.ocr(image, cls=True)
        blocks: List[OCRBlock] = []
        texts = []
        confidences = []
        width, height = image.size
        for line in result[0]:
            box, info = line
            text, confidence = info
            x_coords = [point[0] for point in box]
            y_coords = [point[1] for point in box]
            bbox = BoundingBox(
                x0=min(x_coords),
                y0=min(y_coords),
                x1=max(x_coords),
                y1=max(y_coords),
            )
            block = OCRBlock(
                id=f"p{page_number}-b{len(blocks)}",
                text=text,
                bbox=bbox,
                confidence=float(confidence),
                page_number=page_number,
            )
            blocks.append(block)
            texts.append(text)
            confidences.append(float(confidence))
        mean_confidence = sum(confidences) / len(confidences) if confidences else 0.0
        return OCRResult(
            text="\n".join(texts),
            blocks=blocks,
            mean_confidence=mean_confidence,
            width=width,
            height=height,
        )


class TesseractOCREngine(BaseOCREngine):
    name = "tesseract"

    def __init__(self) -> None:
        try:
            import pytesseract  # noqa: F401
        except ImportError as exc:
            raise RuntimeError("pytesseract not installed") from exc

    def ocr_image(self, image: Image.Image, lang: str, page_number: int) -> OCRResult:
        import pytesseract

        data = pytesseract.image_to_data(image, lang="chi_sim+chi_tra", output_type=pytesseract.Output.DICT)
        blocks: List[OCRBlock] = []
        texts = []
        confidences = []
        width, height = image.size
        for idx, text in enumerate(data["text"]):
            if not text.strip():
                continue
            confidence = float(data["conf"][idx]) / 100.0 if data["conf"][idx] != "-1" else 0.0
            bbox = BoundingBox(
                x0=float(data["left"][idx]),
                y0=float(data["top"][idx]),
                x1=float(data["left"][idx] + data["width"][idx]),
                y1=float(data["top"][idx] + data["height"][idx]),
            )
            block = OCRBlock(
                id=f"p{page_number}-b{len(blocks)}",
                text=text,
                bbox=bbox,
                confidence=confidence,
                page_number=page_number,
            )
            blocks.append(block)
            texts.append(text)
            confidences.append(confidence)
        mean_confidence = sum(confidences) / len(confidences) if confidences else 0.0
        return OCRResult(
            text="\n".join(texts),
            blocks=blocks,
            mean_confidence=mean_confidence,
            width=width,
            height=height,
        )


class OCRFactory:
    def __init__(self) -> None:
        self._engine = self._init_engine()

    def _init_engine(self) -> BaseOCREngine:
        try:
            return PaddleOCREngine()
        except Exception as exc:  # noqa: BLE001
            logger.warning("Falling back to Tesseract OCR: %s", exc)
            return TesseractOCREngine()

    @property
    def engine_name(self) -> str:
        return self._engine.name

    def ocr_image(self, image: Image.Image, lang: str, page_number: int) -> OCRResult:
        return self._engine.ocr_image(image, lang, page_number)


@dataclass
class OCRPageResult:
    ocr: OCRResult
    preview_data_url: Optional[str]


class OCRService:
    def __init__(self) -> None:
        self._factory = OCRFactory()

    @property
    def engine_name(self) -> str:
        return self._factory.engine_name

    def run(self, image: Image.Image, lang: str, page_number: int, return_preview: bool) -> OCRPageResult:
        processed = preprocess_image(image)
        ocr_result = self._factory.ocr_image(processed, lang, page_number)
        preview_data_url = _image_to_data_url(image) if return_preview else None
        return OCRPageResult(ocr=ocr_result, preview_data_url=preview_data_url)
