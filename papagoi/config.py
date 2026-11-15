from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any


APP_DATA_DIR = Path(
    os.environ.get("LOCALAPPDATA", str(Path.home() / "AppData" / "Local"))
) / "Papagoi"
CONFIG_PATH = APP_DATA_DIR / "config.json"
DATABASE_PATH = APP_DATA_DIR / "vocab_and_cache.db"
DEFAULT_WHISPER_MODEL = Path(__file__).resolve().parents[1] / "models" / "whisper"

DEFAULT_CONFIG: dict[str, Any] = {
    "source_language": "en",
    "target_language": "vi",
    "mode": "screen",
    "roi": None,
    "overlay_opacity": 0.88,
    "overlay_show_source": True,
    "overlay_font_size": 18,
    "overlay_pinned": True,
    "overlay_text_shadow": False,
    "whisper_model_path": str(DEFAULT_WHISPER_MODEL),
    "whisper_compute_type": "int8",
    "capture_interval_ms": 900,
}


def load_config(path: Path = CONFIG_PATH) -> dict[str, Any]:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        save_config(DEFAULT_CONFIG, path)
        return dict(DEFAULT_CONFIG)

    try:
        saved = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"Không đọc được cấu hình {path}: {exc}") from exc
    if not isinstance(saved, dict):
        raise RuntimeError(f"Cấu hình {path} phải là một JSON object.")
    return {**DEFAULT_CONFIG, **saved}


def save_config(config: dict[str, Any], path: Path = CONFIG_PATH) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = path.with_suffix(".json.tmp")
    try:
        temporary_path.write_text(
            json.dumps(config, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        temporary_path.replace(path)
    except OSError as exc:
        raise RuntimeError(f"Không lưu được cấu hình {path}: {exc}") from exc
