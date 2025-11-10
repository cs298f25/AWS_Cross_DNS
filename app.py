import ipaddress
import os
import sys

from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request

from database.db_storage import DatabaseStorage
from subdomains import Subdomains

MISSING_TOKEN_ERROR = {"error": "UNAUTHORIZED", "message": "Bearer token is missing"}
INVALID_TOKEN_ERROR = {"error": "UNAUTHORIZED", "message": "Bearer token is missing or malformed"}
INVALID_BODY_ERROR = {"error": "VALIDATION_ERROR", "message": "Request body must be a JSON object"}
MISSING_FIELDS_ERROR = {
    "error": "VALIDATION_ERROR",
    "message": "name, label, and ipAddress are required",
}
INVALID_IP_ERROR = {"error": "VALIDATION_ERROR", "message": "ipAddress must be a valid IPv4 address"}
FORBIDDEN_ERROR = {
    "error": "FORBIDDEN",
    "message": "Token does not authorize the requested student",
}


def create_app(subdomain_service):
    app = Flask(__name__)

    @app.route("/")
    def index():
        return render_template("index.html")

    @app.route("/subdomains", methods=["GET"])
    def list_subdomains():
        assignments_by_student = subdomain_service.list_subdomains()
        data = {
            student: [
                {
                    "subdomain": record.subdomain,
                    "ipAddress": record.ip_address,
                    "lastModifiedAt": record.last_modified_at,
                }
                for record in records
            ]
            for student, records in assignments_by_student.items()
        }
        return jsonify({"data": data})

    @app.route("/setip", methods=["POST"])
    def set_ip():
        auth_header = request.headers.get("Authorization")
        if not auth_header:
            return jsonify(MISSING_TOKEN_ERROR), 401
        if not auth_header.startswith("Bearer "):
            return jsonify(INVALID_TOKEN_ERROR), 401
        token = auth_header[len("Bearer ") :].strip()
        if not token:
            return jsonify(INVALID_TOKEN_ERROR), 401

        payload = request.get_json(silent=True)
        if not isinstance(payload, dict):
            return jsonify(INVALID_BODY_ERROR), 400

        name = payload.get("name")
        label = payload.get("label")
        ip_address = payload.get("ipAddress")

        if not all([name, label, ip_address]):
            return jsonify(MISSING_FIELDS_ERROR), 400

        try:
            ipaddress.IPv4Address(ip_address)
        except ValueError:
            return jsonify(INVALID_IP_ERROR), 400

        if not subdomain_service.validate_student_token(name, token):
            return jsonify(FORBIDDEN_ERROR), 403

        return (
            jsonify({"error": "NOT_IMPLEMENTED", "message": "Not implemented yet"}),
            501,
        )

    return app


if __name__ == "__main__":
    load_dotenv()
    domain_suffix = os.environ.get("DOMAIN_SUFFIX")
    if not domain_suffix:
        print("ERROR: DOMAIN_SUFFIX environment variable must be set", file=sys.stderr)
        sys.exit(1)

    storage = DatabaseStorage("database/dns.db", domain_suffix)
    subdomain_service = Subdomains(storage)
    app = create_app(subdomain_service)
    app.run(port=8000, debug=True)
