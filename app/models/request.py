# app/models/request.py
"""
Pydantic models for API request validation.
"""

from typing import List, Optional
from pydantic import BaseModel, Field, validator


class GenerationSettings(BaseModel):
    """Settings for AI flashcard generation."""

    max_cards: int = Field(
        default=10,
        ge=5,
        le=50,
        description="Maximum number of flashcards to generate (5-50)"
    )

    difficulty: str = Field(
        default="medium",
        description="Difficulty level: easy, medium, hard, or mixed"
    )

    tags: List[str] = Field(
        default=["definition", "concept", "process"],
        description="Tag IDs to focus on during generation"
    )

    focus_area: Optional[str] = Field(
        default=None,
        max_length=500,
        description="Optional focus area or specific instructions"
    )

    @validator("difficulty")
    def validate_difficulty(cls, v):
        """Validate difficulty level."""
        valid_difficulties = {"easy", "medium", "hard", "mixed"}
        if v.lower() not in valid_difficulties:
            raise ValueError(
                f"Invalid difficulty '{v}'. Must be one of: {', '.join(valid_difficulties)}"
            )
        return v.lower()

    @validator("tags")
    def validate_tags(cls, v):
        """Validate tag IDs."""
        if not v:
            raise ValueError("At least one tag must be selected")

        valid_tags = {
            "definition", "concept", "formula", "process",
            "example", "qa", "connection", "scenario",
            "comparison", "historical", "language", "visual"
        }

        invalid_tags = [tag for tag in v if tag not in valid_tags]
        if invalid_tags:
            raise ValueError(f"Invalid tag IDs: {', '.join(invalid_tags)}")

        return v


class GenerateFlashcardsRequest(BaseModel):
    """Request model for generating flashcards from files and notes."""

    # Files and notes are received as multipart form data
    # This model validates the JSON fields

    settings: GenerationSettings = Field(
        description="Generation settings"
    )

    note_contents: Optional[List[str]] = Field(
        default=None,
        description="Content from selected notes (already extracted)"
    )

    @validator("note_contents")
    def validate_note_contents(cls, v):
        """Validate note contents."""
        if v is not None:
            # Filter out empty notes
            v = [note.strip() for note in v if note.strip()]
            if not v:
                return None
        return v


# ============================================================
# Quiz Generation Models
# ============================================================

class QuizGenerationSettings(BaseModel):
    """Settings for AI quiz question generation."""

    question_count: int = Field(
        default=10,
        ge=5,
        le=20,
        description="Number of questions to generate (5-20)"
    )

    difficulty: str = Field(
        default="mixed",
        description="Difficulty level: easy, medium, hard, or mixed"
    )

    question_types: List[str] = Field(
        default=["multipleChoice", "trueFalse"],
        description="Question types to include"
    )

    focus_area: Optional[str] = Field(
        default=None,
        max_length=500,
        description="Optional focus area or specific instructions"
    )

    @validator("difficulty")
    def validate_difficulty(cls, v):
        valid = {"easy", "medium", "hard", "mixed"}
        if v.lower() not in valid:
            raise ValueError(f"difficulty must be one of: {', '.join(valid)}")
        return v.lower()

    @validator("question_types")
    def validate_question_types(cls, v):
        valid = {"multipleChoice", "trueFalse"}
        if not v:
            raise ValueError("At least one question_type is required")
        invalid = [t for t in v if t not in valid]
        if invalid:
            raise ValueError(f"Invalid question_types: {', '.join(invalid)}")
        return v


class FlashcardContent(BaseModel):
    """A single flashcard's content for quiz generation input."""

    front: str = Field(..., description="Front side of the flashcard (question/term)")
    back: str = Field(..., description="Back side of the flashcard (answer/definition)")
    difficulty: Optional[str] = Field(default=None, description="Flashcard difficulty hint")


class NoteContent(BaseModel):
    """A note's content for quiz generation input."""

    title: str = Field(..., description="Note title")
    content: str = Field(..., description="Note body text")


class GenerateQuizRequest(BaseModel):
    """Request body for POST /api/generate-quiz (JSON, not multipart)."""

    flashcards: List[FlashcardContent] = Field(
        default_factory=list,
        description="Flashcard content to base questions on"
    )

    notes: Optional[List[NoteContent]] = Field(
        default=None,
        description="Note content to base questions on"
    )

    settings: QuizGenerationSettings = Field(
        default_factory=QuizGenerationSettings,
        description="Quiz generation settings"
    )

    @validator("flashcards")
    def validate_flashcards(cls, v):
        # Filter out cards where both sides are empty
        return [fc for fc in v if fc.front.strip() or fc.back.strip()]

    def has_content(self) -> bool:
        """Return True if there is at least one flashcard or note to generate from."""
        has_flashcards = bool(self.flashcards)
        has_notes = bool(self.notes and any(n.content.strip() for n in self.notes))
        return has_flashcards or has_notes
