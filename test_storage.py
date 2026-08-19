import sqlite3

from database.storage import Storage, hash_api_token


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


def _user(storage):
    return storage.upsert_user("colemanb@moravian.edu", "colemanb", "Ben Coleman")


def test_add_and_list_domains(tmp_path):
    storage = Storage(tmp_path / "dns.db")
    user = _user(storage)
    storage.add_domain(user["id"], "", "colemanb.moraviancs.click", "192.0.2.10")
    storage.add_domain(user["id"], "db", "db.colemanb.moraviancs.click", "192.0.2.11")
    domains = storage.list_domains(user["id"])
    assert [d["fqdn"] for d in domains] == [
        "colemanb.moraviancs.click",
        "db.colemanb.moraviancs.click",
    ]


def test_add_domain_rejects_duplicate_and_cap(tmp_path):
    storage = Storage(tmp_path / "dns.db")
    user = _user(storage)
    storage.add_domain(user["id"], "", "colemanb.moraviancs.click", "192.0.2.10")
    try:
        storage.add_domain(user["id"], "", "colemanb.moraviancs.click", "192.0.2.99")
        assert False, "expected ValueError"
    except ValueError as exc:
        assert "already" in str(exc).lower()

    for i in range(4):
        storage.add_domain(
            user["id"], f"n{i}", f"n{i}.colemanb.moraviancs.click", "192.0.2.10"
        )
    try:
        storage.add_domain(user["id"], "n4", "n4.colemanb.moraviancs.click", "192.0.2.10")
        assert False, "expected cap error"
    except ValueError as exc:
        assert "5" in str(exc)


def test_update_and_delete_domain_are_scoped_to_owner(tmp_path):
    storage = Storage(tmp_path / "dns.db")
    owner = _user(storage)
    other = storage.upsert_user("other@moravian.edu", "other", "Other")
    domain = storage.add_domain(owner["id"], "", "colemanb.moraviancs.click", "192.0.2.10")
    try:
        storage.update_ip(other["id"], domain["id"], "192.0.2.99")
        assert False, "expected ValueError"
    except ValueError:
        pass
    updated = storage.update_ip(owner["id"], domain["id"], "192.0.2.99")
    assert updated["ip_address"] == "192.0.2.99"
    storage.delete_domain(owner["id"], domain["id"])
    assert storage.list_domains(owner["id"]) == []


def test_upsert_domain_updates_existing_prefix(tmp_path):
    storage = Storage(tmp_path / "dns.db")
    user = _user(storage)
    first = storage.upsert_domain(
        user["id"], "", "colemanb.moraviancs.click", "192.0.2.10"
    )
    second = storage.upsert_domain(
        user["id"], "", "colemanb.moraviancs.click", "192.0.2.99"
    )
    assert second["id"] == first["id"]
    assert second["ip_address"] == "192.0.2.99"
    assert storage.list_domains(user["id"])[0]["ip_address"] == "192.0.2.99"


def test_api_token_hash_round_trip_and_replace(tmp_path):
    storage = Storage(tmp_path / "dns.db")
    user = _user(storage)
    assert storage.get_api_token(user["id"]) is None
    storage.set_api_token(user["id"], hash_api_token("first-token"))
    found = storage.get_user_by_token_hash(hash_api_token("first-token"))
    assert found["id"] == user["id"]
    storage.set_api_token(user["id"], hash_api_token("second-token"))
    assert storage.get_user_by_token_hash(hash_api_token("first-token")) is None
    assert storage.get_user_by_token_hash(hash_api_token("second-token"))["id"] == user["id"]


def test_list_roster_includes_users_without_domains(tmp_path):
    storage = Storage(tmp_path / "dns.db")
    owner = _user(storage)
    storage.upsert_user("other@moravian.edu", "other", "Other")
    storage.add_domain(owner["id"], "", "colemanb.moraviancs.click", "192.0.2.10")
    roster = storage.list_roster()
    assert [entry["user"]["username"] for entry in roster] == ["colemanb", "other"]
    assert roster[0]["domains"][0]["fqdn"] == "colemanb.moraviancs.click"
    assert roster[1]["domains"] == []
