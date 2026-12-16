from contextlib import closing
from dataclasses import dataclass
from datetime import datetime, timezone
import os
from pathlib import Path
import sqlite3
from uuid import uuid4

MAX_TITLE_LENGTH = 200
MAX_LIST_LIMIT = 100


@dataclass(frozen=True, slots=True)
class Note:
    id: str
    title: str
    content: str
    created_at: str


class NoteNotFoundError(LookupError):
    pass


class NoteStore:
    def __init__(self, database_path: Path | None = None) -> None:
        if database_path is None:
            configured_path = os.environ.get("NOTES_MCP_DB")
            if configured_path is not None and not configured_path.strip():
                raise ValueError("NOTES_MCP_DB must not be empty")
            database_path = (
                Path(configured_path.strip())
                if configured_path
                else Path.home() / ".notes-mcp" / "notes.db"
            )
        self.database_path = database_path.expanduser()
        self._ensure_schema()

    def _connect(self) -> sqlite3.Connection:
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(self.database_path, timeout=5)
        connection.row_factory = sqlite3.Row
        return connection

    def _ensure_schema(self) -> None:
        with closing(self._connect()) as connection, connection:
            connection.execute(
                """CREATE TABLE IF NOT EXISTS notes (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    content TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )"""
            )

    def create(self, title: str, content: str) -> Note:
        title = title.strip()
        if not title:
            raise ValueError("title must not be empty")
        if len(title) > MAX_TITLE_LENGTH:
            raise ValueError(f"title must be {MAX_TITLE_LENGTH} characters or fewer")
        note = Note(
            uuid4().hex,
            title,
            content,
            datetime.now(timezone.utc).isoformat(),
        )
        with closing(self._connect()) as connection, connection:
            connection.execute(
                "INSERT INTO notes (id, title, content, created_at) VALUES (?, ?, ?, ?)",
                (note.id, note.title, note.content, note.created_at),
            )
        return note

    def get(self, note_id: str) -> Note:
        with closing(self._connect()) as connection, connection:
            row = connection.execute(
                "SELECT id, title, content, created_at FROM notes WHERE id = ?",
                (note_id,),
            ).fetchone()
        if row is None:
            raise NoteNotFoundError(f"note {note_id!r} was not found")
        return Note(row["id"], row["title"], row["content"], row["created_at"])

    def list_recent(self, limit: int = 20) -> list[Note]:
        if isinstance(limit, bool) or limit < 1 or limit > MAX_LIST_LIMIT:
            raise ValueError(f"limit must be between 1 and {MAX_LIST_LIMIT}")
        with closing(self._connect()) as connection, connection:
            rows = connection.execute(
                "SELECT id, title, content, created_at FROM notes "
                "ORDER BY created_at DESC, rowid DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [
            Note(row["id"], row["title"], row["content"], row["created_at"])
            for row in rows
        ]
