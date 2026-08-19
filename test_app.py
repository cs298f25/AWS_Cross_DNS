import re

from app import callback_redirect_uri, create_app


def make_app(tmp_path, **extra):
    config = {
        "SECRET_KEY": "test-secret",
        "GOOGLE_CLIENT_ID": "test-client-id",
        "GOOGLE_CLIENT_SECRET": "test-client-secret",
        "TESTING": True,
        "DATABASE_PATH": str(tmp_path / "dns.db"),
    }
    config.update(extra)
    return create_app("moraviancs.click", extra_config=config)


def signed_in_client(tmp_path):
    app = make_app(tmp_path)
    user = app.extensions["storage"].upsert_user(
        "colemanb@moravian.edu", "colemanb", "Ben Coleman"
    )
    client = app.test_client()
    with client.session_transaction() as sess:
        sess["user"] = user
        sess["csrf_token"] = "test-csrf"
    return client


def test_index_shows_sign_in_when_logged_out(tmp_path):
    client = make_app(tmp_path).test_client()
    response = client.get("/")
    assert response.status_code == 200
    assert b"Sign in with Google" in response.data
    assert b'href="/login"' in response.data
    assert b"@moravian.edu" in response.data
    assert b"Rebuild in progress" not in response.data


def test_index_shows_signed_in_user(tmp_path):
    client = make_app(tmp_path).test_client()
    with client.session_transaction() as sess:
        sess["user"] = {
            "id": 1,
            "email": "colemanb@moravian.edu",
            "username": "colemanb",
            "name": "Ben Coleman",
        }
    response = client.get("/")
    assert response.status_code == 200
    assert b"This system allows Moravian students to" in response.data
    assert b"Elastic IP" not in response.data
    assert b"Signed in as" in response.data
    assert b"colemanb.moraviancs.click" in response.data
    assert b"Sign out" in response.data


