from __future__ import annotations

from papagoi.storage.db import Database


def _ensure_offline_stanza() -> None:
    """Prevent argostranslate's Stanza sentencizer from fetching resources over HTTPS."""
    try:
        import stanza
        from argostranslate import sbd, settings
    except ImportError:
        return

    if getattr(sbd.StanzaSentencizer, "_papagoi_offline_patched", False):
        return

    def _offline_lazy_pipeline(self):
        if self.stanza_pipeline is None:
            self.stanza_pipeline = stanza.Pipeline(
                lang=self.stanza_lang_code,
                dir=str(self.pkg.package_path / "stanza"),
                processors="tokenize",
                use_gpu=settings.device == "cuda",
                logging_level="WARNING",
                download_method=None,
            )
        return self.stanza_pipeline

    sbd.StanzaSentencizer.lazy_pipeline = _offline_lazy_pipeline
    sbd.StanzaSentencizer._papagoi_offline_patched = True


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

        _ensure_offline_stanza()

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
