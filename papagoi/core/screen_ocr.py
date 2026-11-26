from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import numpy as np

_SENTENCE_ENDINGS = (".", "!", "?", "。", "！", "？", ":", ";")
_BULLET_PREFIXES = ("-", "•", "*", "+", "▪", "–", "—")


def _is_cjk(char: str) -> bool:
    code = ord(char)
    return (
        0x3040 <= code <= 0x30FF  # Hiragana / Katakana
        or 0x4E00 <= code <= 0x9FFF  # CJK Unified
        or 0xAC00 <= code <= 0xD7AF  # Hangul
    )


def _join_tokens(tokens: list[str]) -> str:
    if not tokens:
        return ""
    out = tokens[0]
    for token in tokens[1:]:
        if not token:
            continue
        if token[0] in ",.!?;:)]}%" or (
            out and _is_cjk(out[-1]) and _is_cjk(token[0])
        ):
            out += token
        else:
            out += " " + token
    return out


def _box_metrics(box: Any) -> tuple[float, float, float, float] | None:
    try:
        xs = [float(pt[0]) for pt in box]
        ys = [float(pt[1]) for pt in box]
    except (TypeError, ValueError, IndexError):
        return None
    if len(xs) < 2 or len(ys) < 2:
        return None
    x_min = min(xs)
    y_min = min(ys)
    y_max = max(ys)
    height = max(1.0, y_max - y_min)
    y_center = (y_min + y_max) / 2.0
    return x_min, y_min, y_max, height


def extract_ocr_text(result: Any) -> str:
    """Group RapidOCR detections into reading lines and merge wrapped subtitle lines."""
    if not result:
        return ""

    entries: list[tuple[float, float, float, float, str]] = []
    fallback_lines: list[str] = []

    for item in result:
        if len(item) < 2 or not item[1]:
            continue
        text = str(item[1]).strip()
        if not text:
            continue
        metrics = _box_metrics(item[0])
        if metrics is None:
            fallback_lines.append(text)
        else:
            x_min, y_min, y_max, height = metrics
            entries.append((x_min, y_min, y_max, height, text))

    if not entries:
        return "\n".join(fallback_lines)

    # Sort top-to-bottom by vertical center, then left-to-right
    entries.sort(key=lambda e: ((e[1] + e[2]) / 2.0, e[0]))

    # Group boxes belonging to the same visual horizontal line
    visual_lines: list[list[tuple[float, float, float, float, str]]] = []
    for entry in entries:
        _, y_min, y_max, height, _ = entry
        y_center = (y_min + y_max) / 2.0
        if not visual_lines:
            visual_lines.append([entry])
            continue
        current = visual_lines[-1]
        cur_y_center = sum((e[1] + e[2]) / 2.0 for e in current) / len(current)
        cur_height = sum(e[3] for e in current) / len(current)
        if abs(y_center - cur_y_center) <= max(cur_height, height) * 0.6:
            current.append(entry)
        else:
            visual_lines.append([entry])

    merged_lines: list[tuple[float, float, float, str]] = []
    for group in visual_lines:
        group.sort(key=lambda e: e[0])
        line_text = _join_tokens([e[4] for e in group])
        line_y_min = min(e[1] for e in group)
        line_y_max = max(e[2] for e in group)
        line_height = max(1.0, sum(e[3] for e in group) / len(group))
        merged_lines.append((line_y_min, line_y_max, line_height, line_text))

    # Merge wrapped subtitle/paragraph lines that belong to the same sentence
    paragraphs: list[str] = [merged_lines[0][3]]
    prev_y_max = merged_lines[0][1]
    prev_height = merged_lines[0][2]

    for y_min, y_max, height, text in merged_lines[1:]:
        vertical_gap = y_min - prev_y_max
        prev_text = paragraphs[-1]
        is_bullet = text.startswith(_BULLET_PREFIXES) or bool(
            re.match(r"^\d+[\.)]\s+", text)
        )
        ends_sentence = prev_text.endswith(_SENTENCE_ENDINGS)
        if not ends_sentence and not is_bullet and vertical_gap <= max(prev_height, height) * 1.2:
            paragraphs[-1] = _join_tokens([prev_text, text])
        else:
            paragraphs.append(text)
        prev_y_max = y_max
        prev_height = height

    if fallback_lines:
        paragraphs.extend(fallback_lines)
    return "\n".join(line for line in paragraphs if line)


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
        return extract_ocr_text(result)


def normalize_ocr_text(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def is_repeated_text(previous: str, current: str) -> bool:
    return normalize_ocr_text(previous).casefold() == normalize_ocr_text(
        current
    ).casefold()
