ALLOWED_EMAIL_DOMAIN = "moravian.edu"


def is_campus_email(email):
    if not email or "@" not in email:
        return False
    _, domain = email.rsplit("@", 1)
    return domain.lower() == ALLOWED_EMAIL_DOMAIN


def username_from_email(email):
    local_part = email.split("@", 1)[0].lower()
    return local_part.replace(".", "-")


def user_from_google_userinfo(userinfo):
    if not userinfo:
        return None, "Google did not return a user profile."

    email = (userinfo.get("email") or "").strip().lower()
    if not email:
        return None, "Google did not return an email address."
    if not userinfo.get("email_verified"):
        return None, "Google did not verify that email address."
    if not is_campus_email(email):
        return None, "Sign in with your @moravian.edu Google account."

    return {
        "email": email,
        "username": username_from_email(email),
        "name": (userinfo.get("name") or "").strip() or email,
    }, None
