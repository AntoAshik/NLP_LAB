"""
app/routes/upload_routes.py — Routes related to file uploads.

Blueprint: upload_bp
Endpoints:
  GET  /          → renders the upload form (index.html)
  POST /upload    → receives the uploaded file, saves it, extracts text
"""

import os
from flask import Blueprint, request, jsonify, render_template, current_app
from werkzeug.utils import secure_filename

from app.services.extractor import extract_text
from app.utils.file_utils import allowed_file

# Create a Blueprint named "upload"
upload_bp = Blueprint("upload", __name__)


@upload_bp.route("/", methods=["GET"])
def index():
    """
    Home page — shows the file upload form.
    """
    return render_template("index.html")


@upload_bp.route("/upload", methods=["POST"])
def upload_file():
    """
    Accepts a POST request with a file attached.
    1. Validates the file type.
    2. Saves it to the uploads/ folder.
    3. Extracts raw text from the file.
    4. Returns the extracted text as JSON (for the quiz step to use).
    """

    # ── Step 1: Check a file was actually sent ─────────────────────────────────
    if "file" not in request.files:
        return jsonify({"error": "No file part in the request"}), 400

    file = request.files["file"]

    # Empty filename means no file was selected
    if file.filename == "":
        return jsonify({"error": "No file selected"}), 400

    # ── Step 2: Validate file extension ────────────────────────────────────────
    if not allowed_file(file.filename, current_app.config["ALLOWED_EXTENSIONS"]):
        return jsonify({"error": "File type not allowed. Only PDF is supported for now."}), 415

    # ── Step 3: Save the file safely ───────────────────────────────────────────
    # secure_filename() strips dangerous characters from the filename
    filename = secure_filename(file.filename)
    upload_folder = current_app.config["UPLOAD_FOLDER"]
    os.makedirs(upload_folder, exist_ok=True)          # create folder if missing
    save_path = os.path.join(upload_folder, filename)
    file.save(save_path)

    # ── Step 4: Extract text from the saved file ───────────────────────────────
    try:
        extracted_text = extract_text(save_path)
    except Exception as e:
        return jsonify({"error": f"Text extraction failed: {str(e)}"}), 500

    # Return the file path and a preview of the extracted text
    return jsonify({
        "message": "File uploaded and text extracted successfully.",
        "filename": filename,
        "file_path": save_path,
        "text_preview": extracted_text[:300] + "..." if len(extracted_text) > 300 else extracted_text
    }), 200
