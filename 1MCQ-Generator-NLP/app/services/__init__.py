"""
app/services/__init__.py

Makes `services` a Python package.
Services contain the core business logic of the app:
  - extractor.py     → reads raw text from files
  - chunker.py       → splits text into LLM-friendly pieces
  - mcq_generator.py → calls Claude API to create questions
"""
