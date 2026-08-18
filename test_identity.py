from identity import is_campus_email, user_from_google_userinfo, username_from_email


def test_username_replaces_dots_with_dashes():
    assert username_from_email("colemanb@moravian.edu") == "colemanb"
    assert username_from_email("john.smith@moravian.edu") == "john-smith"


def test_username_is_lowercase():
    assert username_from_email("ColemanB@moravian.edu") == "colemanb"


def test_campus_email_requires_exact_domain():
    assert is_campus_email("colemanb@moravian.edu")
    assert is_campus_email("ColemanB@Moravian.Edu")
    assert not is_campus_email("someone@gmail.com")
    assert not is_campus_email("user@students.moravian.edu")
    assert not is_campus_email("not-an-email")


def test_userinfo_accepts_verified_campus_account():
    user, error = user_from_google_userinfo(
        {
            "email": "ColemanB@moravian.edu",
            "email_verified": True,
            "name": "Ben Coleman",
        }
    )
    assert error is None
    assert user["email"] == "colemanb@moravian.edu"
    assert user["username"] == "colemanb"
    assert user["name"] == "Ben Coleman"


def test_userinfo_rejects_unverified_email():
    user, error = user_from_google_userinfo(
        {"email": "colemanb@moravian.edu", "email_verified": False}
    )
    assert user is None
    assert "verify" in error.lower()


def test_userinfo_rejects_non_campus_email():
    user, error = user_from_google_userinfo(
        {"email": "someone@gmail.com", "email_verified": True}
    )
    assert user is None
    assert "@moravian.edu" in error
