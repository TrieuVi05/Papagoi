from __future__ import annotations

import threading

import mss
import numpy as np
from PyQt6.QtCore import QEvent, QThread, QTimer, Qt, pyqtSignal
from PyQt6.QtGui import QCloseEvent
from PyQt6.QtWidgets import (
    QComboBox,
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from papagoi.config import CONFIG_PATH, DATABASE_PATH, load_config, save_config
from papagoi.core.screen_ocr import ScreenOCR, is_repeated_text
from papagoi.core.translator_offline import OfflineTranslator
from papagoi.storage.db import Database
from papagoi.ui.overlay_window import RegionSelector, SelectionOverlay
from papagoi.ui.vocab_window import VocabularyWindow


LANGUAGES = [
    ("English", "en"),
    ("Tiếng Việt", "vi"),
    ("日本語", "ja"),
    ("한국어", "ko"),
    ("简体中文", "zh"),
    ("Español", "es"),
    ("Français", "fr"),
    ("Deutsch", "de"),
    ("Português", "pt"),
    ("Русский", "ru"),
]


class ScreenWorker(QThread):
    result_ready = pyqtSignal(str, str)
    error_occurred = pyqtSignal(str)

    def __init__(
        self,
        roi: dict[str, int],
        source_language: str,
        target_language: str,
        translator: OfflineTranslator,
        interval_ms: int,
        parent=None,
    ):
        super().__init__(parent)
        self.roi = roi
        self.source_language = source_language
        self.target_language = target_language
        self.translator = translator
        self.interval_ms = interval_ms
        self._stop_event = threading.Event()

    def stop(self) -> None:
        self._stop_event.set()

    def run(self) -> None:
        try:
            ocr = ScreenOCR()
            with mss.mss() as screen:
                previous = ""
                while not self._stop_event.is_set():
                    screenshot = np.asarray(screen.grab(self.roi))[:, :, :3]
                    screenshot = np.ascontiguousarray(screenshot)
                    text = ocr.recognize(screenshot)
                    if text.strip() and not is_repeated_text(previous, text):
                        translated = self.translator.translate(
                            text, self.source_language, self.target_language
                        )
                        previous = text
                        self.result_ready.emit(text, translated)
                    self._stop_event.wait(self.interval_ms / 1000)
        except Exception as exc:
            self.error_occurred.emit(str(exc))


class ControlPanel(QMainWindow):
    def __init__(self):
        super().__init__()
        self.config = load_config(CONFIG_PATH)
        self.database = Database(DATABASE_PATH)
        self.translator = OfflineTranslator(self.database)
        self.worker: QThread | None = None
        self.overlay = SelectionOverlay(self.config)
        self.overlay.save_requested.connect(self.save_selected_vocabulary)
        self.overlay.close_requested.connect(self._close_overlay)
        self.overlay.preferences_changed.connect(self._save_overlay_preferences)
        self.vocabulary_window = VocabularyWindow(self.database)
        self.selector: RegionSelector | None = None
        self._pending_roi: dict[str, int] | None = None
        self._drag_offset = None
        self._pulse_on = False

        self.setWindowTitle("Papagoi")
        self.setWindowFlags(
            Qt.WindowType.Window
            | Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_AlwaysShowToolTips, True)
        self.setFixedWidth(510)
        self._build_ui()
        self._load_config_to_ui()

        self.pulse_timer = QTimer(self)
        self.pulse_timer.setInterval(650)
        self.pulse_timer.timeout.connect(self._pulse_status)

    def _build_ui(self) -> None:
        self.card = QFrame()
        self.card.setObjectName("GlassCard")
        self.card.setMouseTracking(True)

        root = QVBoxLayout(self.card)
        root.setContentsMargins(16, 13, 16, 13)
        root.setSpacing(12)

        header = QHBoxLayout()
        header.setSpacing(8)
        self.brand_label = QLabel("PAPAGOI")
        self.brand_label.setObjectName("BrandTitle")
        self.card.installEventFilter(self)
        self.brand_label.installEventFilter(self)
        self.offline_badge = QLabel("OFFLINE")
        self.offline_badge.setObjectName("MutedText")
        self.offline_badge.setStyleSheet(
            "QLabel { color: #93C5FD; background: #1E3A5F; "
            "border-radius: 7px; padding: 3px 7px; font-size: 9px; font-weight: 700; }"
        )
        header.addWidget(self.brand_label)
        header.addWidget(self.offline_badge)
        header.addStretch(1)

        self.vocab_button = QPushButton("Sổ từ")
        self.vocab_button.setObjectName("QuietButton")
        self.vocab_button.clicked.connect(self.vocabulary_window.show)
        self.minimize_button = QPushButton("—")
        self.minimize_button.setObjectName("IconButton")
        self.minimize_button.setToolTip("Thu nhỏ Papagoi")
        self.minimize_button.clicked.connect(self.showMinimized)
        self.exit_button = QPushButton("×")
        self.exit_button.setObjectName("IconButton")
        self.exit_button.setToolTip("Thoát Papagoi")
        self.exit_button.clicked.connect(self.close)
        header.addWidget(self.vocab_button)
        header.addWidget(self.minimize_button)
        header.addWidget(self.exit_button)
        root.addLayout(header)

        language_row = QHBoxLayout()
        language_row.setSpacing(7)
        self.source_combo = self._language_combo()
        self.source_combo.setMinimumWidth(150)
        self.target_combo = self._language_combo()
        self.target_combo.setMinimumWidth(150)
        self.swap_button = QPushButton("⇄")
        self.swap_button.setObjectName("IconButton")
        self.swap_button.setToolTip("Đổi ngôn ngữ nguồn và đích")
        self.swap_button.clicked.connect(self.swap_languages)
        language_row.addWidget(self.source_combo, 1)
        language_row.addWidget(self.swap_button)
        language_row.addWidget(self.target_combo, 1)
        root.addLayout(language_row)

        actions = QHBoxLayout()
        actions.setSpacing(7)
        self.pick_roi_button = QPushButton("⌖  Chọn vùng quét")
        self.pick_roi_button.setObjectName("PrimaryButton")
        self.pick_roi_button.clicked.connect(self.pick_region)
        self.start_button = QPushButton("Start")
        self.start_button.clicked.connect(self.start)
        self.stop_button = QPushButton("Stop")
        self.stop_button.setEnabled(False)
        self.stop_button.clicked.connect(self.stop)
        actions.addWidget(self.pick_roi_button, 1)
        actions.addWidget(self.start_button)
        actions.addWidget(self.stop_button)
        root.addLayout(actions)

        status_row = QHBoxLayout()
        status_row.setSpacing(8)
        self.status_dot = QLabel()
        self.status_dot.setFixedSize(8, 8)
        self.status_dot.setStyleSheet(
            "QLabel { background: #71717A; border-radius: 4px; }"
        )
        self.status_label = QLabel("Sẵn sàng · chọn vùng quét")
        self.status_label.setObjectName("MutedText")
        self.status_label.setMinimumWidth(0)
        status_row.addWidget(self.status_dot)
        status_row.addWidget(self.status_label, 1)
        root.addLayout(status_row)

        shell = QWidget()
        shell.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        shell_layout = QVBoxLayout(shell)
        shell_layout.setContentsMargins(0, 0, 0, 0)
        shell_layout.addWidget(self.card)
        self.setCentralWidget(shell)

    @staticmethod
    def _language_combo() -> QComboBox:
        combo = QComboBox()
        for label, code in LANGUAGES:
            combo.addItem(label, code)
        return combo

    def _load_config_to_ui(self) -> None:
        self._set_combo_data(self.source_combo, self.config["source_language"])
        self._set_combo_data(self.target_combo, self.config["target_language"])
        roi = self.config.get("roi")
        if isinstance(roi, dict):
            self._pending_roi = {key: int(value) for key, value in roi.items()}
            self.status_label.setText(
                f'Sẵn sàng · vùng {roi["width"]} × {roi["height"]}'
            )

    @staticmethod
    def _set_combo_data(combo: QComboBox, value: str) -> None:
        index = combo.findData(value)
        if index >= 0:
            combo.setCurrentIndex(index)

    def swap_languages(self) -> None:
        source_index = self.source_combo.currentIndex()
        target_index = self.target_combo.currentIndex()
        self.source_combo.setCurrentIndex(target_index)
        self.target_combo.setCurrentIndex(source_index)
        self._persist_config()

    def pick_region(self) -> None:
        try:
            self.selector = RegionSelector()
            self.selector.region_selected.connect(self._region_selected)
            self.selector.finished.connect(self._selector_finished)
        except RuntimeError as exc:
            QMessageBox.critical(self, "Không mở được chọn vùng", str(exc))
            return
        self.hide()
        self.overlay.hide()
        self.selector.show()

    def _region_selected(self, left: int, top: int, width: int, height: int) -> None:
        self._pending_roi = {
            "left": left,
            "top": top,
            "width": width,
            "height": height,
        }
        self.status_label.setText(f"Đã chọn vùng · {width} × {height}")
        self._persist_config()

    def _selector_finished(self, _result: int) -> None:
        self.show()
        if self.selector is not None:
            self.selector.deleteLater()
            self.selector = None
        if self._pending_roi is not None:
            self._persist_config()
        elif _result == QDialog.DialogCode.Rejected.value:
            self.status_label.setText("Chưa chọn vùng · nhấn ESC để hủy")

    def start(self) -> None:
        if self._is_worker_running():
            return
        self._persist_config()
        if self._pending_roi is None:
            QMessageBox.information(
                self, "Chưa chọn vùng", "Hãy chọn vùng quét trước."
            )
            return
        self.status_label.setText("Đang khởi tạo OCR…")
        self._set_running(True)
        self._start_screen_worker()

    def _start_screen_worker(self) -> None:
        if self._pending_roi is None:
            return
        self.worker = ScreenWorker(
            self._pending_roi,
            str(self.source_combo.currentData()),
            str(self.target_combo.currentData()),
            self.translator,
            int(self.config["capture_interval_ms"]),
            self,
        )
        self._connect_worker(self.worker)
        self.status_label.setText(
            f'Đang quét · {self._pending_roi["width"]} × {self._pending_roi["height"]}'
        )
        self.worker.start()

    def _connect_worker(self, worker: ScreenWorker) -> None:
        worker.error_occurred.connect(self._worker_error)
        worker.finished.connect(self._worker_finished)
        worker.result_ready.connect(self.overlay.set_translation)

    def stop(self) -> None:
        if self.worker is not None and self.worker.isRunning():
            self.status_label.setText("Đang dừng…")
            if isinstance(self.worker, ScreenWorker):
                self.worker.stop()
            else:
                self.worker.requestInterruption()
            if not self.worker.wait(5500):
                QMessageBox.warning(
                    self,
                    "Đang dừng",
                    "Tác vụ chưa dừng trong 5 giây. Hãy đợi trước khi đóng ứng dụng.",
                )
                return
        self.worker = None
        self.status_label.setText("Đã dừng")
        self._set_running(False)

    def _worker_error(self, message: str) -> None:
        QMessageBox.critical(self, "Papagoi — lỗi xử lý", message)
        self.stop()
        self.status_label.setText(f"Lỗi · {message}")

    def _worker_finished(self) -> None:
        if self.worker is not None and not self.worker.isRunning():
            self.worker = None
            self._set_running(False)
            if not self.status_label.text().startswith("Lỗi"):
                self.status_label.setText("Tác vụ đã kết thúc")

    def _set_running(self, running: bool) -> None:
        self.start_button.setEnabled(not running)
        self.stop_button.setEnabled(running)
        self.pick_roi_button.setEnabled(not running)
        if running:
            self._pulse_on = False
            self.pulse_timer.start()
        else:
            self.pulse_timer.stop()
            self.status_dot.setStyleSheet(
                "QLabel { background: #71717A; border-radius: 4px; }"
            )

    def _pulse_status(self) -> None:
        self._pulse_on = not self._pulse_on
        color = "#4ADE80" if self._pulse_on else "#166534"
        self.status_dot.setStyleSheet(
            f"QLabel {{ background: {color}; border-radius: 4px; }}"
        )

    def _is_worker_running(self) -> bool:
        return self.worker is not None and self.worker.isRunning()

    def _close_overlay(self) -> None:
        self.stop()
        if not self._is_worker_running():
            self.overlay.hide()

    def save_selected_vocabulary(self, selected: str) -> None:
        source = self.overlay._source_text
        if not selected or not source:
            QMessageBox.information(
                self,
                "Không có từ để lưu",
                "Chọn từ/cụm từ trong văn bản nguồn rồi nhấp chuột phải.",
            )
            return
        try:
            meaning = self.translator.translate(
                selected,
                str(self.source_combo.currentData()),
                str(self.target_combo.currentData()),
            )
            self.database.save_vocabulary(
                selected,
                meaning,
                str(self.source_combo.currentData()),
                str(self.target_combo.currentData()),
                source,
            )
        except RuntimeError as exc:
            QMessageBox.critical(self, "Không lưu được từ", str(exc))
            return
        self.overlay.show_saved_feedback()
        if self.vocabulary_window.isVisible():
            self.vocabulary_window.refresh()
        self.status_label.setText(f"Đã lưu “{selected}” vào sổ từ vựng")

    def _save_overlay_preferences(self, updates: dict) -> None:
        self.config.update(updates)
        self._persist_config()

    def _persist_config(self) -> None:
        for legacy_key in ("mode", "whisper_model_path", "whisper_compute_type"):
            self.config.pop(legacy_key, None)
        self.config.update(
            {
                "source_language": self.source_combo.currentData(),
                "target_language": self.target_combo.currentData(),
                "roi": self._pending_roi,
            }
        )
        try:
            save_config(self.config, CONFIG_PATH)
        except RuntimeError as exc:
            QMessageBox.critical(self, "Không lưu được cấu hình", str(exc))

    def eventFilter(self, watched, event) -> bool:
        if watched in (self.card, self.brand_label):
            if event.type() == QEvent.Type.MouseButtonPress:
                if event.button() == Qt.MouseButton.LeftButton:
                    self._drag_offset = (
                        event.globalPosition().toPoint()
                        - self.frameGeometry().topLeft()
                    )
                    return True
            elif event.type() == QEvent.Type.MouseMove and self._drag_offset is not None:
                if event.buttons() & Qt.MouseButton.LeftButton:
                    self.move(event.globalPosition().toPoint() - self._drag_offset)
                    return True
            elif event.type() == QEvent.Type.MouseButtonRelease:
                self._drag_offset = None
        return super().eventFilter(watched, event)

    def closeEvent(self, event: QCloseEvent) -> None:
        if self._is_worker_running():
            self.stop()
            if self._is_worker_running():
                event.ignore()
                return
        self._persist_config()
        self.overlay.close()
        self.vocabulary_window.close()
        event.accept()
