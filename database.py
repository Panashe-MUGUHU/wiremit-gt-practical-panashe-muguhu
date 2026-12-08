"""Small database adapter supporting PostgreSQL and SQLite."""

from contextlib import contextmanager
from pathlib import Path
import os
import sqlite3
from typing import Iterator

ROOT = Path(__file__).resolve().parent
DEFAULT_DATABASE_URL = "sqlite:///./data/wiremit.db"


class Database:
    def __init__(self, url: str | None = None):
        self.url = url or os.getenv("DATABASE_URL", DEFAULT_DATABASE_URL)
        self.is_sqlite = self.url.startswith("sqlite:///")

    def connect(self):
        if self.is_sqlite:
            raw_path = self.url[len("sqlite:///"):]
            if raw_path == ":memory:":
                path = raw_path
            else:
                path = Path(raw_path)
                if not path.is_absolute():
                    path = ROOT / path
                path.parent.mkdir(parents=True, exist_ok=True)
                path = str(path)
            connection = sqlite3.connect(path, timeout=10)
            connection.row_factory = sqlite3.Row
            connection.execute("PRAGMA foreign_keys = ON")
            connection.execute("PRAGMA busy_timeout = 10000")
            return connection

        try:
            import psycopg
            from psycopg.rows import dict_row
        except ImportError as exc:
            raise RuntimeError("PostgreSQL requires the psycopg package") from exc
        return psycopg.connect(self.url, connect_timeout=5, row_factory=dict_row)

    def execute(self, connection, statement: str, parameters=()):
        if not self.is_sqlite:
            statement = statement.replace("?", "%s")
        return connection.execute(statement, parameters)

    @contextmanager
    def session(self) -> Iterator:
        connection = self.connect()
        try:
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def initialize(self) -> None:
        schema = (ROOT / "schema.sql").read_text(encoding="utf-8")
        sample_data = (ROOT / "sample_data.sql").read_text(encoding="utf-8")
        with self.session() as connection:
            if self.is_sqlite:
                connection.executescript(schema)
                connection.executescript(sample_data)
            else:
                for script in (schema, sample_data):
                    for statement in script.split(";"):
                        statement = statement.strip()
                        if statement:
                            self.execute(connection, statement)