def test_logout_clears_session(tmp_path):
    client = make_app(tmp_path).test_client()
    with client.session_transaction() as sess:
        sess["user"] = {
            "id": 1,
            "email": "colemanb@moravian.edu",
            "username": "colemanb",
            "name": "Ben Coleman",
        }
        sess["csrf_token"] = "test-csrf"
    response = client.post(
        "/logout",
        data={"csrf_token": "test-csrf"},
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert b"Sign in with Google" in response.data


def test_login_without_google_config_redirects_home(tmp_path):
    client = make_app(
        tmp_path, GOOGLE_CLIENT_ID="", GOOGLE_CLIENT_SECRET=""
    ).test_client()
    response = client.get("/login", follow_redirects=True)
    assert response.status_code == 200
    assert b"not configured" in response.data


def test_callback_uses_configured_redirect_uri(tmp_path):
    app = make_app(
        tmp_path,
        OAUTH_REDIRECT_URI="https://awsdns.moraviancs.click/auth/callback",
    )
    with app.test_request_context("/login"):
        assert callback_redirect_uri() == "https://awsdns.moraviancs.click/auth/callback"


def test_login_upserts_user_into_database(tmp_path):
    app = make_app(tmp_path)
    record = app.extensions["storage"].upsert_user(
        "colemanb@moravian.edu", "colemanb", "Ben Coleman"
    )
    assert record["id"] == 1
    again = app.extensions["storage"].upsert_user(
        "colemanb@moravian.edu", "colemanb", "Ben Coleman"
    )
    assert again["id"] == 1


def test_add_list_update_and_delete_domain(tmp_path):
    client = signed_in_client(tmp_path)
    response = client.post(
        "/domains",
        data={
            "csrf_token": "test-csrf",
            "prefix": "",
            "ip_address": "192.0.2.10",
        },
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert b"colemanb.moraviancs.click" in response.data
    assert b"192.0.2.10" in response.data

    response = client.post(
        "/domains",
        data={
            "csrf_token": "test-csrf",
            "prefix": "db",
            "ip_address": "192.0.2.11",
        },
        follow_redirects=True,
    )
    assert b"db.colemanb.moraviancs.click" in response.data

    response = client.post(
        "/domains/1/ip",
        data={"csrf_token": "test-csrf", "ip_address": "192.0.2.99"},
        follow_redirects=True,
    )
    assert b"192.0.2.99" in response.data

    response = client.post(
        "/domains/1/delete",
        data={"csrf_token": "test-csrf"},
        follow_redirects=True,
    )
    assert b"Hostname removed" in response.data
    assert b"db.colemanb.moraviancs.click" in response.data
    assert b"192.0.2.99" not in response.data


def test_add_domain_rejects_bad_ip_and_requires_login(tmp_path):
    client = signed_in_client(tmp_path)
    response = client.post(
        "/domains",
        data={
            "csrf_token": "test-csrf",
            "prefix": "",
            "ip_address": "not-an-ip",
        },
        follow_redirects=True,
    )
    assert b"valid IPv4" in response.data

    guest = make_app(tmp_path).test_client()
    response = guest.post(
        "/domains",
        data={
            "csrf_token": "test-csrf",
            "prefix": "",
            "ip_address": "192.0.2.10",
        },
        follow_redirects=True,
    )
    assert b"Sign in" in response.data


def test_faculty_link_only_for_admins(tmp_path):
    student = signed_in_client(tmp_path)
    response = student.get("/")
    assert b"faculty view" not in response.data

    app = make_app(tmp_path, ADMIN_EMAILS="colemanb@moravian.edu")
    user = app.extensions["storage"].upsert_user(
        "colemanb@moravian.edu", "colemanb", "Ben Coleman"
    )
    client = app.test_client()
    with client.session_transaction() as sess:
        sess["user"] = user
        sess["csrf_token"] = "test-csrf"
    response = client.get("/")
    assert b"faculty view" in response.data
    assert b'href="/faculty"' in response.data


def test_faculty_view_lists_other_users_and_rejects_students(tmp_path):
    app = make_app(tmp_path, ADMIN_EMAILS="colemanb@moravian.edu")
    storage = app.extensions["storage"]
    admin = storage.upsert_user(
        "colemanb@moravian.edu", "colemanb", "Ben Coleman"
    )
    other = storage.upsert_user("other@moravian.edu", "other", "Other Person")
    storage.add_domain(other["id"], "", "other.moraviancs.click", "192.0.2.50")

    student = app.test_client()
    with student.session_transaction() as sess:
        sess["user"] = other
        sess["csrf_token"] = "test-csrf"
    response = student.get("/faculty", follow_redirects=True)
    assert b"Faculty access required" in response.data

    client = app.test_client()
    with client.session_transaction() as sess:
        sess["user"] = admin
        sess["csrf_token"] = "test-csrf"
    response = client.get("/faculty")
    assert response.status_code == 200
    assert b"other.moraviancs.click" in response.data
    assert b"student view" in response.data
    assert b'href="/"' in response.data

    response = client.post(
        "/faculty/domains/1/delete",
        data={"csrf_token": "test-csrf"},
        follow_redirects=True,
    )
    assert b"Removed other.moraviancs.click" in response.data


def _shown_token(html):
    match = re.search(r'id="new-token"[^>]*value="([^"]+)"', html.decode())
    assert match, html
    return match.group(1)


def test_generate_token_is_shown_once_then_hidden(tmp_path):
    client = signed_in_client(tmp_path)
    response = client.get("/")
    assert b"Generate token" in response.data
    assert b"id=\"new-token\"" not in response.data

    response = client.post(
        "/tokens",
        data={"csrf_token": "test-csrf"},
        follow_redirects=True,
    )
    token = _shown_token(response.data)
    assert b"will not be shown again" in response.data
    assert b"copy.js" in response.data

    again = client.get("/")
    assert token.encode() not in again.data
    assert b"already active" in again.data
    assert b"Generate a new token" in again.data


def test_replace_token_requires_confirm_and_invalidates_old(tmp_path):
    client = signed_in_client(tmp_path)
    first = client.post(
        "/tokens",
        data={"csrf_token": "test-csrf"},
        follow_redirects=True,
    )
    old_token = _shown_token(first.data)

    blocked = client.post(
        "/tokens",
        data={"csrf_token": "test-csrf"},
        follow_redirects=True,
    )
    assert b"replaces the current one" in blocked.data
    assert old_token.encode() not in blocked.data

    replaced = client.post(
        "/tokens",
        data={"csrf_token": "test-csrf", "confirm": "1"},
        follow_redirects=True,
    )
    new_token = _shown_token(replaced.data)
    assert new_token != old_token

    rejected = client.post(
        "/api/ip",
        json={"prefix": "", "ip_address": "192.0.2.10"},
        headers={"Authorization": f"Bearer {old_token}"},
    )
    assert rejected.status_code == 401


def test_api_ip_upserts_with_bearer_token(tmp_path):
    client = signed_in_client(tmp_path)
    generated = client.post(
        "/tokens",
        data={"csrf_token": "test-csrf"},
        follow_redirects=True,
    )
    token = _shown_token(generated.data)

    missing = client.post("/api/ip", json={"prefix": "", "ip_address": "192.0.2.10"})
    assert missing.status_code == 401

    created = client.post(
        "/api/ip",
        json={"prefix": "db", "ip_address": "192.0.2.10"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert created.status_code == 200
    assert created.get_json()["fqdn"] == "db.colemanb.moraviancs.click"

    updated = client.post(
        "/api/ip",
        json={"prefix": "db", "ip_address": "192.0.2.99"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert updated.status_code == 200
    listed = client.get("/")
    assert b"db.colemanb.moraviancs.click" in listed.data
    assert b"192.0.2.99" in listed.data


def test_register_ip_script_is_public_and_uses_api(tmp_path):
    client = make_app(tmp_path).test_client()
    response = client.get("/register_ip.sh")
    assert response.status_code == 200
    assert b"filename=\"register_ip.sh\"" in response.headers["Content-Disposition"].encode()
    assert b"/api/ip" in response.data
    assert b"Authorization: Bearer" in response.data
    assert b"Do not put your token in this file" in response.data
