"""
app/routes/quiz_routes.py — Routes related to MCQ generation.

Blueprint: quiz_bp
Endpoints:
  POST /generate-quiz  → receives file_path (from the upload step),
                         runs the RAG pipeline, and returns JSON quiz
"""

from flask import Blueprint, request, jsonify, current_app

from app.services.extractor import extract_text
from app.services.chunker import split_into_chunks
from app.services.mcq_generator import generate_mcqs, generate_mcqs_from_context
from app.services.rag_engine import (
    build_vector_store,
    retrieve_diverse_chunks,
    cleanup_collection,
)
from app.utils.deduplicator import remove_duplicate_questions

# Create a Blueprint named "quiz"
quiz_bp = Blueprint("quiz", __name__)


@quiz_bp.route("/generate-quiz", methods=["POST"])
def generate_quiz():
    """
    Full RAG pipeline:
      1. Extract text from the uploaded file
      2. Chunk the text
      3. Embed chunks into a vector store
      4. Retrieve diverse, relevant chunks
      5. Generate MCQs from the retrieved context
      6. Deduplicate and return

    Expects a JSON body:
    {
        "file_path": "uploads/my_document.pdf",
        "num_questions": 10,
        "use_rag": true          ← optional, defaults to true
    }
    """

    # ── Step 1: Parse the request body ─────────────────────────────────────────
    data = request.get_json()

    if not data or "file_path" not in data:
        return jsonify({"error": "Missing 'file_path' in request body"}), 400

    file_path = data["file_path"]
    num_questions = data.get("num_questions", 10)
    use_rag = data.get("use_rag", True)

    # ── Step 2: Extract text from the file ─────────────────────────────────────
    try:
        raw_text = extract_text(file_path)
    except FileNotFoundError:
        return jsonify({"error": f"File not found: {file_path}"}), 404
    except Exception as e:
        return jsonify({"error": f"Text extraction failed: {str(e)}"}), 500

    if not raw_text.strip():
        return jsonify({"error": "No text could be extracted from the file."}), 422

    # ── Step 3: Split text into manageable chunks ───────────────────────────────
    chunk_size = current_app.config.get("CHUNK_SIZE", 1500)
    chunk_overlap = current_app.config.get("CHUNK_OVERLAP", 150)
    chunks = split_into_chunks(raw_text, chunk_size=chunk_size, overlap=chunk_overlap)

    if not chunks:
        return jsonify({"error": "Text could not be split into chunks."}), 422

    # ── Decide: RAG pipeline vs legacy pipeline ────────────────────────────────
    if use_rag:
        return _rag_pipeline(chunks, num_questions)
    else:
        return _legacy_pipeline(chunks, num_questions)


def _rag_pipeline(chunks: list[str], num_questions: int):
    """
    RAG-based MCQ generation:
      1. Embed all chunks into a vector store
      2. Retrieve a diverse set of relevant chunks
      3. Send retrieved context to the LLM in one shot
      4. Deduplicate and return
    """
    collection_name = None

    try:
        # ── Build the vector store ─────────────────────────────────────────────
        collection_name = build_vector_store(chunks)

        # ── Retrieve diverse chunks ────────────────────────────────────────────
        # We retrieve more chunks for more questions
        num_groups = max(3, num_questions // 2)
        chunks_per_group = 2

        relevant_chunks = retrieve_diverse_chunks(
            collection_name=collection_name,
            num_groups=num_groups,
            chunks_per_group=chunks_per_group
        )

        if not relevant_chunks:
            return jsonify({"error": "No relevant content could be retrieved."}), 422

        # ── Generate MCQs from retrieved context ───────────────────────────────
        all_questions = generate_mcqs_from_context(
            context_chunks=relevant_chunks,
            num_questions=num_questions
        )

        if not all_questions:
            return jsonify({"error": "No questions could be generated."}), 500

        # ── Deduplicate ────────────────────────────────────────────────────────
        unique_questions = remove_duplicate_questions(all_questions)
        unique_questions = unique_questions[:num_questions]

        return jsonify({
            "message": "Quiz generated successfully using RAG.",
            "pipeline": "rag",
            "total_chunks": len(chunks),
            "retrieved_chunks": len(relevant_chunks),
            "total_questions": len(unique_questions),
            "questions": unique_questions
        }), 200

    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({"error": f"RAG pipeline error: {str(e)}"}), 500

    finally:
        # Always clean up the vector store
        if collection_name:
            cleanup_collection(collection_name)


def _legacy_pipeline(chunks: list[str], num_questions: int):
    """
    Legacy pipeline: generates MCQs chunk-by-chunk (no RAG).
    Kept for fallback / comparison.
    """
    all_questions = []

    for i, chunk in enumerate(chunks):
        try:
            questions = generate_mcqs(
                chunk,
                num_questions=current_app.config.get("MCQ_PER_CHUNK", 3)
            )
            all_questions.extend(questions)
        except Exception as e:
            print(f"[WARNING] MCQ generation failed for chunk {i}: {e}")

    if not all_questions:
        return jsonify({"error": "No questions could be generated."}), 500

    unique_questions = remove_duplicate_questions(all_questions)
    if num_questions:
        unique_questions = unique_questions[:num_questions]

    return jsonify({
        "message": "Quiz generated successfully (legacy pipeline).",
        "pipeline": "legacy",
        "total_questions": len(unique_questions),
        "questions": unique_questions
    }), 200
