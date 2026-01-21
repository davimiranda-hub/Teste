from app.models import GlossaryEntry
from app.translation import MockTranslator, TranslationConfig


def test_mock_translator_applies_glossary() -> None:
    translator = MockTranslator()
    config = TranslationConfig(mode="natural", source_language="zh-Hans", target_language="pt-BR")
    glossary = [GlossaryEntry(source="漢字", target="Hanzi")]
    result = translator.translate(["漢字 測試"], config, glossary)
    assert "Hanzi" in result[0].translated
