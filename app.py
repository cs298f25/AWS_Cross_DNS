from flask import Flask, render_template


def create_app() -> Flask:
    app = Flask(__name__)

    @app.route("/")
    def index() -> str:
        return render_template("index.html")

    return app


app = create_app()


if __name__ == "__main__":
    app.run(port=8000,debug=True)
