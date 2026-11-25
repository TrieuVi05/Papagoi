from __future__ import annotations

from PyQt6.QtCore import QEvent, QRect, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QColor, QGuiApplication, QPainter, QPen
from PyQt6.QtWidgets import (
    QDialog,
    QFrame,
    QGraphicsDropShadowEffect,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizeGrip,
    QSlider,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

from papagoi.ui.theme import CARD_STYLESHEET


class RegionSelector(QDialog):
    region_selected = pyqtSignal(int, int, int, int)

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        screen = QGuiApplication.primaryScreen()
        if screen is None:
            raise RuntimeError("Không tìm thấy màn hình để chọn vùng OCR.")
        self._geometry = screen.geometry()
        self._scale = screen.devicePixelRatio()
        self._start = None
        self._current = None
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setGeometry(self._geometry)
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Dialog
        )
        self.setWindowModality(Qt.WindowModality.ApplicationModal)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setCursor(Qt.CursorShape.CrossCursor)

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self.raise_()
        self.activateWindow()
        self.setFocus()

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._start = event.position().toPoint()
            self._current = self._start
            self.update()

    def mouseMoveEvent(self, event) -> None:
        if self._start is not None:
            self._current = event.position().toPoint()
            self.update()

    def mouseReleaseEvent(self, event) -> None:
        if (
            event.button() != Qt.MouseButton.LeftButton
            or self._start is None
            or self._current is None
        ):
            return
        selection = self._selection_rect()
        if selection.width() < 12 or selection.height() < 12:
            self._start = None
            self._current = None
            self.update()
            return
        logical_rect = selection.translated(self._geometry.topLeft())
        self.region_selected.emit(
            round((logical_rect.x() - self._geometry.x()) * self._scale),
            round((logical_rect.y() - self._geometry.y()) * self._scale),
            round(logical_rect.width() * self._scale),
            round(logical_rect.height() * self._scale),
        )
        self.accept()

    def keyPressEvent(self, event) -> None:
        if event.key() == Qt.Key.Key_Escape:
            self.reject()
            return
        super().keyPressEvent(event)

    def paintEvent(self, event) -> None:
        super().paintEvent(event)
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor(0, 0, 0, 65))
        painter.setPen(QColor(255, 255, 255, 230))
        painter.drawText(
            self.rect().adjusted(24, 24, -24, -24),
            Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignHCenter,
            "KÉO CHUỘT TRÁI ĐỂ CHỌN VÙNG PHỤ ĐỀ  •  NHẤN ESC ĐỂ HỦY",
        )
        if self._start is not None and self._current is not None:
            painter.fillRect(self._selection_rect(), QColor(0, 200, 120, 35))
            pen = QPen(Qt.GlobalColor.red, 2)
            painter.setPen(pen)
            painter.drawRect(self._selection_rect())

    def _selection_rect(self):
        if self._start is None or self._current is None:
            return QRect()
        return QRect(self._start, self._current).normalized()


