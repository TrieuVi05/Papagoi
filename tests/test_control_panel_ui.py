import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication

from papagoi.ui import control_panel as control_panel_module
from papagoi.ui.control_panel import ControlPanel


def test_compact_panel_swaps_languages_without_voice_mode(tmp_path, monkeypatch) -> None:
    app = QApplication.instance() or QApplication([])
    monkeypatch.setattr(control_panel_module, "CONFIG_PATH", tmp_path / "config.json")
    monkeypatch.setattr(
        control_panel_module, "DATABASE_PATH", tmp_path / "vocab_and_cache.db"
    )

    panel = ControlPanel()
    panel.show()
    app.processEvents()

    assert panel.width() == 510
    assert (panel.windowFlags() & Qt.WindowType.WindowType_Mask) == Qt.WindowType.Window
    assert not hasattr(panel, "voice_mode_button")
    assert not hasattr(panel, "screen_mode_button")
    assert not panel.pick_roi_button.isHidden()

    panel.swap_languages()
    assert panel.source_combo.currentData() == "vi"
    assert panel.target_combo.currentData() == "en"

    panel.close()
    app.processEvents()


def test_panel_ignores_legacy_voice_config_keys(tmp_path, monkeypatch) -> None:
    app = QApplication.instance() or QApplication([])
    config_path = tmp_path / "config.json"
    config_path.write_text(
        '{"mode": "voice", "whisper_model_path": "models/whisper", "whisper_compute_type": "int8"}',
        encoding="utf-8",
    )
    monkeypatch.setattr(control_panel_module, "CONFIG_PATH", config_path)
    monkeypatch.setattr(
        control_panel_module, "DATABASE_PATH", tmp_path / "vocab_and_cache.db"
    )

    panel = ControlPanel()
    panel.show()
    app.processEvents()

    assert not panel.pick_roi_button.isHidden()
    assert panel.pick_roi_button.isEnabled()

    panel.close()
    app.processEvents()

    saved = config_path.read_text(encoding="utf-8")
    assert "whisper_model_path" not in saved
    assert '"mode"' not in saved
