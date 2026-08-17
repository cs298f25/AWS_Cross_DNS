import os
import sys

from dotenv import load_dotenv
from flask import Flask, render_template


def create_app(domain_suffix):
    app = Flask(__name__)
    app.config["DOMAIN_SUFFIX"] = domain_suffix

    @app.route("/")
    def index():
        return render_template("index.html", domain_suffix=domain_suffix)

    return app


def launch():
    load_dotenv()
    domain_suffix = os.environ.get("DOMAIN_SUFFIX")
    if not domain_suffix:
        print("ERROR: DOMAIN_SUFFIX environment variable must be set", file=sys.stderr)
        sys.exit(1)
    return create_app(domain_suffix)


if __name__ == "__main__":
    app = launch()
    app.run(port=8000, debug=True)
