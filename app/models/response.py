# app/models/response.py
"""
Pydantic models for API responses.
"""

from typing import List, Optional
from pydantic import BaseModel, Field


class GeneratedFlashcard(BaseModel):
    """A single generated flashcard."""

    front_content: str = Field(
        ...,
        max_length=200,
        description="Front side content (question/term)"
    )

    back_content: str = Field(
        ...,
        max_length=800,
        description="Back side content (answer/definition)"
    )

    tag_id: str = Field(
        ...,
        description="Tag ID (definition, concept, formula, etc.)"
    )

    difficulty: str = Field(
        ...,
        description="Difficulty level (easy, medium, hard)"
    )

    hints: Optional[List[str]] = Field(
        default=None,
        description="Optional hints (max 5, each max 80 chars)"
    )

    notes: Optional[str] = Field(
        default=None,
        max_length=1000,
        description="Optional additional notes"
    )


class RateLimitInfo(BaseModel):
    """Rate limit information for the user."""

    daily_used: int = Field(..., description="Generations used today")
    daily_limit: int = Field(..., description="Daily generation limit")
    daily_remaining: int = Field(..., description="Remaining generations today")

    monthly_used: int = Field(..., description="Generations used this month")
    monthly_limit: int = Field(..., description="Monthly generation limit")
    monthly_remaining: int = Field(..., description="Remaining generations this month")

    reset_time: str = Field(..., description="When daily limit resets (ISO 8601 timestamp)")


class GenerateFlashcardsResponse(BaseModel):
    """Response model for flashcard generation."""

    success: bool = Field(..., description="Whether generation succeeded")

    flashcards: List[GeneratedFlashcard] = Field(
        default=[],
        description="Generated flashcards"
    )

    count: int = Field(..., description="Number of flashcards generated")

    rate_limit_info: RateLimitInfo = Field(
        ...,
        description="Updated rate limit information"
    )

    message: Optional[str] = Field(
        default=None,
        description="Optional message (warnings, etc.)"
    )


class GeneratedQuizQuestion(BaseModel):
    """A single generated quiz question."""

    question_text: str = Field(
        ...,
        max_length=500,
        description="The question text"
    )

    question_type: str = Field(
        ...,
        description="Question type: multipleChoice or trueFalse"
    )

    options: Optional[List[str]] = Field(
        default=None,
        description="Answer options (4 items for MCQ, null for True/False)"
    )

    correct_answer: str = Field(
        ...,
        description="Correct answer (one of options for MCQ; 'True' or 'False' for T/F)"
    )

    explanation: str = Field(
        ...,
        max_length=1000,
        description="Explanation justifying the correct answer"
    )

    difficulty: str = Field(
        ...,
        description="Difficulty level: easy, medium, or hard"
    )


class GenerateQuizResponse(BaseModel):
    """Response model for quiz generation."""

    success: bool = Field(..., description="Whether generation succeeded")

    questions: List[GeneratedQuizQuestion] = Field(
        default=[],
        description="Generated quiz questions"
    )

    count: int = Field(..., description="Number of questions generated")

    rate_limit_info: RateLimitInfo = Field(
        ...,
        description="Updated rate limit information"
    )

    message: Optional[str] = Field(
        default=None,
        description="Optional message (warnings, etc.)"
    )


class ErrorResponse(BaseModel):
    """Error response model."""

    error: str = Field(..., description="Error type")
    message: str = Field(..., description="Human-readable error message")
    details: Optional[dict] = Field(default=None, description="Additional error details")
