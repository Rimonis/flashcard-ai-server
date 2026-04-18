# Dockerfile for Qvise AI Flashcard Generation Server
# Optimized for Google Cloud Run deployment

# Use official Python runtime as base image
FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Install system dependencies
# - tesseract-ocr: OCR engine for image text extraction
# - poppler-utils: PDF utilities
RUN apt-get update && apt-get install -y \
    tesseract-ocr \
    tesseract-ocr-eng \
    poppler-utils \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements file
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY ./app ./app

# Expose port (Cloud Run will set PORT env var)
ENV PORT=8080
EXPOSE ${PORT}

# Set environment variables
ENV PYTHONUNBUFFERED=1
ENV ENVIRONMENT=production

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
  CMD python -c "import requests; requests.get('http://localhost:${PORT}/health')"

# Run the application
CMD uvicorn app.main:app --host 0.0.0.0 --port ${PORT} --workers 1 --log-level info
