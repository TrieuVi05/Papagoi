from __future__ import annotations

from pathlib import Path

import numpy as np


class OfflineSpeechRecognizer:
    def __init__(
        self,
        model_path: str | Path,
        compute_type: str = "int8",
        device: str = "cpu",
    ):
        model_dir = Path(model_path)
        if not model_dir.is_dir():
            raise RuntimeError(
                f"Không tìm thấy model Whisper cục bộ: {model_dir}. "
                "Đặt model đã chuẩn bị vào đúng thư mục; Papagoi không tự tải model."
            )
        try:
            from faster_whisper import WhisperModel
        except ImportError as exc:
            raise RuntimeError(
                "Chưa cài faster-whisper. Cài dependencies trước khi chạy."
            ) from exc
        self.model = WhisperModel(
            str(model_dir), device=device, compute_type=compute_type
        )

    def transcribe(self, audio: np.ndarray, language: str) -> str:
        if audio.size == 0:
            return ""
        segments, _info = self.model.transcribe(
            audio.astype(np.float32, copy=False),
            language=language,
            vad_filter=True,
        )
        return " ".join(segment.text.strip() for segment in segments).strip()
