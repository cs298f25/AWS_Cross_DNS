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
    assert b"colemanb@moravian.edu" in response.data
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
    response = client.post("/logout", follow_redirects=True)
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
