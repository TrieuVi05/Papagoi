import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtWidgets import QApplication

from papagoi.ui.overlay_window import SelectionOverlay


def test_overlay_controls_update_visibility_style_and_preferences() -> None:
    app = QApplication.instance() or QApplication([])
    overlay = SelectionOverlay(
        {
            "overlay_opacity": 0.88,
            "overlay_font_size": 18,
            "overlay_pinned": True,
            "overlay_show_source": True,
            "overlay_text_shadow": False,
        }
    )
    saved_preferences: list[dict] = []
    overlay.preferences_changed.connect(saved_preferences.append)

    overlay.source_button.click()
    overlay.smaller_button.click()
    overlay.shadow_button.click()
    overlay.pin_button.click()
    overlay.opacity_slider.setValue(72)

    assert overlay.source_view.isHidden()
    assert overlay.translation_view.font().pointSize() == 17
    assert overlay._shadow_effect.isEnabled()
    assert overlay._background_opacity == 0.72
    assert not overlay._pinned
    assert {"overlay_show_source": False} in saved_preferences
    assert {"overlay_font_size": 17} in saved_preferences
    assert {"overlay_text_shadow": True} in saved_preferences
    assert {"overlay_pinned": False} in saved_preferences
    assert {"overlay_opacity": 0.72} in saved_preferences

    overlay.close()
    app.processEvents()

