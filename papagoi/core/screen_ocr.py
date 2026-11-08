from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import numpy as np


class ScreenOCR:
    def __init__(self, model_dir: str | None = None):
        try:
            from rapidocr_onnxruntime import RapidOCR
        except ImportError as exc:
            raise RuntimeError(
                "Chưa cài rapidocr-onnxruntime. Cài dependencies trước khi chạy."
            ) from exc

        if model_dir:
            directory = Path(model_dir)
            if not directory.is_dir():
                raise RuntimeError(f"Không tìm thấy thư mục model OCR: {directory}")
            self.engine = RapidOCR(
                det_model_path=str(directory / "det.onnx"),
                cls_model_path=str(directory / "cls.onnx"),
                rec_model_path=str(directory / "rec.onnx"),
            )
        else:
            self.engine = RapidOCR()

    def recognize(self, image: np.ndarray) -> str:
        result, _elapsed = self.engine(image)
        if not result:
            return ""
        lines: list[str] = []
        for item in result:
            if len(item) >= 2 and item[1]:
                lines.append(str(item[1]).strip())
        return "\n".join(line for line in lines if line)


def normalize_ocr_text(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def is_repeated_text(previous: str, current: str) -> bool:
    return normalize_ocr_text(previous).casefold() == normalize_ocr_text(
        current
    ).casefold()
