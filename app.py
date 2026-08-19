import os
import sys

from authlib.integrations.base_client.errors import OAuthError
from authlib.integrations.flask_client import OAuth
from dotenv import load_dotenv
from flask import Flask, current_app, flash, redirect, render_template, session, url_for
from werkzeug.middleware.proxy_fix import ProxyFix

from identity import user_from_google_userinfo


def _env_flag(name, default=False):
    value = os.environ.get(name)
    if value is None:
        return default
    return value.strip().lower() in ("1", "true", "yes", "on")


def create_app(domain_suffix, extra_config=None):
    app = Flask(__name__)
    app.config["DOMAIN_SUFFIX"] = domain_suffix
    app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-insecure-key")
    app.config["GOOGLE_CLIENT_ID"] = os.environ.get("GOOGLE_CLIENT_ID", "")
    app.config["GOOGLE_CLIENT_SECRET"] = os.environ.get("GOOGLE_CLIENT_SECRET", "")
    app.config["OAUTH_REDIRECT_URI"] = os.environ.get("OAUTH_REDIRECT_URI", "")
    app.config["SESSION_COOKIE_HTTPONLY"] = True
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
    app.config["SESSION_COOKIE_SECURE"] = _env_flag("SESSION_COOKIE_SECURE")
    if extra_config:
        app.config.update(extra_config)

    if _env_flag("PROXY_FIX") or app.config.get("PROXY_FIX"):
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_prefix=0)

    oauth = OAuth(app)
    oauth.register(
        "google",
        client_id=app.config["GOOGLE_CLIENT_ID"],
        client_secret=app.config["GOOGLE_CLIENT_SECRET"],
        server_metadata_url="https://accounts.google.com/.well-known/openid-configuration",
        client_kwargs={"scope": "openid email profile"},
    )
    app.extensions["oauth"] = oauth

    @app.context_processor
    def inject_helpers():
        return {"current_user": session.get("user")}

    @app.route("/")
    def index():
        return render_template("index.html", domain_suffix=app.config["DOMAIN_SUFFIX"])

    @app.route("/login")
    def login():
        if not app.config["GOOGLE_CLIENT_ID"] or not app.config["GOOGLE_CLIENT_SECRET"]:
            flash("Google sign-in is not configured on this server.", "error")
            return redirect(url_for("index"))
        return oauth.google.authorize_redirect(callback_redirect_uri(), hd="moravian.edu")

    @app.route("/auth/callback")
    def auth_callback():
        oauth_client = current_app.extensions["oauth"]
        try:
            token = oauth_client.google.authorize_access_token()
        except OAuthError:
            flash("Google sign-in was cancelled or failed. Try again.", "error")
            return redirect(url_for("index"))

        userinfo = token.get("userinfo")
        user, error = user_from_google_userinfo(userinfo)
        if error:
            flash(error, "error")
            return redirect(url_for("index"))

        session.clear()
        session["user"] = user
        return redirect(url_for("index"))

    @app.route("/logout", methods=["POST"])
    def logout():
        session.clear()
        return redirect(url_for("index"))

    return app


def callback_redirect_uri():
    configured = current_app.config.get("OAUTH_REDIRECT_URI")
    if configured:
        return configured
    return url_for("auth_callback", _external=True)


def launch():
    load_dotenv()
    domain_suffix = os.environ.get("DOMAIN_SUFFIX")
    if not domain_suffix:
        print("ERROR: DOMAIN_SUFFIX environment variable must be set", file=sys.stderr)
        sys.exit(1)
    if not os.environ.get("SECRET_KEY"):
        print("ERROR: SECRET_KEY environment variable must be set", file=sys.stderr)
        sys.exit(1)
    if not os.environ.get("GOOGLE_CLIENT_ID") or not os.environ.get("GOOGLE_CLIENT_SECRET"):
        print("ERROR: GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET must be set", file=sys.stderr)
        sys.exit(1)
    return create_app(domain_suffix)


if __name__ == "__main__":
    app = launch()
    app.run(port=8000, debug=True)
