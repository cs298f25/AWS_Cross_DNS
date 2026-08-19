import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

SCHEMA_PATH = Path(__file__).with_name("schema.sql")


def utc_now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class Storage:
    def __init__(self, database_path):
        self._database_path = str(database_path)
        directory = os.path.dirname(self._database_path)
        if directory:
            os.makedirs(directory, exist_ok=True)
        self._init_schema()

    def _connect(self):
        connection = sqlite3.connect(self._database_path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    def _init_schema(self):
        script = SCHEMA_PATH.read_text(encoding="utf-8")
        with self._connect() as connection:
            connection.executescript(script)

    def upsert_user(self, email, username, display_name):
        """Create or update a user keyed by email. Username is set only on insert."""
        now = utc_now()
        with self._connect() as connection:
            existing = connection.execute(
                "SELECT id, email, username, display_name FROM users WHERE email = ?",
                (email,),
            ).fetchone()
            if existing:
                connection.execute(
                    """
                    UPDATE users
                    SET display_name = ?, last_login_at = ?
                    WHERE id = ?
                    """,
                    (display_name, now, existing["id"]),
                )
                connection.commit()
                return {
                    "id": existing["id"],
                    "email": existing["email"],
                    "username": existing["username"],
                    "name": display_name,
                }

            try:
                cursor = connection.execute(
                    """
                    INSERT INTO users (email, username, display_name, created_at, last_login_at)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (email, username, display_name, now, now),
                )
                connection.commit()
            except sqlite3.IntegrityError as exc:
                raise ValueError(
                    "That username is already taken by another account."
                ) from exc

            return {
                "id": cursor.lastrowid,
                "email": email,
                "username": username,
                "name": display_name,
            }
