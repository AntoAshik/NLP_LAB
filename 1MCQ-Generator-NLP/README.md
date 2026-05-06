# MCQ Generator — AI-Powered Quiz Creator

An AI-powered web app that accepts PDF uploads, extracts text,
and generates Multiple Choice Questions using Claude AI.

---

## Project Structure

```
mcq_generator/
├── app.py                        ← Flask entry point (create_app)
├── config.py                     ← All app configuration / settings
├── requirements.txt              ← Python dependencies
├── .env.example                  ← Copy to .env and fill in your API key
│
├── uploads/                      ← Uploaded PDFs saved here (auto-created)
├── templates/
│   └── index.html                ← Single-page upload + quiz UI
├── static/
│   └── css/
│       └── style.css             ← App stylesheet
│
└── app/
    ├── __init__.py
    ├── routes/
    │   ├── __init__.py
    │   ├── upload_routes.py      ← GET /   and  POST /upload
    │   └── quiz_routes.py        ← POST /generate-quiz
    ├── services/
    │   ├── __init__.py
    │   ├── extractor.py          ← PDF → raw text  (pypdf)
    │   ├── chunker.py            ← raw text → list of chunks
    │   └── mcq_generator.py      ← chunks → MCQ JSON  (Claude API / mock)
    ├── utils/
    │   ├── __init__.py
    │   ├── cleaner.py            ← clean messy PDF text
    │   ├── file_utils.py         ← allowed_file(), get_file_size_mb()
    │   └── deduplicator.py       ← remove duplicate questions
    └── models/
        ├── __init__.py
        └── question.py           ← MCQQuestion dataclass
```

---

## Quick Start

### 1. Clone / navigate to the project folder
```bash
cd mcq_generator
```

### 2. Create and activate a virtual environment
```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS / Linux
python -m venv venv
source venv/bin/activate
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure environment variables
```bash
copy .env.example .env       # Windows
# cp .env.example .env       # macOS / Linux
```
Edit `.env` and set your `CLAUDE_API_KEY`.

### 5. Run the app
```bash
python app.py
```
Open your browser at **http://localhost:5000**

---

## API Endpoints

| Method | URL              | Description                             |
|--------|------------------|-----------------------------------------|
| GET    | `/`              | Upload form (HTML page)                 |
| POST   | `/upload`        | Upload a PDF, returns extracted text    |
| POST   | `/generate-quiz` | Generate MCQs from an uploaded file     |

### POST `/upload`
**Content-Type:** `multipart/form-data`  
**Body:** `file` = PDF file  
**Response:**
```json
{
  "message": "File uploaded and text extracted successfully.",
  "filename": "lecture.pdf",
  "file_path": "uploads/lecture.pdf",
  "text_preview": "First 300 characters of extracted text..."
}
```

### POST `/generate-quiz`
**Content-Type:** `application/json`  
**Body:**
```json
{
  "file_path": "uploads/lecture.pdf",
  "num_questions": 10
}
```
**Response:**
```json
{
  "message": "Quiz generated successfully.",
  "total_questions": 10,
  "questions": [
    {
      "question": "What is X?",
      "options": { "A": "...", "B": "...", "C": "...", "D": "..." },
      "answer": "B",
      "explanation": "Because..."
    }
  ]
}
```

---

## Switching to Real Claude API

By default, **mock mode is ON** (no API calls are made).

To enable the real Claude API:
1. Set `CLAUDE_API_KEY=your-key` in your `.env` file.
2. Set `USE_MOCK_LLM=false` in your `.env` file.
3. Restart the Flask server.

---

## Future Enhancements (Road Map)

- [ ] Support DOCX, XLSX, MP4 file uploads
- [ ] Store quiz results in a SQLite database
- [ ] User authentication (login / logout)
- [ ] Export quiz as PDF or Google Form
- [ ] Difficulty level selector (Easy / Medium / Hard)
- [ ] Sentence-aware chunking with NLTK or spaCy
- [ ] Fuzzy deduplication using `fuzzywuzzy`
