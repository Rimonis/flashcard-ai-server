# app/config.py
"""
Configuration management for the AI Flashcard Generation Server.
Loads environment variables and provides configuration settings.
"""

import os
import json
from typing import Optional
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()


class Settings:
    """Application configuration settings."""

    # ==================== Firebase Configuration ====================
    # Path to Firebase Admin SDK service account JSON file
    # Get this from: Firebase Console > Project Settings > Service Accounts
    # > Generate New Private Key
    FIREBASE_CREDENTIALS_PATH: str = os.getenv(
        "FIREBASE_CREDENTIALS_PATH",
        "./firebase-credentials.json"
    )

    # Firebase credentials as raw JSON string (for Railway/cloud deployments)
    # Set this to the entire contents of firebase-credentials.json
    FIREBASE_CREDENTIALS_JSON: str = os.getenv("FIREBASE_CREDENTIALS_JSON", "")

    # Firebase project ID (from Firebase console)
    FIREBASE_PROJECT_ID: str = os.getenv(
        "FIREBASE_PROJECT_ID",
        "qvise-flashcard-app"  # TODO: Replace with your actual project ID
    )

    # ==================== OpenAI Configuration ====================
    # OpenAI API key for GPT-4o
    # Get from: https://platform.openai.com/api-keys
    OPENAI_API_KEY: str = os.getenv(
        "OPENAI_API_KEY",
        ""  # REQUIRED: Must be set via environment variable
    )

    # OpenAI model to use (gpt-4o is cheapest and fastest)
    OPENAI_MODEL: str = os.getenv(
        "OPENAI_MODEL",
        "gpt-4o"
    )

    # Maximum tokens for OpenAI response
    # ~1,500 tokens for 10 flashcards in JSON format
    OPENAI_MAX_TOKENS: int = int(os.getenv("OPENAI_MAX_TOKENS", "2000"))

    # Temperature for generation (0.0 = deterministic, 1.0 = creative)
    # Use 0.7 for balanced creativity in flashcard generation
    OPENAI_TEMPERATURE: float = float(os.getenv("OPENAI_TEMPERATURE", "0.7"))

    # ==================== Rate Limiting Configuration ====================
    # Daily generation limit per user (Premium)
    RATE_LIMIT_DAILY: int = int(os.getenv("RATE_LIMIT_DAILY", "30"))

    # Monthly generation limit per user (Premium)
    RATE_LIMIT_MONTHLY: int = int(os.getenv("RATE_LIMIT_MONTHLY", "900"))

    # Firestore collection name for rate limit tracking
    RATE_LIMIT_COLLECTION: str = "user_rate_limits"

    # ==================== File Processing Configuration ====================
    # Maximum file size in bytes (25 MB)
    MAX_FILE_SIZE: int = int(os.getenv("MAX_FILE_SIZE", str(25 * 1024 * 1024)))

    # Maximum number of files per request
    MAX_FILES_PER_REQUEST: int = int(os.getenv("MAX_FILES_PER_REQUEST", "10"))

    # Supported file extensions
    SUPPORTED_FILE_EXTENSIONS: set = {
        ".pdf",      # PDF documents
        ".png",      # Images (OCR)
        ".jpg",
        ".jpeg",
        ".txt",      # Plain text
        ".docx",     # Word documents (future)
    }

    # ==================== Server Configuration ====================
    # Server host and port
    SERVER_HOST: str = os.getenv("SERVER_HOST", "0.0.0.0")
    SERVER_PORT: int = int(os.getenv("SERVER_PORT", "8000"))

    # CORS allowed origins (for Flutter web app)
    CORS_ORIGINS: list = [
        "http://localhost:3000",      # Flutter web dev
        "http://localhost:8080",
        "https://qvise.app",          # TODO: Replace with your production domain
        "https://*.qvise.app",        # Subdomains
    ]

    # Environment (development, staging, production)
    ENVIRONMENT: str = os.getenv("ENVIRONMENT", "development")

    # Enable debug logging
    DEBUG: bool = os.getenv("DEBUG", "True").lower() == "true"

    # ==================== Generation Defaults ====================
    # Default max cards if not specified in request
    DEFAULT_MAX_CARDS: int = 10

    # Min and max cards allowed
    MIN_CARDS: int = 5
    MAX_CARDS: int = 50

    # Default difficulty
    DEFAULT_DIFFICULTY: str = "medium"

    # Valid difficulty levels
    VALID_DIFFICULTIES: set = {"easy", "medium", "hard", "mixed"}

    # Default tags to focus on
    DEFAULT_TAGS: list = ["definition", "concept", "process"]

    # Valid tag IDs (from Flutter FlashcardTag)
    VALID_TAG_IDS: set = {
        "definition",
        "concept",
        "formula",
        "process",
        "example",
        "qa",
        "connection",
        "scenario",
        "comparison",
        "historical",
        "language",
        "visual",
    }

    # ==================== Quiz Generation ====================
    # Valid question types for quiz generation
    VALID_QUESTION_TYPES: set = {"multipleChoice", "trueFalse"}

    # Min and max questions per quiz
    MIN_QUIZ_QUESTIONS: int = 5
    MAX_QUIZ_QUESTIONS: int = 20

    # ==================== Validation ====================
    def validate(self) -> None:
        """Validate required configuration settings."""
        errors = []

        if not self.OPENAI_API_KEY:
            errors.append("OPENAI_API_KEY environment variable is required")

        if not self.FIREBASE_CREDENTIALS_JSON and not os.path.exists(self.FIREBASE_CREDENTIALS_PATH):
            errors.append(
                "Firebase credentials not found. Set FIREBASE_CREDENTIALS_JSON env var "
                f"or provide a credentials file at: {self.FIREBASE_CREDENTIALS_PATH}"
            )

        if self.RATE_LIMIT_DAILY <= 0:
            errors.append("RATE_LIMIT_DAILY must be greater than 0")

        if self.RATE_LIMIT_MONTHLY < self.RATE_LIMIT_DAILY:
            errors.append("RATE_LIMIT_MONTHLY must be >= RATE_LIMIT_DAILY")

        if errors:
            raise ValueError(
                "Configuration validation failed:\n" + "\n".join(f"- {e}" for e in errors)
            )


# Global settings instance
settings = Settings()
