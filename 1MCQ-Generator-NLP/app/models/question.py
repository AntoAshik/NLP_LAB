"""
app/models/question.py — Data model for a single MCQ question.

Using Python dataclasses keeps this simple and dependency-free.
When you add a database later, replace this with a SQLAlchemy model.
"""

from dataclasses import dataclass, field
from typing import Dict


@dataclass
class MCQQuestion:
    """
    Represents one Multiple Choice Question.

    Attributes:
        question:    The question text.
        options:     A dict of 4 options: {"A": "...", "B": "...", "C": "...", "D": "..."}
        answer:      The key of the correct option, e.g. "B".
        explanation: A short explanation of why the answer is correct.
    """
    question: str
    options: Dict[str, str]
    answer: str
    explanation: str = ""

    def to_dict(self) -> dict:
        """
        Converts this MCQ into a plain dict (for JSON serialization).

        Returns:
            {"question": ..., "options": {...}, "answer": ..., "explanation": ...}
        """
        return {
            "question": self.question,
            "options": self.options,
            "answer": self.answer,
            "explanation": self.explanation
        }

    @classmethod
    def from_dict(cls, data: dict) -> "MCQQuestion":
        """
        Creates an MCQQuestion from a plain dict (e.g. from Claude's JSON output).

        Args:
            data: A dict with keys: question, options, answer, explanation.

        Returns:
            An MCQQuestion instance.
        """
        return cls(
            question=data.get("question", ""),
            options=data.get("options", {}),
            answer=data.get("answer", ""),
            explanation=data.get("explanation", "")
        )

    def is_valid(self) -> bool:
        """
        Basic validation: checks that required fields are present.

        Returns:
            True if the question has text, 4 options, and a valid answer key.
        """
        has_question = bool(self.question.strip())
        has_four_options = len(self.options) == 4
        has_valid_answer = self.answer in self.options
        return has_question and has_four_options and has_valid_answer
