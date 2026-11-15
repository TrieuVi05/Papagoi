import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtWidgets import QApplication

from papagoi.ui import control_panel as control_panel_module
from papagoi.ui.control_panel import ControlPanel


def test_compact_panel_swaps_languages_and_toggles_modes(tmp_path, monkeypatch) -> None:
    app = QApplication.instance() or QApplication([])
    monkeypatch.setattr(control_panel_module, "CONFIG_PATH", tmp_path / "config.json")
    monkeypatch.setattr(
        control_panel_module, "DATABASE_PATH", tmp_path / "vocab_and_cache.db"
    )

    panel = ControlPanel()
    panel.show()
    app.processEvents()

    assert panel.width() == 510
    assert panel._mode_code() == "screen"
    assert not panel.pick_roi_button.isHidden()

    panel.swap_languages()
    assert panel.source_combo.currentData() == "vi"
    assert panel.target_combo.currentData() == "en"

    panel._set_mode("voice")
    assert panel._mode_code() == "voice"
    assert panel.pick_roi_button.isHidden()
    panel._set_mode("screen")
    assert not panel.pick_roi_button.isHidden()

    panel.close()
    app.processEvents()

