"""
config.py — Centralised configuration for the MCQ Generator app.

All environment-specific settings live here.
In a real production app, sensitive values (API keys, secrets)
would be loaded from environment variables or a .env file.
"""

import os
from dotenv import load_dotenv

# Load .env file before reading any environment variables
load_dotenv(override=True)


class Config:
    """Base configuration shared across all environments."""

    # Flask secret key — used to sign session cookies
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-key-change-in-prod")

    # Folder where uploaded files will be temporarily stored
    UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), "uploads")

    # Maximum allowed file size: 16 MB
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024

    # Only these file types can be uploaded (add "docx", "xlsx", "mp4" later)
    ALLOWED_EXTENSIONS = {"pdf"}

    # Claude API key — set this in your environment before running
    CLAUDE_API_KEY = os.environ.get("CLAUDE_API_KEY", "your-claude-api-key-here")

    # Claude model to use
    CLAUDE_MODEL = "claude-3-5-sonnet-20241022"

    # How many MCQs to generate per text chunk
    MCQ_PER_CHUNK = 3

    # Max characters per text chunk sent to the LLM
    CHUNK_SIZE = 1500

    # How many characters overlap between consecutive chunks
    # (helps avoid cutting a sentence in half)
    CHUNK_OVERLAP = 150


class DevelopmentConfig(Config):
    """Settings for local development."""
    DEBUG = True


class ProductionConfig(Config):
    """Settings for production deployment."""
    DEBUG = False
