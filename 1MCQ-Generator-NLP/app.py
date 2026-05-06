"""
app.py — Main entry point for the MCQ Generator Flask app.

This file initializes the Flask app, loads configuration,
and registers all route Blueprints.
"""

from dotenv import load_dotenv
load_dotenv(override=True)  # Load .env before anything else (override=True forces re-read)

from flask import Flask
from app.routes.upload_routes import upload_bp
from app.routes.quiz_routes import quiz_bp


def create_app():
    """
    Application factory function.
    Returns a configured Flask app instance.
    Using a factory makes it easier to test and extend later.
    """
    app = Flask(
        __name__,
        template_folder="templates",   # HTML templates live here
        static_folder="static"          # CSS/JS assets live here
    )

    # ── Configuration ──────────────────────────────────────────────────────────
    app.config["SECRET_KEY"] = "change-me-in-production"    # used for sessions / flash messages
    app.config["UPLOAD_FOLDER"] = "uploads"                  # where uploaded files are saved
    app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024     # 16 MB upload limit
    app.config["ALLOWED_EXTENSIONS"] = {"pdf"}               # add "docx", "xlsx" later

    # ── Register Blueprints (route groups) ─────────────────────────────────────
    app.register_blueprint(upload_bp)   # handles /upload
    app.register_blueprint(quiz_bp)     # handles /generate-quiz

    return app


# ── Run the development server ─────────────────────────────────────────────────
if __name__ == "__main__":
    app = create_app()
    app.run(debug=True, port=5000)
