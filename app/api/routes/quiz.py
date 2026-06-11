# app/api/routes/quiz.py
"""
API route for AI quiz question generation endpoint.

POST /api/generate-quiz
- Accepts: JSON body (flashcard content + notes already extracted in-app)
- Returns: JSON response with generated quiz questions
"""

import logging
from fastapi import APIRouter, Header, HTTPException, status

logger = logging.getLogger(__name__)
from app.models.request import GenerateQuizRequest
from app.models.response import (
    GenerateQuizResponse,
    RateLimitInfo,
    ErrorResponse,
)
from app.services.auth_service import auth_service
from app.services.rate_limiter import rate_limiter
from app.services.openai_service import openai_service
from app.config import settings

router = APIRouter()


@router.post(
    "/generate-quiz",
    response_model=GenerateQuizResponse,
    responses={
        401: {"model": ErrorResponse, "description": "Unauthorized"},
        403: {"model": ErrorResponse, "description": "Forbidden - Not Premium"},
        429: {"model": ErrorResponse, "description": "Rate Limit Exceeded"},
        400: {"model": ErrorResponse, "description": "Bad Request"},
        500: {"model": ErrorResponse, "description": "Internal Server Error"},
    },
)
async def generate_quiz(
    body: GenerateQuizRequest,
    authorization: str = Header(..., description="Bearer {firebase_token}"),
):
    """
    Generate AI quiz questions from flashcard and note content.

    **Authentication**: Requires Firebase ID token in Authorization header

    **Premium Only**: This endpoint is only available to Premium subscribers

    **Rate Limits** (shared with flashcard generation):
    - 30 generations per day
    - 900 generations per month

    **Request** (JSON body):
    - flashcards: List of flashcard front/back pairs
    - notes: Optional list of note title+content pairs
    - settings: Quiz generation settings (count, difficulty, types, focus)

    **Response**:
    - success: Boolean indicating if generation succeeded
    - questions: Array of generated quiz question objects
    - count: Number of questions generated
    - rate_limit_info: Updated rate limit information
    """

    try:
        # ============================================================
        # 1. AUTHENTICATION
        # ============================================================
        if not authorization.startswith("Bearer "):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid authorization header format. Expected: Bearer {token}",
            )

        token = authorization.replace("Bearer ", "")

        try:
            decoded_token = await auth_service.verify_token(token)
            user_id = auth_service.get_user_id(decoded_token)
        except ValueError as e:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=str(e),
            )

        # ============================================================
        # 2. PREMIUM STATUS CHECK
        # ============================================================
        is_premium = await auth_service.check_premium_status(user_id)

        if not is_premium:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=(
                    "AI quiz generation is only available for Premium subscribers. "
                    "Upgrade to Premium to unlock this feature!"
                ),
            )

        # ============================================================
        # 3. RATE LIMITING (shared counter with flashcard generation)
        # ============================================================
        rate_limit_result = await rate_limiter.check_and_increment(user_id)

        if not rate_limit_result.allowed:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail={
                    "error": "rate_limit_exceeded",
                    "message": (
                        "Daily limit reached (30/day)"
                        if rate_limit_result.reason == "daily_limit_exceeded"
                        else "Monthly limit reached (900/month)"
                    ),
                    "rate_limit_info": {
                        "daily_used": rate_limit_result.daily_used,
                        "daily_remaining": rate_limit_result.daily_remaining,
                        "monthly_used": rate_limit_result.monthly_used,
                        "monthly_remaining": rate_limit_result.monthly_remaining,
                        "reset_time": rate_limit_result.reset_time.isoformat(),
                    },
                },
            )

        # ============================================================
        # 4. VALIDATE REQUEST HAS CONTENT
        # ============================================================
        if not body.has_content():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No content provided. Please include at least one flashcard or note.",
            )

        # ============================================================
        # 5. BUILD CONTENT STRING FROM FLASHCARDS + NOTES
        # ============================================================
        parts = []

        for fc in body.flashcards:
            entry = f"[Flashcard]\nQ: {fc.front}\nA: {fc.back}"
            if fc.difficulty:
                entry += f"\nDifficulty: {fc.difficulty}"
            parts.append(entry)

        if body.notes:
            for note in body.notes:
                if note.content.strip():
                    parts.append(f"[Note: {note.title}]\n{note.content.strip()}")

        content = "\n\n".join(parts)

        # ============================================================
        # 6. GENERATE QUIZ QUESTIONS WITH GPT-4o
        # ============================================================
        quiz_settings = body.settings
        try:
            generated_questions = await openai_service.generate_quiz_questions(
                content=content,
                question_count=quiz_settings.question_count,
                difficulty=quiz_settings.difficulty,
                question_types=quiz_settings.question_types,
                focus_area=quiz_settings.focus_area,
            )
        except ValueError as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"AI generation failed: {str(e)}",
            )

        # ============================================================
        # 7. BUILD RESPONSE
        # ============================================================
        rate_limit_info = RateLimitInfo(
            daily_used=rate_limit_result.daily_used,
            daily_limit=settings.RATE_LIMIT_DAILY,
            daily_remaining=rate_limit_result.daily_remaining,
            monthly_used=rate_limit_result.monthly_used,
            monthly_limit=settings.RATE_LIMIT_MONTHLY,
            monthly_remaining=rate_limit_result.monthly_remaining,
            reset_time=rate_limit_result.reset_time.isoformat(),
        )

        return GenerateQuizResponse(
            success=True,
            questions=generated_questions,
            count=len(generated_questions),
            rate_limit_info=rate_limit_info,
            message=None,
        )

    except HTTPException:
        raise

    except Exception as e:
        import traceback
        error_details = traceback.format_exc()
        logger.error(
            "❌ Unexpected error in generate-quiz endpoint: %s\n%s",
            str(e),
            error_details,
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error: {str(e)} | Traceback: {error_details}",
        )
