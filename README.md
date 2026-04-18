# Qvise AI Flashcard Generation Server

FastAPI server for AI-powered flashcard generation using GPT-4o. Premium-only feature for the Qvise Flutter app.

## Features

- ✅ Firebase authentication with token verification
- ✅ Firestore-based rate limiting (30/day, 900/month)
- ✅ Multi-file processing (PDF, images, text files)
- ✅ GPT-4o flashcard generation with intelligent tagging
- ✅ CORS support for Flutter web/mobile apps
- ✅ Docker containerization for Cloud Run deployment

## Tech Stack

- **Framework**: FastAPI
- **AI**: OpenAI GPT-4o
- **Auth**: Firebase Admin SDK
- **Rate Limiting**: Cloud Firestore (transaction-based)
- **File Processing**: pypdf (PDF), pytesseract (OCR)
- **Deployment**: Google Cloud Run

## Quick Start

### Prerequisites

1. Python 3.11+
2. Firebase project with Admin SDK credentials
3. OpenAI API key
4. Tesseract OCR engine (for image processing)

### Installation

1. Clone the repository:
```bash
git clone https://github.com/your-username/flashcard-ai-server.git
cd flashcard-ai-server
```

2. Create virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Install Tesseract OCR:
- **macOS**: `brew install tesseract`
- **Ubuntu**: `sudo apt-get install tesseract-ocr`
- **Windows**: Download from https://github.com/tesseract-ocr/tesseract

5. Set up environment variables:
```bash
cp .env.example .env
# Edit .env with your credentials
```

6. Download Firebase Admin SDK credentials:
- Go to Firebase Console > Project Settings > Service Accounts
- Click "Generate New Private Key"
- Save as `firebase-credentials.json` in project root

### Running Locally

```bash
python app/main.py
```

Server will start at: http://localhost:8000

API docs: http://localhost:8000/docs

### Testing the API

```bash
# Health check
curl http://localhost:8000/health

# Generate flashcards (requires auth token)
curl -X POST http://localhost:8000/api/generate \
  -H "Authorization: Bearer YOUR_FIREBASE_TOKEN" \
  -F "settings_json={\"max_cards\":10,\"difficulty\":\"medium\",\"tags\":[\"definition\",\"concept\"]}" \
  -F "files=@test.pdf"
```

## Project Structure

```
flashcard-ai-server/
├── app/
│   ├── main.py                     # FastAPI application
│   ├── config.py                   # Configuration settings
│   ├── api/routes/
│   │   └── generate.py             # /api/generate endpoint
│   ├── services/
│   │   ├── auth_service.py         # Firebase authentication
│   │   ├── rate_limiter.py         # Firestore rate limiting
│   │   ├── file_processor.py       # PDF/OCR processing
│   │   └── openai_service.py       # GPT-4o integration
│   └── models/
│       ├── request.py              # Request models
│       └── response.py             # Response models
├── requirements.txt                # Python dependencies
├── Dockerfile                      # Docker configuration
├── .env.example                    # Environment template
└── README.md                       # This file
```

## API Reference

### POST /api/generate

Generate AI flashcards from files and/or notes.

**Authentication**: Bearer token (Firebase ID token)

**Rate Limits**:
- 30 generations per day
- 900 generations per month

**Request** (multipart/form-data):
```json
{
  "settings_json": "{\"max_cards\":10,\"difficulty\":\"medium\",\"tags\":[\"definition\"]}",
  "note_contents_json": "[\"Note 1 content\", \"Note 2 content\"]",
  "files": [file1.pdf, file2.png]
}
```

**Response**:
```json
{
  "success": true,
  "flashcards": [
    {
      "front_content": "What is mitosis?",
      "back_content": "Cell division process...",
      "tag_id": "definition",
      "difficulty": "medium",
      "hints": ["Think about cell reproduction"],
      "notes": "Key concept in biology"
    }
  ],
  "count": 10,
  "rate_limit_info": {
    "daily_used": 5,
    "daily_remaining": 25,
    "monthly_used": 50,
    "monthly_remaining": 850,
    "reset_time": "2024-10-26T00:00:00Z"
  }
}
```

## Deployment to Google Cloud Run

### 1. Build Docker Image

```bash
docker build -t gcr.io/YOUR_PROJECT_ID/flashcard-ai-server .
```

### 2. Push to Google Container Registry

```bash
docker push gcr.io/YOUR_PROJECT_ID/flashcard-ai-server
```

### 3. Deploy to Cloud Run

```bash
gcloud run deploy flashcard-ai-server \
  --image gcr.io/YOUR_PROJECT_ID/flashcard-ai-server \
  --platform managed \
  --region us-central1 \
  --allow-unauthenticated \
  --set-env-vars ENVIRONMENT=production \
  --set-secrets OPENAI_API_KEY=openai-api-key:latest \
  --set-secrets FIREBASE_CREDENTIALS_PATH=/secrets/firebase-credentials.json
```

### 4. Update Flutter App

Update `lib/core/constants/api_constants.dart`:
```dart
static const String prodServerUrl = 'https://YOUR-SERVICE-URL.run.app';
```

## Environment Variables

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `OPENAI_API_KEY` | ✅ | - | OpenAI API key |
| `FIREBASE_CREDENTIALS_PATH` | ✅ | `./firebase-credentials.json` | Path to Firebase Admin SDK JSON |
| `FIREBASE_PROJECT_ID` | ✅ | - | Firebase project ID |
| `OPENAI_MODEL` | ❌ | `gpt-4o` | OpenAI model to use |
| `OPENAI_MAX_TOKENS` | ❌ | `2000` | Max response tokens |
| `RATE_LIMIT_DAILY` | ❌ | `30` | Daily generation limit |
| `RATE_LIMIT_MONTHLY` | ❌ | `900` | Monthly generation limit |
| `SERVER_PORT` | ❌ | `8000` | Server port |
| `ENVIRONMENT` | ❌ | `development` | Environment (dev/prod) |
| `DEBUG` | ❌ | `True` | Enable debug mode |

## Cost Estimation

**Per Generation** (~10 flashcards):
- Input: ~3,700 tokens ($0.009)
- Output: ~1,500 tokens ($0.015)
- **Total**: ~$0.024 per generation

**Monthly Cost** (at 30% Premium user adoption):
- 300 Premium users × 10 gen/day × 15 days/month = 45,000 generations
- 45,000 × $0.024 = **$1,080/month** in OpenAI costs

**Revenue** (1,000 Premium users at $6.99/month):
- $6,990/month revenue
- $1,080 AI cost
- **Profit**: $5,910/month (85% margin)

## Security

- ✅ Firebase token verification on every request
- ✅ Premium status check before generation
- ✅ Transaction-based rate limiting (prevents race conditions)
- ✅ File size validation (25 MB limit)
- ✅ Supported file type validation
- ✅ Automatic temp file cleanup
- ✅ CORS configured for Flutter app origins only

## Troubleshooting

### "Tesseract not found" error
Install Tesseract OCR engine (see Prerequisites section)

### "Firebase credentials not found" error
Ensure `firebase-credentials.json` exists and path is correct in `.env`

### "OpenAI API error"
Check that `OPENAI_API_KEY` is set correctly and has sufficient quota

### Rate limit errors in development
Check Firestore rules allow read/write to `user_rate_limits` collection

## License

Proprietary - Qvise Flashcard App

## Support

For issues or questions, contact: support@qvise.app

---

**Version**: 1.0.0
**Last Updated**: October 2024
