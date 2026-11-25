from pathlib import Path

from papagoi.storage.db import Database


def test_cache_and_vocabulary_round_trip(tmp_path: Path) -> None:
    database = Database(tmp_path / "test.db")
    database.cache_translation("hello", "en", "vi", "xin chào")
    assert database.get_cached_translation("hello", "en", "vi") == "xin chào"

    entry_id = database.save_vocabulary(
        "hello", "xin chào", "en", "vi", "hello there"
    )
    results = database.search_vocabulary("hello")
    assert len(results) == 1
    assert results[0]["id"] == entry_id
    assert results[0]["context"] == "hello there"

    database.set_vocabulary_learned(entry_id, True)
    assert database.search_vocabulary()[0]["learned"] == 1

    database.delete_vocabulary(entry_id)
    assert database.search_vocabulary() == []
