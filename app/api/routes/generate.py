# app/api/routes/generate.py
"""
API route for AI flashcard generation endpoint.

POST /api/generate
- Accepts: multipart/form-data (files) + JSON fields (settings, note_contents)
- Returns: JSON response with generated flashcards
"""

import tempfile
import os
from datetime import datetime, timezone
from typing import List
from fastapi import APIRouter, File, UploadFile, Form, Header, HTTPException, status
from app.models.request import GenerationSettings
from app.models.response import (
    GenerateFlashcardsResponse,
    GeneratedFlashcard,
    RateLimitInfo,
    ErrorResponse
)
from app.services.auth_service import auth_service
from app.services.rate_limiter import rate_limiter
from app.services.file_processor import file_processor
from app.services.openai_service import openai_service
from app.config import settings
import json

router = APIRouter()


@router.post(
    "/generate",
    response_model=GenerateFlashcardsResponse,
    responses={
        401: {"model": ErrorResponse, "description": "Unauthorized"},
        403: {"model": ErrorResponse, "description": "Forbidden - Not Premium"},
        429: {"model": ErrorResponse, "description": "Rate Limit Exceeded"},
        400: {"model": ErrorResponse, "description": "Bad Request"},
        500: {"model": ErrorResponse, "description": "Internal Server Error"},
    }
)
async def generate_flashcards(
    # Form fields (sent as multipart/form-data alongside files)
    settings_json: str = Form(..., description="JSON string of GenerationSettings"),
    note_contents_json: str = Form(None, description="JSON array of note content strings"),

    # Files (multipart)
    files: List[UploadFile] = File(None, description="Uploaded files (PDFs, images, etc.)"),

    # Auth header
    authorization: str = Header(..., description="Bearer {firebase_token}")
):
    """
    Generate AI flashcards from files and/or notes.

    **Authentication**: Requires Firebase ID token in Authorization header

    **Premium Only**: This endpoint is only available to Premium subscribers

    **Rate Limits**:
    - 30 generations per day
    - 900 generations per month

    **Request**:
    - files: List of uploaded files (PDF, images, text)
    - settings_json: JSON string with generation settings
    - note_contents_json: JSON array with note content strings

    **Response**:
    - success: Boolean indicating if generation succeeded
    - flashcards: Array of generated flashcard objects
    - count: Number of flashcards generated
    - rate_limit_info: Updated rate limit information
    """

    temp_files = []  # Track temp files for cleanup

    try:
        # ============================================================
        # 1. AUTHENTICATION
        # ============================================================
        if not authorization.startswith("Bearer "):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid authorization header format. Expected: Bearer {token}"
            )

        token = authorization.replace("Bearer ", "")

        try:
            decoded_token = await auth_service.verify_token(token)
            user_id = auth_service.get_user_id(decoded_token)
        except ValueError as e:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=str(e)
            )

        # ============================================================
        # 2. PREMIUM STATUS CHECK
        # ============================================================
        is_premium = await auth_service.check_premium_status(user_id)

        if not is_premium:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="AI flashcard generation is only available for Premium subscribers. "
                       "Upgrade to Premium to unlock this feature!"
            )

        # ============================================================
        # 3. RATE LIMITING
        # ============================================================
        rate_limit_result = await rate_limiter.check_and_increment(user_id)

        if not rate_limit_result.allowed:
            # Build rate limit response
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail={
                    "error": "rate_limit_exceeded",
                    "message": (
                        "Daily limit reached (30/day)" if rate_limit_result.reason == "daily_limit_exceeded"
                        else "Monthly limit reached (900/month)"
                    ),
                    "rate_limit_info": {
                        "daily_used": rate_limit_result.daily_used,
                        "daily_remaining": rate_limit_result.daily_remaining,
                        "monthly_used": rate_limit_result.monthly_used,
                        "monthly_remaining": rate_limit_result.monthly_remaining,
                        "reset_time": rate_limit_result.reset_time.isoformat(),
                    }
                }
            )

        # ============================================================
        # 4. PARSE REQUEST SETTINGS
        # ============================================================
        try:
            settings_dict = json.loads(settings_json)
            generation_settings = GenerationSettings(**settings_dict)
        except json.JSONDecodeError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid settings_json format. Must be valid JSON."
            )
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid generation settings: {str(e)}"
            )

        # Parse note contents (optional)
        note_contents = None
        if note_contents_json:
            try:
                note_contents = json.loads(note_contents_json)
                if not isinstance(note_contents, list):
                    raise ValueError("note_contents must be an array")
            except json.JSONDecodeError:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invalid note_contents_json format. Must be valid JSON array."
                )

        # ============================================================
        # 5. VALIDATE REQUEST HAS CONTENT
        # ============================================================
        has_files = files and len(files) > 0
        has_notes = note_contents and len(note_contents) > 0

        if not has_files and not has_notes:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No content provided. Please upload files or select notes."
            )

        # ============================================================
        # 6. PROCESS FILES
        # ============================================================
        combined_content_parts = []

        if has_files:
            # Validate file count
            if len(files) > settings.MAX_FILES_PER_REQUEST:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Too many files. Maximum {settings.MAX_FILES_PER_REQUEST} files allowed."
                )

            # Save and process each file
            for upload_file in files:
                # Create temp file
                suffix = os.path.splitext(upload_file.filename)[1]
                temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
                temp_files.append(temp_file.name)

                # Write uploaded content to temp file
                content = await upload_file.read()
                temp_file.write(content)
                temp_file.close()

                # Validate file size
                file_size = os.path.getsize(temp_file.name)
                if file_size > settings.MAX_FILE_SIZE:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"File {upload_file.filename} exceeds 25 MB limit"
                    )

                # Extract text from file
                try:
                    text = await file_processor.process_file(temp_file.name)
                    combined_content_parts.append(
                        f"[File: {upload_file.filename}]\n{text}\n"
                    )
                except ValueError as e:
                    print(f"⚠️ Warning: Failed to process {upload_file.filename}: {str(e)}")
                    continue

        # ============================================================
        # 7. PROCESS NOTES
        # ============================================================
        if has_notes:
            for i, note_content in enumerate(note_contents, 1):
                if note_content.strip():
                    combined_content_parts.append(
                        f"[Note {i}]\n{note_content.strip()}\n"
                    )

        # ============================================================
        # 8. VALIDATE COMBINED CONTENT
        # ============================================================
        if not combined_content_parts:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Could not extract text from any files or notes"
            )

        combined_content = "\n".join(combined_content_parts)

        # ============================================================
        # 9. GENERATE FLASHCARDS WITH GPT-4o
        # ============================================================
        try:
            generated_cards = await openai_service.generate_flashcards(
                content=combined_content,
                max_cards=generation_settings.max_cards,
                difficulty=generation_settings.difficulty,
                tags=generation_settings.tags,
                focus_area=generation_settings.focus_area
            )
        except ValueError as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"AI generation failed: {str(e)}"
            )

        # ============================================================
        # 10. BUILD RESPONSE
        # ============================================================
        rate_limit_info = RateLimitInfo(
            daily_used=rate_limit_result.daily_used,
            daily_limit=settings.RATE_LIMIT_DAILY,
            daily_remaining=rate_limit_result.daily_remaining,
            monthly_used=rate_limit_result.monthly_used,
            monthly_limit=settings.RATE_LIMIT_MONTHLY,
            monthly_remaining=rate_limit_result.monthly_remaining,
            reset_time=rate_limit_result.reset_time.isoformat()
        )

        response = GenerateFlashcardsResponse(
            success=True,
            flashcards=generated_cards,
            count=len(generated_cards),
            rate_limit_info=rate_limit_info,
            message=None
        )

        return response

    except HTTPException:
        # Re-raise HTTP exceptions (already formatted)
        raise

    except Exception as e:
        # Catch-all for unexpected errors
        import traceback
        error_details = traceback.format_exc()
        print(f"❌ Unexpected error in generate endpoint: {str(e)}")
        print(error_details)

        # In debug mode, return detailed error; in production, return generic message
        if settings.DEBUG:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Debug Error: {str(e)}\n\nTraceback:\n{error_details}"
            )
        else:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="An unexpected error occurred. Please try again."
            )

    finally:
        # ============================================================
        # 11. CLEANUP TEMP FILES
        # ============================================================
        for temp_file_path in temp_files:
            file_processor.cleanup_temp_file(temp_file_path)
