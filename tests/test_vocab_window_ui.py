import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtWidgets import QApplication

from papagoi.storage.db import Database
from papagoi.ui.vocab_window import VocabularyWindow


def test_vocab_window_lists_searches_and_deletes_entries(tmp_path) -> None:
    app = QApplication.instance() or QApplication([])
    db = Database(tmp_path / "vocab.db")
    db.save_vocabulary("apple", "quả táo", "en", "vi", "an apple a day")
    db.save_vocabulary("river", "dòng sông", "en", "vi", "across the river")

    window = VocabularyWindow(db)
    window.show()
    app.processEvents()

    assert window.table.rowCount() == 2
    assert not window.delete_button.isEnabled()

    window.search.setText("apple")
    assert window.table.rowCount() == 1
    assert window.table.item(0, 0).text() == "apple"

    window.table.selectRow(0)
    app.processEvents()
    assert window.delete_button.isEnabled()

    window.delete_button.click()
    assert window.table.rowCount() == 0
    window.search.clear()
    assert window.table.rowCount() == 1
    assert window.table.item(0, 0).text() == "river"

    window.close()
    app.processEvents()
