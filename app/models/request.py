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
