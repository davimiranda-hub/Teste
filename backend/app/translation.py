from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Iterable, List

import httpx

from .models import GlossaryEntry, TranslationBlock

logger = logging.getLogger(__name__)


@dataclass
class TranslationConfig:
    mode: str
    source_language: str
    target_language: str


class BaseTranslator:
    name = "base"

    def translate(self, blocks: Iterable[str], config: TranslationConfig, glossary: List[GlossaryEntry]) -> List[TranslationBlock]:
        raise NotImplementedError


class LibreTranslateTranslator(BaseTranslator):
    name = "libretranslate"

    def __init__(self, base_url: str) -> None:
        self._base_url = base_url.rstrip("/")

    def translate(self, blocks: Iterable[str], config: TranslationConfig, glossary: List[GlossaryEntry]) -> List[TranslationBlock]:
        translated_blocks: List[TranslationBlock] = []
        for index, block in enumerate(blocks):
            payload = {
                "q": block,
                "source": config.source_language,
                "target": config.target_language,
                "format": "text",
            }
            response = httpx.post(f"{self._base_url}/translate", json=payload, timeout=60)
            response.raise_for_status()
            translated = response.json().get("translatedText", "")
            translated_blocks.append(
                TranslationBlock(
                    id=f"t{index}",
                    original=block,
                    translated=_apply_glossary(translated, glossary),
                    confidence=None,
                )
            )
        return translated_blocks


class MockTranslator(BaseTranslator):
    name = "mock"

    def translate(self, blocks: Iterable[str], config: TranslationConfig, glossary: List[GlossaryEntry]) -> List[TranslationBlock]:
        translated_blocks: List[TranslationBlock] = []
        for index, block in enumerate(blocks):
            translated = block if config.source_language.startswith("pt") else f"[PT-BR] {block}"
            translated_blocks.append(
                TranslationBlock(
                    id=f"t{index}",
                    original=block,
                    translated=_apply_glossary(translated, glossary),
                    confidence=None,
                )
            )
        return translated_blocks


class TranslatorService:
    def __init__(self, libretranslate_url: str | None = None) -> None:
        if libretranslate_url:
            self._translator: BaseTranslator = LibreTranslateTranslator(libretranslate_url)
        else:
            logger.warning("LibreTranslate not configured. Using mock translator.")
            self._translator = MockTranslator()

    @property
    def name(self) -> str:
        return self._translator.name

    def translate(self, blocks: Iterable[str], config: TranslationConfig, glossary: List[GlossaryEntry]) -> List[TranslationBlock]:
        return self._translator.translate(blocks, config, glossary)


def _apply_glossary(text: str, glossary: List[GlossaryEntry]) -> str:
    result = text
    for entry in glossary:
        if entry.match_case:
            result = result.replace(entry.source, entry.target)
        else:
            result = result.replace(entry.source, entry.target)
    return result
