import os
import sys

from dotenv import load_dotenv
from flask import Flask, jsonify, render_template

from database.db_storage import DatabaseStorage
from subdomains import Subdomains


def create_app(subdomain_service):
    app = Flask(__name__)

    @app.route("/")
    def index():
        return render_template("index.html")

    @app.route("/subdomains", methods=["GET"])
    def list_subdomains():
        assignments = subdomain_service.list_subdomains()
        data = [
            {
                "subdomain": record.subdomain,
                "ipAddress": record.ip_address,
                "lastModifiedAt": record.last_modified_at,
            }
            for record in assignments
        ]
        return jsonify({"data": data})

    return app


if __name__ == "__main__":
    load_dotenv()
    domain_suffix = os.environ.get("DOMAIN_SUFFIX")
    if not domain_suffix:
        print("ERROR: DOMAIN_SUFFIX environment variable must be set")
        sys.exit(1)

    storage = DatabaseStorage("database/dns.db", domain_suffix)
    subdomain_service = Subdomains(storage)
    app = create_app(subdomain_service)
    app.run(port=8000, debug=True)
