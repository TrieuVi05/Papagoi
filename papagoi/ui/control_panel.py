from __future__ import annotations

import threading

import mss
import numpy as np
from PyQt6.QtCore import QThread, Qt, pyqtSignal
from PyQt6.QtGui import QCloseEvent
from PyQt6.QtWidgets import (
    QComboBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSlider,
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


class VoiceWorker(QThread):
    transcript_ready = pyqtSignal(str)
    error_occurred = pyqtSignal(str)

    def __init__(
        self,
        model_path: str,
        compute_type: str,
        source_language: str,
        parent=None,
    ):
        super().__init__(parent)
        self.model_path = model_path
        self.compute_type = compute_type
        self.source_language = source_language
        self._stop_event = threading.Event()

    def stop(self) -> None:
        self._stop_event.set()

    def run(self) -> None:
        try:
            import sounddevice as sd

            from papagoi.core.voice_stt import OfflineSpeechRecognizer

            recognizer = OfflineSpeechRecognizer(
                self.model_path, compute_type=self.compute_type
            )
            device_info = sd.query_devices(kind="input")
            source_rate = int(device_info["default_samplerate"])
            while not self._stop_event.is_set():
                audio = sd.rec(
                    int(source_rate * 4),
                    samplerate=source_rate,
                    channels=1,
                    dtype="float32",
                )
                sd.wait()
                if self._stop_event.is_set():
                    break
                samples = audio.reshape(-1)
                if source_rate != 16000:
                    target_length = round(len(samples) * 16000 / source_rate)
                    samples = np.interp(
                        np.linspace(0, len(samples) - 1, target_length),
                        np.arange(len(samples)),
                        samples,
                    ).astype(np.float32)
                transcript = recognizer.transcribe(
                    samples, self.source_language
                )
                if transcript:
                    self.transcript_ready.emit(transcript)
        except Exception as exc:
            self.error_occurred.emit(
                f"Lỗi microphone/STT: {exc}. Kiểm tra thiết bị thu âm và model local."
            )


class ControlPanel(QMainWindow):
    def __init__(self):
        super().__init__()
        self.config = load_config(CONFIG_PATH)
        self.database = Database(DATABASE_PATH)
        self.translator = OfflineTranslator(self.database)
        self.worker: QThread | None = None
        self.overlay = SelectionOverlay()
        self.overlay.save_requested.connect(self.save_selected_vocabulary)
        self.vocabulary_window = VocabularyWindow(self.database)
        self.selector: RegionSelector | None = None
        self._pending_roi: dict[str, int] | None = None

        self.setWindowTitle("Papagoi — Dịch offline")
        self.setMinimumWidth(390)
        self._build_ui()
        self._load_config_to_ui()

    def _build_ui(self) -> None:
        self.source_combo = self._language_combo()
        self.target_combo = self._language_combo()
        self.mode_combo = QComboBox()
        self.mode_combo.addItem("Dịch chữ trên màn hình", "screen")
        self.mode_combo.addItem("Dịch giọng nói", "voice")
        self.status_label = QLabel("Sẵn sàng — xử lý hoàn toàn trên máy này.")
        self.status_label.setWordWrap(True)
        self.roi_label = QLabel("Chưa chọn vùng quét")
        self.opacity_slider = QSlider()
        self.opacity_slider.setOrientation(Qt.Orientation.Horizontal)
        self.opacity_slider.setRange(25, 100)
        self.opacity_slider.valueChanged.connect(
            lambda value: self.overlay.set_opacity(value / 100)
        )

        form = QFormLayout()
        form.addRow("Ngôn ngữ nguồn", self.source_combo)
        form.addRow("Ngôn ngữ đích", self.target_combo)
        form.addRow("Chế độ", self.mode_combo)
        form.addRow("Vùng quét", self.roi_label)
        form.addRow("Độ mờ overlay", self.opacity_slider)

        self.pick_roi_button = QPushButton("Chọn vùng phụ đề")
        self.pick_roi_button.clicked.connect(self.pick_region)
        self.start_button = QPushButton("Start")
        self.start_button.clicked.connect(self.start)
        self.stop_button = QPushButton("Stop")
        self.stop_button.setEnabled(False)
        self.stop_button.clicked.connect(self.stop)
        self.vocab_button = QPushButton("Sổ từ vựng")
        self.vocab_button.clicked.connect(self.vocabulary_window.show)

        buttons = QHBoxLayout()
        buttons.addWidget(self.pick_roi_button)
        buttons.addWidget(self.start_button)
        buttons.addWidget(self.stop_button)

        layout = QVBoxLayout()
        layout.addLayout(form)
        layout.addLayout(buttons)
        layout.addWidget(self.vocab_button)
        layout.addWidget(self.status_label)
        container = QWidget()
        container.setLayout(layout)
        self.setCentralWidget(container)

    @staticmethod
    def _language_combo() -> QComboBox:
        combo = QComboBox()
        for label, code in LANGUAGES:
            combo.addItem(label, code)
        return combo

    def _load_config_to_ui(self) -> None:
        self._set_combo_data(self.source_combo, self.config["source_language"])
        self._set_combo_data(self.target_combo, self.config["target_language"])
        self._set_combo_data(self.mode_combo, self.config["mode"])
        self.opacity_slider.setValue(int(float(self.config["overlay_opacity"]) * 100))
        roi = self.config.get("roi")
        if isinstance(roi, dict):
            self._pending_roi = {key: int(value) for key, value in roi.items()}
            self.roi_label.setText(
                f'{roi["width"]} × {roi["height"]} tại ({roi["left"]}, {roi["top"]})'
            )

    @staticmethod
    def _set_combo_data(combo: QComboBox, value: str) -> None:
        index = combo.findData(value)
        if index >= 0:
            combo.setCurrentIndex(index)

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
        self.roi_label.setText(f"{width} × {height} tại ({left}, {top})")

    def _selector_finished(self, _result: int) -> None:
        self.show()
        if self.selector is not None:
            self.selector.deleteLater()
            self.selector = None
        if self._pending_roi is not None:
            self._persist_config()

    def start(self) -> None:
        if self.worker is not None and self.worker.isRunning():
            return
        self._persist_config()
        if self.mode_combo.currentData() == "screen":
            if self._pending_roi is None:
                QMessageBox.information(self, "Chưa chọn vùng", "Hãy chọn vùng phụ đề trước.")
                return
            self.status_label.setText("Đang khởi tạo OCR offline…")
            self._set_running(True)
            self._start_screen_worker()
            return

        self._start_voice_worker()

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
        self.status_label.setText("Đang quét vùng màn hình và dịch offline…")
        self.worker.start()

    def _start_voice_worker(self) -> None:
        self.worker = VoiceWorker(
            str(self.config["whisper_model_path"]),
            str(self.config["whisper_compute_type"]),
            str(self.source_combo.currentData()),
            self,
        )
        self._connect_worker(self.worker)
        self.worker.transcript_ready.connect(self._translate_voice_text)
        self.status_label.setText("Đang nạp model giọng nói cục bộ…")
        self._set_running(True)
        self.worker.start()

    def _connect_worker(self, worker: QThread) -> None:
        worker.error_occurred.connect(self._worker_error)
        worker.finished.connect(self._worker_finished)
        if isinstance(worker, ScreenWorker):
            worker.result_ready.connect(self.overlay.set_translation)

    def _translate_voice_text(self, text: str) -> None:
        try:
            translated = self.translator.translate(
                text,
                str(self.source_combo.currentData()),
                str(self.target_combo.currentData()),
            )
        except RuntimeError as exc:
            self._worker_error(str(exc))
            return
        self.overlay.set_translation(text, translated)

    def stop(self) -> None:
        if self.worker is not None and self.worker.isRunning():
            self.status_label.setText("Đang dừng tác vụ…")
            if isinstance(self.worker, (ScreenWorker, VoiceWorker)):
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
        self.status_label.setText("Đã dừng.")
        self._set_running(False)

    def _worker_error(self, message: str) -> None:
        QMessageBox.critical(self, "Papagoi — lỗi xử lý", message)
        self.stop()
        self.status_label.setText(f"Lỗi: {message}")

    def _worker_finished(self) -> None:
        if self.worker is not None and not self.worker.isRunning():
            self.worker = None
            self._set_running(False)
            if not self.status_label.text().startswith("Lỗi:"):
                self.status_label.setText("Tác vụ đã kết thúc.")

    def _set_running(self, running: bool) -> None:
        self.start_button.setEnabled(not running)
        self.stop_button.setEnabled(running)
        self.pick_roi_button.setEnabled(not running)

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
        self.status_label.setText(f"Đã lưu “{selected}” vào sổ từ vựng.")

    def _persist_config(self) -> None:
        self.config.update(
            {
                "source_language": self.source_combo.currentData(),
                "target_language": self.target_combo.currentData(),
                "mode": self.mode_combo.currentData(),
                "overlay_opacity": self.opacity_slider.value() / 100,
                "roi": self._pending_roi,
            }
        )
        try:
            save_config(self.config, CONFIG_PATH)
        except RuntimeError as exc:
            QMessageBox.critical(self, "Không lưu được cấu hình", str(exc))

    def closeEvent(self, event: QCloseEvent) -> None:
        if self.worker is not None and self.worker.isRunning():
            self.stop()
            if self.worker is not None:
                event.ignore()
                return
        self._persist_config()
        self.overlay.close()
        self.vocabulary_window.close()
        event.accept()
