"""
app/services/mcq_generator.py — Generates Multiple Choice Questions using LLMs.

This module supports:
  ✅ Mock mode (for development — no API calls)
  ✅ Google Gemini API
  ✅ Claude (Anthropic) API

RAG Integration:
  When called with RAG-retrieved context, the LLM receives only the most
  semantically relevant chunks, producing higher-quality, focused questions.

To switch modes:
  Set USE_MOCK_LLM=true/false and LLM_PROVIDER=gemini/claude in your .env file.
"""

import json
import re
import os


# ── Question format we expect from the LLM ────────────────────────────────────
# Each question is a dict:
# {
#   "question": "What is X?",
#   "options": {
#       "A": "Option A text",
#       "B": "Option B text",
#       "C": "Option C text",
#       "D": "Option D text"
#   },
#   "answer": "B",
#   "explanation": "Because..."
# }


def generate_mcqs_from_context(context_chunks: list[str], num_questions: int = 5) -> list[dict]:
    """
    Generate MCQs from a list of RAG-retrieved context chunks.

    This is the primary entry point for the RAG pipeline.
    It merges the retrieved chunks into a single context block
    and sends it to the LLM for question generation.

    Args:
        context_chunks: List of relevant text chunks retrieved via RAG.
        num_questions:  Total number of MCQs to generate.

    Returns:
        A list of MCQ dicts.
    """
    # Merge chunks into a single context, separated by markers
    merged_context = "\n\n---\n\n".join(context_chunks)

    use_mock = os.environ.get("USE_MOCK_LLM", "true").lower() == "true"

    if use_mock:
        return _mock_generate_mcqs(merged_context, num_questions)

    provider = os.environ.get("LLM_PROVIDER", "gemini").lower()

    if provider == "gemini":
        return _call_gemini_api(merged_context, num_questions)
    elif provider == "claude":
        return _call_claude_api(merged_context, num_questions)
    elif provider == "ollama":
        return _call_ollama_api(merged_context, num_questions)
    else:
        raise ValueError(f"Unknown LLM_PROVIDER: '{provider}'. Use 'gemini', 'claude', or 'ollama'.")


def generate_mcqs(text_chunk: str, num_questions: int = 3) -> list[dict]:
    """
    Legacy entry point: generate MCQs from a single text chunk.
    Kept for backward compatibility with the non-RAG pipeline.
    """
    use_mock = os.environ.get("USE_MOCK_LLM", "true").lower() == "true"

    if use_mock:
        return _mock_generate_mcqs(text_chunk, num_questions)

    provider = os.environ.get("LLM_PROVIDER", "gemini").lower()

    if provider == "gemini":
        return _call_gemini_api(text_chunk, num_questions)
    elif provider == "claude":
        return _call_claude_api(text_chunk, num_questions)
    elif provider == "ollama":
        return _call_ollama_api(text_chunk, num_questions)
    else:
        raise ValueError(f"Unknown LLM_PROVIDER: '{provider}'. Use 'gemini', 'claude', or 'ollama'.")


# ── MOCK implementation ────────────────────────────────────────────────────────

def _mock_generate_mcqs(text_chunk: str, num_questions: int) -> list[dict]:
    """
    Returns fake MCQs without calling any external API.
    Useful for development and testing.
    The questions reference words found in the actual chunk so they look realistic.
    """

    # Extract a few words from the chunk to make questions look relevant
    words = [w for w in text_chunk.split() if len(w) > 5][:5]
    topic = words[0] if words else "this topic"

    mock_questions = []
    for i in range(num_questions):
        mock_questions.append({
            "question": f"[MOCK Q{i+1}] Which of the following best describes '{topic}'?",
            "options": {
                "A": f"It is related to concept {i+1}A",
                "B": f"It is related to concept {i+1}B",
                "C": f"It is the correct understanding of {topic}",
                "D": f"It is unrelated to {topic}"
            },
            "answer": "C",
            "explanation": f"Option C correctly explains '{topic}' as described in the source material."
        })

    return mock_questions


# ── Google Gemini API implementation ───────────────────────────────────────────

def _call_gemini_api(text_chunk: str, num_questions: int) -> list[dict]:
    """
    Calls Google's Gemini API to generate MCQs.

    Requires:
        - `google-genai` package installed
        - GEMINI_API_KEY set in environment variables

    Args:
        text_chunk:     Text to base the questions on.
        num_questions:  Number of MCQs to request.

    Returns:
        Parsed list of MCQ dicts.
    """
    from google import genai
    from google.genai import types

    api_key = os.environ.get("GEMINI_API_KEY", "")
    if not api_key:
        raise EnvironmentError(
            "GEMINI_API_KEY is not set. Add it to your .env file. "
            "Get a free key at https://aistudio.google.com/apikey"
        )

    client = genai.Client(api_key=api_key)
    model_name = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")
    prompt = _build_rag_prompt(text_chunk, num_questions)

    response = client.models.generate_content(
        model=model_name,
        contents=prompt,
        config=types.GenerateContentConfig(
            temperature=0.7,
            max_output_tokens=4096,
        )
    )

    return _parse_response(response.text)


# ── Claude (Anthropic) API implementation ──────────────────────────────────────

