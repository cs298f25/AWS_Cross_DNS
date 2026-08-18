from app import app_path, create_app


def make_app(**extra):
    config = {
        "SECRET_KEY": "test-secret",
        "GOOGLE_CLIENT_ID": "test-client-id",
        "GOOGLE_CLIENT_SECRET": "test-client-secret",
        "TESTING": True,
    }
    config.update(extra)
    return create_app("moraviancs.click", extra_config=config)


def test_index_shows_sign_in_when_logged_out():
    client = make_app().test_client()
    response = client.get("/")
    assert response.status_code == 200
    assert b"Sign in with Google" in response.data
    assert b"@moravian.edu" in response.data
    assert b"Rebuild in progress" not in response.data


def test_index_shows_signed_in_user():
    client = make_app().test_client()
    with client.session_transaction() as sess:
        sess["user"] = {
            "email": "colemanb@moravian.edu",
            "username": "colemanb",
            "name": "Ben Coleman",
        }
    response = client.get("/")
    assert response.status_code == 200
    assert b"colemanb@moravian.edu" in response.data
    assert b"colemanb.moraviancs.click" in response.data
    assert b"Sign out" in response.data


def test_logout_clears_session():
    client = make_app().test_client()
    with client.session_transaction() as sess:
        sess["user"] = {
            "email": "colemanb@moravian.edu",
            "username": "colemanb",
            "name": "Ben Coleman",
        }
    response = client.post("/logout", follow_redirects=True)
    assert response.status_code == 200
    assert b"Sign in with Google" in response.data


def test_login_without_google_config_redirects_home():
    client = make_app(GOOGLE_CLIENT_ID="", GOOGLE_CLIENT_SECRET="").test_client()
    response = client.get("/login", follow_redirects=True)
    assert response.status_code == 200
    assert b"not configured" in response.data


def test_app_path_includes_public_prefix():
    app = make_app(PUBLIC_URL_PREFIX="/awsdns")
    with app.test_request_context("/"):
        assert app_path("index") == "/awsdns/"
        assert app_path("login") == "/awsdns/login"
        assert app_path("auth_callback") == "/awsdns/auth/callback"


def test_callback_uses_configured_redirect_uri():
    from app import callback_redirect_uri

    app = make_app(
        OAUTH_REDIRECT_URI="https://webapps.cs.moravian.edu/awsdns/auth/callback"
    )
    with app.test_request_context("/login"):
        assert (
            callback_redirect_uri()
            == "https://webapps.cs.moravian.edu/awsdns/auth/callback"
        )