class TranslationOverlay(QWidget):
    save_requested = pyqtSignal(str)
    close_requested = pyqtSignal()
    opacity_changed = pyqtSignal(float)
    preferences_changed = pyqtSignal(dict)

    def __init__(self, config: dict | None = None):
        super().__init__()
        config = config or {}
        self.setWindowTitle("Papagoi — Bản dịch")
        self.setWindowFlags(
            Qt.WindowType.Tool
            | Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_AlwaysShowToolTips, True)
        self.setMinimumSize(380, 180)
        self.resize(500, 260)
        self._background_opacity = float(config.get("overlay_opacity", 0.88))
        self._font_size = int(config.get("overlay_font_size", 18))
        self._pinned = bool(config.get("overlay_pinned", True))
        self._show_source = bool(config.get("overlay_show_source", True))
        self._text_shadow = bool(config.get("overlay_text_shadow", False))
        self._drag_position = None
        screen = QGuiApplication.primaryScreen()
        if screen is not None:
            area = screen.availableGeometry()
            self.move(area.right() - self.width() - 24, area.top() + 24)
        self._source_text = ""

        self.card = QFrame(self)
        self.card.setObjectName("GlassCard")
        self.card.setStyleSheet(CARD_STYLESHEET % self._opacity_alpha())
        self.card.setMouseTracking(True)

        self.top_bar = QWidget(self.card)
        self.top_bar.setObjectName("OverlayToolbar")
        self.top_bar.setAttribute(Qt.WidgetAttribute.WA_AlwaysShowToolTips, True)
        toolbar = QVBoxLayout(self.top_bar)
        toolbar.setContentsMargins(0, 0, 0, 4)
        toolbar.setSpacing(6)

        toolbar_header = QFrame()
        toolbar_header.setObjectName("OverlayToolbarHeader")
        header_layout = QVBoxLayout(toolbar_header)
        header_layout.setContentsMargins(0, 0, 0, 0)
        header_layout.setSpacing(6)
        self.pin_button = self._icon_button("⌖", "Luôn nổi trên các cửa sổ khác", checkable=True)
        self.pin_button.setChecked(self._pinned)
        self.pin_button.toggled.connect(self._set_pinned)
        self.opacity_slider = QSlider(Qt.Orientation.Horizontal)
        self.opacity_slider.setAttribute(Qt.WidgetAttribute.WA_AlwaysShowToolTips, True)
        self.opacity_slider.setRange(50, 100)
        self.opacity_slider.setFixedWidth(78)
        self.opacity_slider.setValue(round(self._background_opacity * 100))
        self.opacity_slider.setToolTip("Độ đậm nền overlay")
        self.opacity_slider.valueChanged.connect(self._set_opacity)
        self.source_button = self._icon_button("SRC", "Hiện/ẩn văn bản nguồn")
        self.source_button.setCheckable(True)
        self.source_button.setChecked(self._show_source)
        self.source_button.toggled.connect(self._toggle_source)
        self.smaller_button = self._icon_button("A−", "Giảm cỡ chữ")
        self.smaller_button.clicked.connect(lambda: self._change_font_size(-1))
        self.larger_button = self._icon_button("A+", "Tăng cỡ chữ")
        self.larger_button.clicked.connect(lambda: self._change_font_size(1))
        self.shadow_button = self._icon_button("◐", "Bật/tắt đổ bóng tăng tương phản chữ")
        self.shadow_button.setCheckable(True)
        self.shadow_button.setChecked(self._text_shadow)
        self.shadow_button.toggled.connect(self._toggle_shadow)
        self.close_button = self._icon_button("×", "Ẩn overlay và dừng quét")
        self.close_button.clicked.connect(lambda: self.close_requested.emit())

        control_row = QHBoxLayout()
        control_row.setContentsMargins(0, 0, 0, 0)
        control_row.setSpacing(5)
        control_row.addWidget(self.pin_button)
        control_row.addWidget(self.opacity_slider)
        control_row.addStretch(1)
        control_row.addWidget(self.source_button)
        control_row.addWidget(self.smaller_button)
        control_row.addWidget(self.larger_button)
        control_row.addWidget(self.shadow_button)
        control_row.addWidget(self.close_button)
        header_layout.addLayout(control_row)
        toolbar.addWidget(toolbar_header)
        self.top_bar.hide()

        self.source_label = QLabel("VĂN BẢN NGUỒN")
        self.source_label.setObjectName("SectionLabel")
        self.source_view = QTextBrowser()
        self.source_view.setObjectName("SourceText")
        self.source_view.setAttribute(Qt.WidgetAttribute.WA_AlwaysShowToolTips, True)
        self.source_view.setReadOnly(True)
        self.source_view.setMaximumHeight(92)
        self.source_view.setVerticalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAsNeeded
        )
        self.source_view.setPlaceholderText(
            "Bôi đen từ/cụm từ rồi bấm “+ Lưu từ” hoặc nhấp chuột phải"
        )
        self.source_view.setToolTip(
            "Bôi đen từ để lưu riêng; giữ Alt rồi kéo để di chuyển overlay"
        )
        self.source_view.setContextMenuPolicy(
            Qt.ContextMenuPolicy.CustomContextMenu
        )
        self.source_view.customContextMenuRequested.connect(
            lambda position: self._show_text_menu(self.source_view, position)
        )
        self.translation_label = QLabel("BẢN DỊCH")
        self.translation_label.setObjectName("SectionLabel")
        self.translation_view = QTextBrowser(self.card)
        self.translation_view.setObjectName("TranslationText")
        self.translation_view.setAttribute(Qt.WidgetAttribute.WA_AlwaysShowToolTips, True)
        self.translation_view.setReadOnly(True)
        self.translation_view.setToolTip(
            "Giữ Alt rồi kéo để di chuyển overlay"
        )
        self.translation_view.setFrameShape(QFrame.Shape.NoFrame)
        self._shadow_effect = QGraphicsDropShadowEffect(self.translation_view)
        self._shadow_effect.setBlurRadius(7)
        self._shadow_effect.setOffset(0, 1)
        self._shadow_effect.setColor(QColor(0, 0, 0, 220))
        self.translation_view.setGraphicsEffect(self._shadow_effect)
        self._apply_text_shadow()
        self._apply_font_size()

        self.footer_hint = QLabel("Bôi đen từ nguồn để lưu riêng, hoặc bấm Lưu từ")
        self.footer_hint.setObjectName("MutedText")
        self.footer_hint.setStyleSheet("QLabel { color: #A1A1AA; font-size: 11px; }")
        self.save_button = QPushButton("+ Lưu từ")
        self.save_button.setObjectName("OverlaySaveButton")
        self.save_button.setAttribute(Qt.WidgetAttribute.WA_AlwaysShowToolTips, True)
        self.save_button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.save_button.setToolTip(
            "Lưu từ/cụm từ đang bôi đen trong văn bản nguồn (hoặc cả câu) vào Sổ từ"
        )
        self.save_button.setEnabled(False)
        self.save_button.clicked.connect(self._save_current_vocabulary)
        self.size_grip = QSizeGrip(self)
        self.size_grip.setAttribute(Qt.WidgetAttribute.WA_AlwaysShowToolTips, True)
        self.size_grip.setFixedSize(14, 14)
        self.size_grip.setToolTip("Kéo góc này để đổi kích thước khung dịch")

        footer_row = QHBoxLayout()
        footer_row.setContentsMargins(0, 2, 0, 0)
        footer_row.setSpacing(8)
        footer_row.addWidget(self.footer_hint, 1)
        footer_row.addWidget(self.save_button)
        footer_row.addWidget(self.size_grip, 0, Qt.AlignmentFlag.AlignBottom)

        self.card_layout = QVBoxLayout(self.card)
        self.card_layout.setContentsMargins(16, 12, 16, 10)
        self.card_layout.setSpacing(7)
        self.card_layout.addWidget(self.top_bar)
        self.card_layout.addWidget(self.source_label)
        self.card_layout.addWidget(self.source_view)
        self.card_layout.addWidget(self.translation_label)
        self.card_layout.addWidget(self.translation_view, 1)
        self.card_layout.addLayout(footer_row)

        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(0, 0, 0, 0)
        outer_layout.addWidget(self.card)

        self._save_feedback_timer = QTimer(self)
        self._save_feedback_timer.setSingleShot(True)
        self._save_feedback_timer.setInterval(1400)
        self._save_feedback_timer.timeout.connect(self._reset_save_button_label)

        self.hide_toolbar_timer = QTimer(self)
        self.hide_toolbar_timer.setSingleShot(True)
        self.hide_toolbar_timer.setInterval(1100)
        self.hide_toolbar_timer.timeout.connect(self.top_bar.hide)
        self.installEventFilter(self)
        self.card.installEventFilter(self)
        self.source_label.installEventFilter(self)
        self.translation_label.installEventFilter(self)
        self.footer_hint.installEventFilter(self)
        self.top_bar.installEventFilter(self)
        self.source_view.installEventFilter(self)
        self.translation_view.installEventFilter(self)
        self._set_source_visible(self._show_source)
        self._set_pinned(self._pinned)

    @staticmethod
    def _icon_button(text: str, tooltip: str, checkable: bool = False):
        button = QPushButton(text)
        button.setObjectName("IconButton")
        button.setAttribute(Qt.WidgetAttribute.WA_AlwaysShowToolTips, True)
        button.setToolTip(tooltip)
        button.setCheckable(checkable)
        return button

    def enterEvent(self, event) -> None:
        super().enterEvent(event)
        self.hide_toolbar_timer.stop()
        self.top_bar.show()

    def leaveEvent(self, event) -> None:
        super().leaveEvent(event)
        self.hide_toolbar_timer.start()

    def eventFilter(self, watched, event) -> bool:
        if event.type() == QEvent.Type.MouseButtonPress:
            drag_surface = watched in (
                self,
                self.card,
                self.source_label,
                self.translation_label,
                self.footer_hint,
            )
            text_surface = watched in (self.source_view, self.translation_view)
            alt_drag = (
                text_surface
                and event.modifiers() & Qt.KeyboardModifier.AltModifier
            )
            if event.button() == Qt.MouseButton.LeftButton and (drag_surface or alt_drag):
                self._drag_position = (
                    event.globalPosition().toPoint() - self.frameGeometry().topLeft()
                )
                return True
        elif event.type() == QEvent.Type.MouseMove and self._drag_position is not None:
            if event.buttons() & Qt.MouseButton.LeftButton:
                self.move(event.globalPosition().toPoint() - self._drag_position)
                return True
        elif event.type() == QEvent.Type.MouseButtonRelease:
            self._drag_position = None
        elif event.type() == QEvent.Type.Enter and watched is self.top_bar:
            self.hide_toolbar_timer.stop()
            self.top_bar.show()
        elif event.type() == QEvent.Type.Leave and watched is self.top_bar:
            self.hide_toolbar_timer.start()
        return super().eventFilter(watched, event)

    def set_translation(self, source: str, translated: str) -> None:
        self._source_text = source
        if self.source_view.toPlainText() != source:
            self.source_view.setPlainText(source)
        if self.translation_view.toPlainText() != translated:
            self.translation_view.setPlainText(translated)
        self.save_button.setEnabled(bool(source.strip()))
        self.show()
        self.raise_()

    def show_saved_feedback(self) -> None:
        self.save_button.setText("✓ Đã lưu")
        self._save_feedback_timer.start()

    def _reset_save_button_label(self) -> None:
        self.save_button.setText("+ Lưu từ")

    def _save_current_vocabulary(self) -> None:
        selected = (
            self.source_view.textCursor()
            .selectedText()
            .replace("\u2029", "\n")
            .strip()
        )
        text_to_save = selected or self._source_text.strip()
        self.save_requested.emit(text_to_save)

    def set_opacity(self, opacity: float) -> None:
        self.opacity_slider.setValue(round(max(0.5, min(1.0, opacity)) * 100))

    def _opacity_alpha(self) -> int:
        return round(max(0.5, min(1.0, self._background_opacity)) * 255)

    def _set_opacity(self, value: int) -> None:
        self._background_opacity = value / 100
        self.card.setStyleSheet(CARD_STYLESHEET % self._opacity_alpha())
        self.opacity_changed.emit(self._background_opacity)
        self.preferences_changed.emit({"overlay_opacity": self._background_opacity})

    def _set_pinned(self, pinned: bool) -> None:
        was_visible = self.isVisible()
        self._pinned = pinned
        self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, pinned)
        if was_visible:
            self.show()
            self.raise_()
        self.preferences_changed.emit({"overlay_pinned": pinned})

    def _toggle_source(self, visible: bool) -> None:
        self._show_source = visible
        self._set_source_visible(visible)
        self.preferences_changed.emit({"overlay_show_source": visible})

    def _set_source_visible(self, visible: bool) -> None:
        self.source_label.setVisible(visible)
        self.source_view.setVisible(visible)

    def _change_font_size(self, delta: int) -> None:
        self._font_size = max(12, min(32, self._font_size + delta))
        self._apply_font_size()
        self.preferences_changed.emit({"overlay_font_size": self._font_size})

    def _apply_font_size(self) -> None:
        font = self.translation_view.font()
        font.setPointSize(self._font_size)
        self.translation_view.setFont(font)
        self.translation_view.document().setDefaultFont(font)
        self.translation_view.setStyleSheet(
            f"QTextBrowser {{ color: #F0F9FF; background: rgba(255, 255, 255, 8); "
            f"border: 1px solid rgba(255, 255, 255, 16); border-radius: 8px; "
            f"padding: 6px 8px; font-size: {self._font_size}pt; }}"
        )

        source_size = max(10, self._font_size - 4)
        source_font = self.source_view.font()
        source_font.setPointSize(source_size)
        self.source_view.setFont(source_font)
        self.source_view.document().setDefaultFont(source_font)
        self.source_view.setStyleSheet(
            f"QTextBrowser {{ color: #E4E4E7; background: rgba(255, 255, 255, 10); "
            f"border: 1px solid rgba(255, 255, 255, 18); border-radius: 8px; "
            f"padding: 5px 8px; font-size: {source_size}pt; }}"
        )
        self.smaller_button.setToolTip(f"Giảm cỡ chữ (hiện tại: {self._font_size}pt)")
        self.larger_button.setToolTip(f"Tăng cỡ chữ (hiện tại: {self._font_size}pt)")

    def _toggle_shadow(self, enabled: bool) -> None:
        self._text_shadow = enabled
        self._apply_text_shadow()
        self.preferences_changed.emit({"overlay_text_shadow": enabled})

    def _apply_text_shadow(self) -> None:
        self._shadow_effect.setEnabled(self._text_shadow)

    def _show_text_menu(self, text_view: QTextBrowser, position) -> None:
        selected = text_view.textCursor().selectedText().strip()
        if not selected:
            return
        from PyQt6.QtWidgets import QMenu

        menu = QMenu(self)
        save_action = menu.addAction("Lưu từ/cụm từ đã chọn")
        if menu.exec(text_view.mapToGlobal(position)) == save_action:
            self.save_requested.emit(selected)


class SelectionOverlay(TranslationOverlay):
    """Overlay retaining source text so a learner can save selected OCR text."""
