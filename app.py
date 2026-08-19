import os
import secrets
import sys
from functools import wraps
from pathlib import Path

import boto3
from authlib.integrations.base_client.errors import OAuthError
from authlib.integrations.flask_client import OAuth
from dotenv import load_dotenv
from flask import (
    Flask,
    Response,
    abort,
    current_app,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.middleware.proxy_fix import ProxyFix

from database.storage import Storage, hash_api_token
from dns import DnsZone, NullDns
from identity import user_from_google_userinfo
from names import DOMAIN_CAP, fqdn_for, is_reserved_label, is_valid_prefix, normalize_prefix, parse_ipv4

DEFAULT_DATABASE_PATH = Path(__file__).resolve().parent / "database" / "dns.db"


def _parse_admin_emails(value):
    if isinstance(value, (list, tuple, set, frozenset)):
        items = value
    else:
        items = (value or "").split(",")
    return frozenset(item.strip().lower() for item in items if str(item).strip())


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

    app.config["ADMIN_EMAILS"] = _parse_admin_emails(
        app.config.get("ADMIN_EMAILS", os.environ.get("ADMIN_EMAILS", ""))
    )

    database_path = app.config.get("DATABASE_PATH") or os.environ.get(
        "DATABASE_PATH", DEFAULT_DATABASE_PATH
    )
    app.config["DATABASE_PATH"] = str(database_path)
    storage = Storage(app.config["DATABASE_PATH"])
    app.extensions["storage"] = storage

    if app.config.get("TESTING") and not app.config.get("ROUTE53_CLIENT"):
        dns = NullDns()
    elif app.config.get("ROUTE53_CLIENT"):
        dns = DnsZone(app.config["ROUTE53_CLIENT"], domain_suffix)
    else:
        dns = DnsZone(boto3.client("route53"), domain_suffix)
    app.extensions["dns"] = dns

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

    def login_required(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if not session.get("user"):
                flash("Sign in to manage your hostnames.", "error")
                return redirect(url_for("index"))
            return view(*args, **kwargs)

        return wrapped

    def admin_required(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            user = session.get("user")
            if not user:
                flash("Sign in to manage your hostnames.", "error")
                return redirect(url_for("index"))
            if user["email"].lower() not in app.config["ADMIN_EMAILS"]:
                flash("Faculty access required.", "error")
                return redirect(url_for("index"))
            return view(*args, **kwargs)

        return wrapped

    def check_csrf():
        token = request.form.get("csrf_token", "")
        if not token or token != session.get("csrf_token"):
            abort(400)

    @app.context_processor
    def inject_helpers():
        if "csrf_token" not in session:
            session["csrf_token"] = secrets.token_hex(16)
        user = session.get("user")
        is_admin = bool(
            user and user.get("email", "").lower() in app.config["ADMIN_EMAILS"]
        )
        return {
            "current_user": user,
            "is_admin": is_admin,
            "csrf_token": session.get("csrf_token"),
            "domain_cap": DOMAIN_CAP,
        }

    @app.route("/")
    def index():
        domains = []
        api_token = None
        new_token = None
        confirm_replace = False
        if session.get("user"):
            domains = storage.list_domains(session["user"]["id"])
            api_token = storage.get_api_token(session["user"]["id"])
            new_token = session.pop("new_api_token", None)
            confirm_replace = bool(request.args.get("replace_token")) and api_token and not new_token
        script_url = url_for("register_ip_script", _external=True)
        return render_template(
            "index.html",
            domain_suffix=app.config["DOMAIN_SUFFIX"],
            domains=domains,
            api_token=api_token,
            new_token=new_token,
            confirm_replace=confirm_replace,
            script_url=script_url,
            curl_command=(
                f"curl -fsSL {script_url} -o register_ip.sh\n"
                "chmod +x register_ip.sh"
            ),
        )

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

        try:
            record = current_app.extensions["storage"].upsert_user(
                user["email"], user["username"], user["name"]
            )
        except ValueError as exc:
            flash(str(exc), "error")
            return redirect(url_for("index"))

        session.clear()
        session["user"] = record
        return redirect(url_for("index"))

    @app.route("/logout", methods=["POST"])
    def logout():
        check_csrf()
        session.clear()
        return redirect(url_for("index"))

    @app.route("/domains", methods=["POST"])
    @login_required
    def add_domain():
        check_csrf()
        user = session["user"]
        prefix = normalize_prefix(request.form.get("prefix"))
        ip_address = parse_ipv4(request.form.get("ip_address"))
        if ip_address is None:
            flash("Enter a valid IPv4 address.", "error")
            return redirect(url_for("index"))
        if not is_valid_prefix(prefix):
            flash("Prefix must be a lowercase DNS label, or blank for your primary hostname.", "error")
            return redirect(url_for("index"))
        if prefix == "" and is_reserved_label(user["username"]):
            flash("That username cannot be used as a public hostname.", "error")
            return redirect(url_for("index"))

        fqdn = fqdn_for(user["username"], prefix, app.config["DOMAIN_SUFFIX"])
        dns = current_app.extensions["dns"]
        try:
            dns.upsert(fqdn, ip_address)
        except ValueError as exc:
            flash(str(exc), "error")
            return redirect(url_for("index"))
        try:
            storage.add_domain(user["id"], prefix, fqdn, ip_address)
        except ValueError as exc:
            dns.delete(fqdn, ip_address)
            flash(str(exc), "error")
            return redirect(url_for("index"))
        flash(f"Saved {fqdn}.", "info")
        return redirect(url_for("index"))

    @app.route("/domains/<int:domain_id>/ip", methods=["POST"])
    @login_required
    def update_domain_ip(domain_id):
        check_csrf()
        ip_address = parse_ipv4(request.form.get("ip_address"))
        if ip_address is None:
            flash("Enter a valid IPv4 address.", "error")
            return redirect(url_for("index"))
        storage = current_app.extensions["storage"]
        dns = current_app.extensions["dns"]
        try:
            domain = storage.get_domain(session["user"]["id"], domain_id)
            dns.upsert(domain["fqdn"], ip_address)
            storage.update_ip(session["user"]["id"], domain_id, ip_address)
        except ValueError as exc:
            flash(str(exc), "error")
            return redirect(url_for("index"))
        flash("IP address updated.", "info")
        return redirect(url_for("index"))

    @app.route("/domains/<int:domain_id>/delete", methods=["POST"])
    @login_required
    def delete_domain(domain_id):
        check_csrf()
        storage = current_app.extensions["storage"]
        dns = current_app.extensions["dns"]
        try:
            domain = storage.get_domain(session["user"]["id"], domain_id)
            dns.delete(domain["fqdn"], domain["ip_address"])
            storage.delete_domain(session["user"]["id"], domain_id)
        except ValueError as exc:
            flash(str(exc), "error")
            return redirect(url_for("index"))
        flash("Hostname removed.", "info")
        return redirect(url_for("index"))

    @app.route("/faculty")
    @admin_required
    def faculty():
        roster = storage.list_roster()
        return render_template(
            "faculty.html",
            domain_suffix=app.config["DOMAIN_SUFFIX"],
            roster=roster,
        )

    @app.route("/faculty/domains/<int:domain_id>/delete", methods=["POST"])
    @admin_required
    def faculty_delete_domain(domain_id):
        check_csrf()
        storage = current_app.extensions["storage"]
        dns = current_app.extensions["dns"]
        try:
            domain = storage.get_domain_any(domain_id)
            dns.delete(domain["fqdn"], domain["ip_address"])
            storage.delete_domain_any(domain_id)
        except ValueError as exc:
            flash(str(exc), "error")
            return redirect(url_for("faculty"))
        flash(f"Removed {domain['fqdn']}.", "info")
        return redirect(url_for("faculty"))

    @app.route("/tokens", methods=["POST"])
    @login_required
    def generate_token():
        check_csrf()
        user = session["user"]
        existing = storage.get_api_token(user["id"])
        if existing and request.form.get("confirm") != "1":
            return redirect(url_for("index", replace_token=1))
        plaintext = secrets.token_urlsafe(32)
        storage.set_api_token(user["id"], hash_api_token(plaintext))
        session["new_api_token"] = plaintext
        return redirect(url_for("index"))

    @app.route("/register_ip.sh")
    def register_ip_script():
        body = render_template(
            "register_ip.sh",
            api_url=request.url_root.rstrip("/"),
        )
        return Response(
            body,
            mimetype="text/plain",
            headers={"Content-Disposition": 'attachment; filename="register_ip.sh"'},
        )

    @app.route("/api/ip", methods=["POST"])
    def api_register_ip():
        auth = request.headers.get("Authorization", "")
        scheme, _, credential = auth.partition(" ")
        if scheme.lower() != "bearer" or not credential.strip():
            return jsonify({"error": "Bearer token required."}), 401
        user = storage.get_user_by_token_hash(hash_api_token(credential.strip()))
        if user is None:
            return jsonify({"error": "Invalid token."}), 401

        payload = request.get_json(silent=True) or {}
        prefix = normalize_prefix(payload.get("prefix"))
        ip_address = parse_ipv4(payload.get("ip_address"))
        if ip_address is None:
            return jsonify({"error": "Enter a valid IPv4 address."}), 400
        if not is_valid_prefix(prefix):
            return jsonify({
                "error": "Prefix must be a lowercase DNS label, or blank for your primary hostname."
            }), 400
        if prefix == "" and is_reserved_label(user["username"]):
            return jsonify({"error": "That username cannot be used as a public hostname."}), 400

        fqdn = fqdn_for(user["username"], prefix, app.config["DOMAIN_SUFFIX"])
        dns = current_app.extensions["dns"]
        existing = storage.get_domain_by_prefix(user["id"], prefix)
        try:
            dns.upsert(fqdn, ip_address)
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400
        try:
            domain = storage.upsert_domain(user["id"], prefix, fqdn, ip_address)
        except ValueError as exc:
            if existing is None:
                dns.delete(fqdn, ip_address)
            return jsonify({"error": str(exc)}), 400
        return jsonify({"fqdn": domain["fqdn"], "ip_address": domain["ip_address"]})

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
    try:
        return create_app(domain_suffix)
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    app = launch()
    app.run(port=8000, debug=True)