def _call_claude_api(text_chunk: str, num_questions: int) -> list[dict]:
    """
    Calls Claude's messages API to generate MCQs.

    Requires:
        - `anthropic` package installed  (pip install anthropic)
        - CLAUDE_API_KEY set in environment variables

    Args:
        text_chunk:     Text to base the questions on.
        num_questions:  Number of MCQs to request.

    Returns:
        Parsed list of MCQ dicts.
    """

    import anthropic  # pip install anthropic

    api_key = os.environ.get("CLAUDE_API_KEY", "")
    if not api_key:
        raise EnvironmentError("CLAUDE_API_KEY is not set. Please add it to your environment.")

    client = anthropic.Anthropic(api_key=api_key)

    prompt = _build_rag_prompt(text_chunk, num_questions)

    message = client.messages.create(
        model=os.environ.get("CLAUDE_MODEL", "claude-3-5-sonnet-20241022"),
        max_tokens=4096,
        messages=[
            {
                "role": "user",
                "content": prompt
            }
        ]
    )

    response_text = message.content[0].text
    return _parse_response(response_text)


# ── Ollama API implementation ──────────────────────────────────────────────────

def _call_ollama_api(text_chunk: str, num_questions: int) -> list[dict]:
    """
    Calls a local Ollama instance to generate MCQs.
    
    Requires Ollama to be running locally on the default port (11434).
    You can set OLLAMA_MODEL in .env (defaults to 'llama3').
    """
    import urllib.request
    import urllib.error

    url = os.environ.get("OLLAMA_API_URL", "http://localhost:11434/api/generate")
    model_name = os.environ.get("OLLAMA_MODEL", "llama3")

    prompt = _build_rag_prompt(text_chunk, num_questions)

    data = {
        "model": model_name,
        "prompt": prompt,
        "stream": False,
        "format": "json",
        "options": {
            "temperature": 0.7
        }
    }

    req = urllib.request.Request(
        url, 
        data=json.dumps(data).encode('utf-8'), 
        headers={'Content-Type': 'application/json'}
    )
    
    try:
        with urllib.request.urlopen(req) as response:
            result = json.loads(response.read().decode('utf-8'))
            return _parse_response(result.get("response", ""))
    except urllib.error.URLError as e:
        print(f"[ERROR] Failed to connect to Ollama at {url}: {e}")
        return []


# ── Prompt Engineering ─────────────────────────────────────────────────────────

def _build_rag_prompt(context: str, num_questions: int) -> str:
    """
    Constructs an optimized RAG prompt for MCQ generation.

    The prompt instructs the LLM to:
    - Use ONLY the provided context (no hallucination)
    - Generate diverse, high-quality questions at varying difficulty levels
    - Return strictly valid JSON
    """

    return f"""You are an expert quiz maker and educator. You will generate high-quality multiple choice questions (MCQs) based STRICTLY on the provided context.

## RULES:
1. Generate exactly {num_questions} MCQs.
2. Each question MUST have exactly 4 options labeled A, B, C, D.
3. Only ONE option is correct per question.
4. Include a clear, concise explanation for each correct answer.
5. Questions should cover DIFFERENT topics from the context — avoid repetition.
6. Mix difficulty levels: include some easy recall questions and some that require understanding.
7. Base ALL questions ONLY on the provided context. Do NOT use outside knowledge.
8. Return ONLY a valid JSON array — no markdown fences, no extra text.

## JSON FORMAT (strictly follow this):
[
  {{
    "question": "Clear question text here?",
    "options": {{
      "A": "First option",
      "B": "Second option",
      "C": "Third option",
      "D": "Fourth option"
    }},
    "answer": "B",
    "explanation": "Brief explanation of why B is correct."
  }}
]

## CONTEXT (use ONLY this to generate questions):
\"\"\"
{context}
\"\"\"

Generate exactly {num_questions} MCQs as a JSON array. Return ONLY the JSON."""


def _build_prompt(text_chunk: str, num_questions: int) -> str:
    """Legacy prompt builder — kept for backward compatibility."""
    return _build_rag_prompt(text_chunk, num_questions)


# ── Response Parsing ───────────────────────────────────────────────────────────

def _parse_response(response_text: str) -> list[dict]:
    """
    Parses the LLM's text response into a Python list of MCQ dicts.

    The LLM should return a JSON array, but sometimes wraps it in
    markdown code fences (```json ... ```). We strip those first.

    Args:
        response_text: Raw text from the LLM's response.

    Returns:
        List of MCQ dicts, or empty list if parsing fails.
    """

    # Strip markdown code block fences if present (```json ... ```)
    cleaned = re.sub(r"```(?:json)?\s*", "", response_text).strip()
    cleaned = cleaned.replace("```", "").strip()

    try:
        questions = json.loads(cleaned)

        # Ensure it's a list
        if isinstance(questions, dict):
            questions = [questions]

        # Validate each question has the required fields
        valid_questions = []
        for q in questions:
            if all(k in q for k in ("question", "options", "answer")):
                if not q.get("explanation"):
                    q["explanation"] = ""
                valid_questions.append(q)

        return valid_questions

    except json.JSONDecodeError as e:
        print(f"[ERROR] Failed to parse LLM response as JSON: {e}")
        print(f"[DEBUG] Raw response:\n{response_text[:500]}")
        return []
