import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QTextCursor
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

    assert overlay.testAttribute(Qt.WidgetAttribute.WA_AlwaysShowToolTips)
    assert "Giảm cỡ chữ" in overlay.smaller_button.toolTip()
    assert "Tăng cỡ chữ" in overlay.larger_button.toolTip()
    assert "font-size: 18pt;" in overlay.translation_view.styleSheet()

    overlay.source_button.click()
    overlay.smaller_button.click()
    overlay.shadow_button.click()
    overlay.pin_button.click()
    overlay.opacity_slider.setValue(72)

    assert overlay.source_view.isHidden()
    assert overlay.translation_view.font().pointSize() == 17
    assert "font-size: 17pt;" in overlay.translation_view.styleSheet()
    assert "font-size: 13pt;" in overlay.source_view.styleSheet()
    assert overlay._shadow_effect.isEnabled()
    assert overlay._background_opacity == 0.72
    assert not overlay._pinned
    assert {"overlay_show_source": False} in saved_preferences
    assert {"overlay_font_size": 17} in saved_preferences
    assert {"overlay_text_shadow": True} in saved_preferences
    assert {"overlay_pinned": False} in saved_preferences
    assert {"overlay_opacity": 0.72} in saved_preferences

    overlay.larger_button.click()
    assert overlay.translation_view.font().pointSize() == 18
    assert "font-size: 18pt;" in overlay.translation_view.styleSheet()

    overlay.close()
    app.processEvents()


def test_overlay_auto_fits_height_to_text_content() -> None:
    app = QApplication.instance() or QApplication([])
    overlay = SelectionOverlay({"overlay_show_source": False, "overlay_font_size": 16})
    overlay.set_translation("short", "Một dòng ngắn.")
    short_height = overlay.height()

    long_text = "\n".join(f"Dòng dịch thử nghiệm thứ {i} với nội dung dài hơn." for i in range(6))
    overlay.set_translation("long source", long_text)
    tall_height = overlay.height()

    assert tall_height > short_height

    overlay.set_translation("short", "Ngắn lại.")
    shrunk_height = overlay.height()
    assert shrunk_height < tall_height

    overlay.close()
    app.processEvents()


def test_overlay_save_button_saves_selection_or_full_source() -> None:
    app = QApplication.instance() or QApplication([])
    overlay = SelectionOverlay()
    saved_terms: list[str] = []
    overlay.save_requested.connect(saved_terms.append)

    assert not overlay.save_button.isEnabled()

    overlay.set_translation("good morning everyone", "chào buổi sáng mọi người")
    assert overlay.save_button.isEnabled()

    overlay.save_button.click()
    assert saved_terms == ["good morning everyone"]

    cursor = overlay.source_view.textCursor()
    cursor.setPosition(5)
    cursor.setPosition(12, QTextCursor.MoveMode.KeepAnchor)
    overlay.source_view.setTextCursor(cursor)
    overlay.save_button.click()
    assert saved_terms == ["good morning everyone", "morning"]

    overlay.close()
    app.processEvents()
