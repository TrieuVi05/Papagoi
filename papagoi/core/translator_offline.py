from __future__ import annotations

from papagoi.storage.db import Database


class OfflineTranslator:
    def __init__(self, database: Database):
        self.database = database

    def translate(self, text: str, source_language: str, target_language: str) -> str:
        cleaned = text.strip()
        if not cleaned:
            return ""
        if source_language == target_language:
            return cleaned

        cached = self.database.get_cached_translation(
            cleaned, source_language, target_language
        )
        if cached is not None:
            return cached

        try:
            import argostranslate.translate
        except ImportError as exc:
            raise RuntimeError(
                "Chưa cài argostranslate. Cài dependencies trước khi chạy Papagoi."
            ) from exc

        languages = argostranslate.translate.get_installed_languages()
        source = next((lang for lang in languages if lang.code == source_language), None)
        target = next((lang for lang in languages if lang.code == target_language), None)
        if source is None or target is None:
            raise RuntimeError(
                "Thiếu gói ngôn ngữ Argos cục bộ cho "
                f"{source_language} → {target_language}. "
                "Cài gói dịch trước khi ngắt mạng."
            )

        translation = source.get_translation(target)
        if translation is None:
            raise RuntimeError(
                f"Argos không có cặp dịch {source_language} → {target_language}."
            )
        translated = translation.translate(cleaned)
        if not translated:
            raise RuntimeError("Argos trả về bản dịch rỗng.")
        self.database.cache_translation(
            cleaned, source_language, target_language, translated
        )
        return translated
