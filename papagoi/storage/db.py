from __future__ import annotations

import hashlib
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


class Database:
    def __init__(self, path: Path):
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.path, timeout=10)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    def _initialize(self) -> None:
        try:
            with self._connect() as connection:
                connection.executescript(
                    """
                    CREATE TABLE IF NOT EXISTS settings (
                        key TEXT PRIMARY KEY,
                        value TEXT NOT NULL
                    );
                    CREATE TABLE IF NOT EXISTS translation_cache (
                        cache_key TEXT PRIMARY KEY,
                        source_text TEXT NOT NULL,
                        source_language TEXT NOT NULL,
                        target_language TEXT NOT NULL,
                        translated_text TEXT NOT NULL,
                        created_at TEXT NOT NULL
                    );
                    CREATE TABLE IF NOT EXISTS vocabulary (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        source_text TEXT NOT NULL,
                        meaning TEXT NOT NULL,
                        source_language TEXT NOT NULL,
                        target_language TEXT NOT NULL,
                        context TEXT NOT NULL DEFAULT '',
                        learned INTEGER NOT NULL DEFAULT 0,
                        created_at TEXT NOT NULL
                    );
                    CREATE INDEX IF NOT EXISTS idx_vocabulary_source
                        ON vocabulary(source_text);
                    PRAGMA user_version = 1;
                    """
                )
        except sqlite3.Error as exc:
            raise RuntimeError(f"Không khởi tạo được cơ sở dữ liệu: {exc}") from exc

    @staticmethod
    def _cache_key(text: str, source_language: str, target_language: str) -> str:
        value = "\0".join((source_language, target_language, text.strip()))
        return hashlib.sha256(value.encode("utf-8")).hexdigest()

    def get_cached_translation(
        self, text: str, source_language: str, target_language: str
    ) -> str | None:
        key = self._cache_key(text, source_language, target_language)
        try:
            with self._connect() as connection:
                row = connection.execute(
                    "SELECT translated_text FROM translation_cache WHERE cache_key=?",
                    (key,),
                ).fetchone()
                return None if row is None else str(row["translated_text"])
        except sqlite3.Error as exc:
            raise RuntimeError(f"Không đọc được cache dịch: {exc}") from exc

    def cache_translation(
        self,
        text: str,
        source_language: str,
        target_language: str,
        translated_text: str,
    ) -> None:
        key = self._cache_key(text, source_language, target_language)
        created_at = datetime.now(timezone.utc).isoformat()
        try:
            with self._connect() as connection:
                connection.execute(
                    """
                    INSERT INTO translation_cache (
                        cache_key, source_text, source_language, target_language,
                        translated_text, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?)
                    ON CONFLICT(cache_key) DO UPDATE SET
                        translated_text=excluded.translated_text,
                        created_at=excluded.created_at
                    """,
                    (
                        key,
                        text,
                        source_language,
                        target_language,
                        translated_text,
                        created_at,
                    ),
                )
        except sqlite3.Error as exc:
            raise RuntimeError(f"Không ghi được cache dịch: {exc}") from exc

    def save_vocabulary(
        self,
        source_text: str,
        meaning: str,
        source_language: str,
        target_language: str,
        context: str,
    ) -> int:
        try:
            with self._connect() as connection:
                cursor = connection.execute(
                    """
                    INSERT INTO vocabulary (
                        source_text, meaning, source_language, target_language,
                        context, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        source_text.strip(),
                        meaning.strip(),
                        source_language,
                        target_language,
                        context,
                        datetime.now(timezone.utc).isoformat(),
                    ),
                )
                return int(cursor.lastrowid)
        except sqlite3.Error as exc:
            raise RuntimeError(f"Không lưu được từ vựng: {exc}") from exc

    def search_vocabulary(self, query: str = "") -> list[dict[str, Any]]:
        pattern = f"%{query.strip()}%"
        try:
            with self._connect() as connection:
                rows = connection.execute(
                    """
                    SELECT id, source_text, meaning, source_language,
                           target_language, context, learned, created_at
                    FROM vocabulary
                    WHERE ? = '' OR source_text LIKE ? OR meaning LIKE ? OR context LIKE ?
                    ORDER BY created_at DESC, id DESC
                    """,
                    (query.strip(), pattern, pattern, pattern),
                ).fetchall()
                return [dict(row) for row in rows]
        except sqlite3.Error as exc:
            raise RuntimeError(f"Không tìm được từ vựng: {exc}") from exc

    def set_vocabulary_learned(self, vocabulary_id: int, learned: bool) -> None:
        try:
            with self._connect() as connection:
                cursor = connection.execute(
                    "UPDATE vocabulary SET learned=? WHERE id=?",
                    (int(learned), vocabulary_id),
                )
                if cursor.rowcount == 0:
                    raise RuntimeError("Không tìm thấy mục từ vựng cần cập nhật.")
        except sqlite3.Error as exc:
            raise RuntimeError(f"Không cập nhật được trạng thái từ vựng: {exc}") from exc

    def delete_vocabulary(self, vocabulary_id: int) -> None:
        try:
            with self._connect() as connection:
                cursor = connection.execute(
                    "DELETE FROM vocabulary WHERE id=?",
                    (vocabulary_id,),
                )
                if cursor.rowcount == 0:
                    raise RuntimeError("Không tìm thấy mục từ vựng cần xóa.")
        except sqlite3.Error as exc:
            raise RuntimeError(f"Không xóa được từ vựng: {exc}") from exc
