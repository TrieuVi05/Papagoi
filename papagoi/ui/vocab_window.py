from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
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
        self.setObjectName("VocabWindow")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setWindowTitle("Papagoi — Sổ từ vựng")
        self.resize(880, 460)

        self.search = QLineEdit()
        self.search.setPlaceholderText("Tìm từ, nghĩa hoặc câu ngữ cảnh…")
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self.refresh)

        self.delete_button = QPushButton("Xóa từ đang chọn")
        self.delete_button.setEnabled(False)
        self.delete_button.clicked.connect(self._delete_selected)

        top_row = QHBoxLayout()
        top_row.setSpacing(8)
        top_row.addWidget(self.search, 1)
        top_row.addWidget(self.delete_button)

        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(
            ["Từ/cụm từ", "Nghĩa", "Cặp ngôn ngữ", "Ngữ cảnh", "Đã thuộc"]
        )
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.verticalHeader().setVisible(False)
        self.table.setWordWrap(True)
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Interactive)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Interactive)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)
        self.table.setColumnWidth(0, 170)
        self.table.setColumnWidth(1, 200)
        self.table.itemSelectionChanged.connect(self._update_delete_button)

        self.summary_label = QLabel()
        self.summary_label.setObjectName("MutedText")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 14, 14, 12)
        layout.setSpacing(10)
        layout.addLayout(top_row)
        layout.addWidget(self.table, 1)
        layout.addWidget(self.summary_label)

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
                if column == 0:
                    item.setData(Qt.ItemDataRole.UserRole, int(row["id"]))
                self.table.setItem(row_index, column, item)
            checkbox = QCheckBox()
            checkbox.setChecked(bool(row["learned"]))
            checkbox.setProperty("vocabulary_id", row["id"])
            checkbox.stateChanged.connect(self._checkbox_changed)
            cell = QWidget()
            cell.setStyleSheet("background: transparent;")
            cell_layout = QHBoxLayout(cell)
            cell_layout.setContentsMargins(0, 0, 0, 0)
            cell_layout.addWidget(checkbox, alignment=Qt.AlignmentFlag.AlignCenter)
            self.table.setCellWidget(row_index, 4, cell)
        self.table.resizeRowsToContents()
        self.table.blockSignals(False)
        self._update_delete_button()
        if rows:
            self.summary_label.setText(f"{len(rows)} mục trong sổ từ vựng")
        else:
            self.summary_label.setText(
                "Chưa có từ nào · Bôi đen từ trong văn bản nguồn rồi bấm “+ Lưu từ” trên khung dịch"
            )

    def _update_delete_button(self) -> None:
        self.delete_button.setEnabled(self.table.currentRow() >= 0)

    def _delete_selected(self) -> None:
        row_index = self.table.currentRow()
        if row_index < 0:
            return
        item = self.table.item(row_index, 0)
        if item is None:
            return
        vocab_id = item.data(Qt.ItemDataRole.UserRole)
        if vocab_id is None:
            return
        try:
            self.database.delete_vocabulary(int(vocab_id))
        except RuntimeError as exc:
            QMessageBox.critical(self, "Không xóa được từ", str(exc))
            return
        self.refresh()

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
