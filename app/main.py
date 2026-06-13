# app/main.py
"""
Main FastAPI application for AI Flashcard Generation Server.

This server provides AI-powered flashcard and quiz generation using Gemini 2.5 Flash
for the Qvise Flutter app (Premium feature only).

Features:
- Firebase authentication
- Firestore rate limiting (30/day, 900/month)
- Multi-file processing (PDF, images, text)
- Gemini 2.5 Flash flashcard and quiz generation
- CORS support for Flutter web
"""

import sys
sys.stdout.reconfigure(encoding='utf-8')
sys.stderr.reconfigure(encoding='utf-8')

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from app.config import settings
from app.api.routes import generate
from app.api.routes import quiz

# ============================================================
# VALIDATE CONFIGURATION ON STARTUP
# ============================================================
try:
    settings.validate()
    print("✅ Configuration validated successfully")
except ValueError as e:
    print(f"❌ Configuration error: {e}")
    print("\nPlease set required environment variables:")
    print("  - GEMINI_API_KEY")
    print("  - FIREBASE_CREDENTIALS_PATH")
    print("\nExiting...")
    exit(1)

# ============================================================
# CREATE FASTAPI APP
# ============================================================
app = FastAPI(
    title="Qvise AI Flashcard Generation Server",
    description=(
        "AI-powered flashcard and quiz generation service using Gemini 2.5 Flash. "
        "Premium-only feature with rate limiting."
    ),
    version="1.0.0",
    docs_url="/docs" if settings.DEBUG else None,  # Disable docs in production
    redoc_url="/redoc" if settings.DEBUG else None,
)

# ============================================================
# CONFIGURE CORS
# ============================================================
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["POST", "GET", "OPTIONS"],
    allow_headers=["*"],
)

# ============================================================
# INCLUDE API ROUTES
# ============================================================
app.include_router(
    generate.router,
    prefix="/api",
    tags=["Generation"]
)
app.include_router(
    quiz.router,
    prefix="/api",
    tags=["Quiz"]
)

# ============================================================
# HEALTH CHECK ENDPOINT
# ============================================================
@app.get("/")
async def root():
    """Root endpoint - health check."""
    return {
        "service": "Qvise AI Flashcard Generation Server",
        "status": "running",
        "version": "1.0.0",
        "environment": settings.ENVIRONMENT
    }

@app.get("/health")
async def health_check():
    """Health check endpoint for monitoring."""
    return {
        "status": "healthy",
        "environment": settings.ENVIRONMENT,
        "gemini_model": settings.GEMINI_MODEL,
        "rate_limits": {
            "daily": settings.RATE_LIMIT_DAILY,
            "monthly": settings.RATE_LIMIT_MONTHLY
        }
    }

# ============================================================
# ERROR HANDLERS
# ============================================================
@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """Global exception handler for unhandled errors."""
    print(f"❌ Unhandled exception: {exc}")

    return JSONResponse(
        status_code=500,
        content={
            "error": "internal_server_error",
            "message": "An unexpected error occurred. Please try again.",
            "details": str(exc) if settings.DEBUG else None
        }
    )

# ============================================================
# STARTUP EVENT
# ============================================================
@app.on_event("startup")
async def startup_event():
    """Run on server startup."""
    print("\n" + "=" * 80)
    print("🚀 Starting Qvise AI Flashcard Generation Server")
    print("=" * 80)
    print(f"Environment: {settings.ENVIRONMENT}")
    print(f"Gemini Model: {settings.GEMINI_MODEL}")
    print(f"Firebase Project: {settings.FIREBASE_PROJECT_ID}")
    print(f"Rate Limits: {settings.RATE_LIMIT_DAILY}/day, {settings.RATE_LIMIT_MONTHLY}/month")
    print(f"Server: http://{settings.SERVER_HOST}:{settings.SERVER_PORT}")
    print("Endpoints:")
    print(f"  POST /api/generate       - AI flashcard generation")
    print(f"  POST /api/generate-quiz  - AI quiz question generation")
    print("=" * 80 + "\n")

# ============================================================
# SHUTDOWN EVENT
# ============================================================
@app.on_event("shutdown")
async def shutdown_event():
    """Run on server shutdown."""
    print("\n" + "=" * 80)
    print("🛑 Shutting down Qvise AI Flashcard Generation Server")
    print("=" * 80 + "\n")

# ============================================================
# RUN SERVER (for development)
# ============================================================
if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host=settings.SERVER_HOST,
        port=settings.SERVER_PORT,
        reload=settings.DEBUG,  # Auto-reload on code changes in dev mode
        log_level="info" if settings.DEBUG else "warning"
    )
