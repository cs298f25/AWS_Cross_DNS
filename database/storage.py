import hashlib
import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from names import DOMAIN_CAP

SCHEMA_PATH = Path(__file__).with_name("schema.sql")


def utc_now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def hash_api_token(plaintext):
    return hashlib.sha256(plaintext.encode("ascii")).hexdigest()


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

    def list_domains(self, user_id):
        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT id, prefix, fqdn, ip_address, last_modified_at
                FROM domains
                WHERE user_id = ?
                ORDER BY prefix = '' DESC, prefix ASC
                """,
                (user_id,),
            ).fetchall()
        return [dict(row) for row in rows]

    def get_domain(self, user_id, domain_id):
        with self._connect() as connection:
            row = connection.execute(
                """
                SELECT id, prefix, fqdn, ip_address, last_modified_at
                FROM domains
                WHERE id = ? AND user_id = ?
                """,
                (domain_id, user_id),
            ).fetchone()
        if row is None:
            raise ValueError("Domain not found.")
        return dict(row)

    def count_domains(self, user_id):
        with self._connect() as connection:
            row = connection.execute(
                "SELECT COUNT(*) AS n FROM domains WHERE user_id = ?",
                (user_id,),
            ).fetchone()
        return row["n"]

    def add_domain(self, user_id, prefix, fqdn, ip_address):
        now = utc_now()
        with self._connect() as connection:
            count = connection.execute(
                "SELECT COUNT(*) AS n FROM domains WHERE user_id = ?",
                (user_id,),
            ).fetchone()["n"]
            if count >= DOMAIN_CAP:
                raise ValueError("You can have at most 5 hostnames.")
            try:
                cursor = connection.execute(
                    """
                    INSERT INTO domains (user_id, prefix, fqdn, ip_address, last_modified_at)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (user_id, prefix, fqdn, ip_address, now),
                )
                connection.commit()
            except sqlite3.IntegrityError as exc:
                raise ValueError("That hostname is already registered.") from exc
            return {
                "id": cursor.lastrowid,
                "prefix": prefix,
                "fqdn": fqdn,
                "ip_address": ip_address,
                "last_modified_at": now,
            }

    def update_ip(self, user_id, domain_id, ip_address):
        now = utc_now()
        with self._connect() as connection:
            cursor = connection.execute(
                """
                UPDATE domains
                SET ip_address = ?, last_modified_at = ?
                WHERE id = ? AND user_id = ?
                """,
                (ip_address, now, domain_id, user_id),
            )
            connection.commit()
            if cursor.rowcount != 1:
                raise ValueError("Domain not found.")
            row = connection.execute(
                """
                SELECT id, prefix, fqdn, ip_address, last_modified_at
                FROM domains
                WHERE id = ? AND user_id = ?
                """,
                (domain_id, user_id),
            ).fetchone()
        return dict(row)

    def delete_domain(self, user_id, domain_id):
        with self._connect() as connection:
            cursor = connection.execute(
                "DELETE FROM domains WHERE id = ? AND user_id = ?",
                (domain_id, user_id),
            )
            connection.commit()
            if cursor.rowcount != 1:
                raise ValueError("Domain not found.")

    def list_roster(self):
        with self._connect() as connection:
            users = connection.execute(
                """
                SELECT id, email, username, display_name
                FROM users
                ORDER BY username ASC
                """
            ).fetchall()
            domains = connection.execute(
                """
                SELECT id, user_id, prefix, fqdn, ip_address, last_modified_at
                FROM domains
                ORDER BY prefix = '' DESC, prefix ASC
                """
            ).fetchall()
        domains_by_user = {}
        for row in domains:
            domains_by_user.setdefault(row["user_id"], []).append(dict(row))
        roster = []
        for user in users:
            roster.append(
                {
                    "user": dict(user),
                    "domains": domains_by_user.get(user["id"], []),
                }
            )
        return roster

    def get_domain_any(self, domain_id):
        with self._connect() as connection:
            row = connection.execute(
                """
                SELECT id, user_id, prefix, fqdn, ip_address, last_modified_at
                FROM domains
                WHERE id = ?
                """,
                (domain_id,),
            ).fetchone()
        if row is None:
            raise ValueError("Domain not found.")
        return dict(row)

    def delete_domain_any(self, domain_id):
        with self._connect() as connection:
            cursor = connection.execute(
                "DELETE FROM domains WHERE id = ?",
                (domain_id,),
            )
            connection.commit()
            if cursor.rowcount != 1:
                raise ValueError("Domain not found.")

    def get_domain_by_prefix(self, user_id, prefix):
        with self._connect() as connection:
            row = connection.execute(
                """
                SELECT id, prefix, fqdn, ip_address, last_modified_at
                FROM domains
                WHERE user_id = ? AND prefix = ?
                """,
                (user_id, prefix),
            ).fetchone()
        return dict(row) if row else None

    def upsert_domain(self, user_id, prefix, fqdn, ip_address):
        existing = self.get_domain_by_prefix(user_id, prefix)
        if existing:
            return self.update_ip(user_id, existing["id"], ip_address)
        return self.add_domain(user_id, prefix, fqdn, ip_address)

    def get_api_token(self, user_id):
        with self._connect() as connection:
            row = connection.execute(
                "SELECT created_at FROM api_tokens WHERE user_id = ?",
                (user_id,),
            ).fetchone()
        return dict(row) if row else None

    def set_api_token(self, user_id, token_hash):
        now = utc_now()
        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO api_tokens (user_id, token_hash, created_at)
                VALUES (?, ?, ?)
                ON CONFLICT(user_id) DO UPDATE SET
                    token_hash = excluded.token_hash,
                    created_at = excluded.created_at
                """,
                (user_id, token_hash, now),
            )
            connection.commit()
        return {"created_at": now}

    def get_user_by_token_hash(self, token_hash):
        with self._connect() as connection:
            row = connection.execute(
                """
                SELECT u.id, u.email, u.username, u.display_name AS name
                FROM api_tokens AS t
                JOIN users AS u ON u.id = t.user_id
                WHERE t.token_hash = ?
                """,
                (token_hash,),
            ).fetchone()
        return dict(row) if row else None
