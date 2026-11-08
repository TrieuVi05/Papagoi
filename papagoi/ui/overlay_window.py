from __future__ import annotations

from PyQt6.QtCore import QRect, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QGuiApplication, QPainter, QPen
from PyQt6.QtWidgets import (
    QDialog,
    QFrame,
    QLabel,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)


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

    def paintEvent(self, _event) -> None:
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


class DragHandle(QLabel):
    def __init__(self, parent: QWidget):
        super().__init__("Papagoi — kéo thanh này để di chuyển", parent)
        self._drag_offset = None
        self.setStyleSheet("color: #b7c1d1; font-weight: bold;")

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_offset = (
                event.globalPosition().toPoint() - self.window().frameGeometry().topLeft()
            )

    def mouseMoveEvent(self, event) -> None:
        if self._drag_offset is not None and event.buttons() & Qt.MouseButton.LeftButton:
            self.window().move(event.globalPosition().toPoint() - self._drag_offset)

    def mouseReleaseEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_offset = None


class TranslationOverlay(QWidget):
    save_requested = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Papagoi — Bản dịch")
        self.setWindowFlags(
            Qt.WindowType.Tool
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Window
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setMinimumSize(360, 150)
        self.resize(500, 220)
        self.setWindowOpacity(0.9)
        screen = QGuiApplication.primaryScreen()
        if screen is not None:
            area = screen.availableGeometry()
            self.move(area.right() - self.width() - 24, area.top() + 24)
        self._source_text = ""

        frame = QFrame(self)
        frame.setStyleSheet(
            "QFrame { background: rgba(25, 28, 35, 225); border-radius: 10px; }"
            "QLabel { color: #b7c1d1; }"
            "QTextBrowser { color: white; background: transparent; border: 0; }"
        )
        layout = QVBoxLayout(frame)
        layout.addWidget(DragHandle(frame))
        layout.addWidget(QLabel("Văn bản nguồn"))
        self.source_view = QTextBrowser()
        self.source_view.setReadOnly(True)
        self.source_view.setMaximumHeight(76)
        self.source_view.setPlaceholderText(
            "Chọn từ/cụm từ rồi nhấp chuột phải để lưu"
        )
        self.source_view.setContextMenuPolicy(
            Qt.ContextMenuPolicy.CustomContextMenu
        )
        self.source_view.customContextMenuRequested.connect(
            lambda position: self._show_text_menu(self.source_view, position)
        )
        self.translation_view = QTextBrowser()
        self.translation_view.setReadOnly(True)
        layout.addWidget(self.source_view)
        layout.addWidget(QLabel("Bản dịch"))
        layout.addWidget(self.translation_view, 1)

        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(0, 0, 0, 0)
        outer_layout.addWidget(frame)

    def set_translation(self, source: str, translated: str) -> None:
        self._source_text = source
        self.source_view.setPlainText(source)
        self.translation_view.setPlainText(translated)
        self.show()
        self.raise_()

    def set_opacity(self, opacity: float) -> None:
        self.setWindowOpacity(max(0.25, min(1.0, opacity)))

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
