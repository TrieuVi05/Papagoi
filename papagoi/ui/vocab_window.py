from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QCheckBox,
    QHBoxLayout,
    QLineEdit,
    QMessageBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from papagoi.storage.db import Database


class VocabularyWindow(QWidget):
    def __init__(self, database: Database):
        super().__init__()
        self.database = database
        self.setWindowTitle("Papagoi — Sổ từ vựng")
        self.resize(850, 430)

        self.search = QLineEdit()
        self.search.setPlaceholderText("Tìm từ, nghĩa hoặc câu ngữ cảnh")
        self.search.textChanged.connect(self.refresh)
        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(
            ["Từ/cụm từ", "Nghĩa", "Cặp ngôn ngữ", "Ngữ cảnh", "Đã thuộc"]
        )
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setWordWrap(True)

        layout = QVBoxLayout(self)
        layout.addWidget(self.search)
        layout.addWidget(self.table)

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self.refresh()

    def refresh(self) -> None:
        try:
            rows = self.database.search_vocabulary(self.search.text())
        except RuntimeError as exc:
            QMessageBox.critical(self, "Lỗi sổ từ vựng", str(exc))
            return
        self.table.blockSignals(True)
        self.table.setRowCount(len(rows))
        for row_index, row in enumerate(rows):
            values = (
                row["source_text"],
                row["meaning"],
                f'{row["source_language"]} → {row["target_language"]}',
                row["context"],
            )
            for column, value in enumerate(values):
                item = QTableWidgetItem(str(value))
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                self.table.setItem(row_index, column, item)
            checkbox = QCheckBox()
            checkbox.setChecked(bool(row["learned"]))
            checkbox.setProperty("vocabulary_id", row["id"])
            checkbox.stateChanged.connect(self._checkbox_changed)
            cell = QWidget()
            cell_layout = QHBoxLayout(cell)
            cell_layout.setContentsMargins(0, 0, 0, 0)
            cell_layout.addWidget(checkbox, alignment=Qt.AlignmentFlag.AlignCenter)
            self.table.setCellWidget(row_index, 4, cell)
        self.table.blockSignals(False)

    def _checkbox_changed(self, state: int) -> None:
        checkbox = self.sender()
        if checkbox is None:
            return
        try:
            self.database.set_vocabulary_learned(
                int(checkbox.property("vocabulary_id")),
                state == Qt.CheckState.Checked.value,
            )
        except RuntimeError as exc:
            QMessageBox.critical(self, "Lỗi cập nhật", str(exc))
