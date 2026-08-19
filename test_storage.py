import sqlite3

from database.storage import Storage


def test_upsert_user_creates_row(tmp_path):
    storage = Storage(tmp_path / "dns.db")
    user = storage.upsert_user(
        "colemanb@moravian.edu", "colemanb", "Ben Coleman"
    )
    assert user["id"] == 1
    assert user["email"] == "colemanb@moravian.edu"
    assert user["username"] == "colemanb"
    assert user["name"] == "Ben Coleman"


def test_upsert_user_updates_name_keeps_username_and_id(tmp_path):
    storage = Storage(tmp_path / "dns.db")
    first = storage.upsert_user(
        "colemanb@moravian.edu", "colemanb", "Ben Coleman"
    )
    second = storage.upsert_user(
        "colemanb@moravian.edu", "othername", "B. Coleman"
    )
    assert second["id"] == first["id"]
    assert second["username"] == "colemanb"
    assert second["name"] == "B. Coleman"


def test_duplicate_username_from_different_email_fails(tmp_path):
    storage = Storage(tmp_path / "dns.db")
    storage.upsert_user("john.smith@moravian.edu", "john-smith", "John Smith")
    try:
        storage.upsert_user("john-smith@moravian.edu", "john-smith", "John-Smith")
        assert False, "expected ValueError"
    except ValueError as exc:
        assert "username" in str(exc).lower()


def test_schema_includes_domains_and_api_tokens(tmp_path):
    path = tmp_path / "dns.db"
    Storage(path)
    with sqlite3.connect(path) as connection:
        names = {
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            )
        }
    assert {"users", "domains", "api_tokens"} <= names
