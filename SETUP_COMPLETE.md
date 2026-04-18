# ✅ Qvise AI Flashcard Server - Setup Complete!

## 🎉 Status: Server is Running Successfully

Your AI flashcard generation server is now running at:
- **Server URL**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/health

---

## 📋 What Was Set Up

### 1. Python Environment ✅
- Python 3.13.5
- Virtual environment created and activated
- All dependencies installed (including python-dotenv fix)

### 2. System Dependencies ✅
- Tesseract OCR installed and added to PATH

### 3. Configuration ✅
- `.env` file created with:
  - ✅ OpenAI API Key
  - ✅ Firebase credentials path
  - ✅ Firebase Project ID: `qvise-test-1`
- `firebase-credentials.json` in place

### 4. Server Status ✅
- FastAPI server running on port 8000
- Firebase Admin SDK initialized
- Configuration validated successfully

---

## 🧪 How to Test the API

### Step 1: Get Your Firebase Token

1. **Run your Qvise Flutter app**
2. **Sign in** to your account
3. **Go to Profile tab** (bottom navigation)
4. **Scroll down** and tap **"🔑 Get API Token (DEBUG)"**
5. **Tap "Get Token"** button
6. **Tap "Copy to Clipboard"**
7. Your token is now copied!

### Step 2: Test with Swagger UI (Easiest)

1. Open http://localhost:8000/docs in your browser
2. Find **POST /api/generate**
3. Click **"Try it out"**
4. Fill in the form:
   - **Authorization** header: `Bearer YOUR_TOKEN_HERE` (paste your copied token)
   - **files**: Upload `test_note.txt` (click "Choose File")
   - **settings_json**:
     ```json
     {"max_cards":5,"difficulty":"medium","tags":["definition","concept"]}
     ```
5. Click **"Execute"**
6. See the generated flashcards in the response!

### Step 3: Test with Python Script (Alternative)

```bash
# 1. Edit test_api.py
notepad test_api.py
# Replace FIREBASE_TOKEN = "YOUR_FIREBASE_TOKEN_HERE" with your actual token

# 2. Run the test
python test_api.py
```

---

## 📊 Expected Response

```json
{
  "success": true,
  "flashcards": [
    {
      "front_content": "What is photosynthesis?",
      "back_content": "The process by which green plants use sunlight to synthesize nutrients from carbon dioxide and water, occurring in chloroplasts and producing oxygen as a byproduct.",
      "tag_id": "definition",
      "difficulty": "medium",
      "hints": ["Think about plant biology", "Involves sunlight and chloroplasts"],
      "notes": "Key biological process essential for life on Earth"
    }
  ],
  "count": 1,
  "rate_limit_info": {
    "daily_used": 1,
    "daily_limit": 30,
    "daily_remaining": 29,
    "monthly_used": 1,
    "monthly_limit": 900,
    "monthly_remaining": 899,
    "reset_time": "2025-10-26T00:00:00Z"
  }
}
```

---

## 🚀 Daily Usage

### Starting the Server

```bash
# Navigate to project
cd d:\Codes\Test\Python\flashcard-ai-server

# Activate virtual environment
venv\Scripts\activate

# Start server
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Stopping the Server

Press `CTRL+C` in the terminal

---

## 📁 Important Files

| File | Purpose |
|------|---------|
| `.env` | Environment variables (API keys) |
| `firebase-credentials.json` | Firebase service account |
| `test_note.txt` | Sample test file |
| `test_api.py` | Python test script |
| `app/main.py` | Server entry point |
| `app/config.py` | Configuration settings |

---

## 🔧 API Endpoints

### POST /api/generate
**Generate flashcards from files/notes**

**Headers:**
- `Authorization: Bearer {firebase_token}`

**Form Data:**
- `files` (optional): PDF, images, or text files
- `settings_json` (required): JSON with generation settings
- `note_contents_json` (optional): JSON array of note strings

**Settings Format:**
```json
{
  "max_cards": 10,          // 5-50
  "difficulty": "medium",   // easy|medium|hard|mixed
  "tags": ["definition", "concept"],  // At least 1 tag
  "focus_area": "optional topic"      // Optional, max 500 chars
}
```

**Valid Tags:**
- `definition`, `concept`, `formula`, `process`, `example`, `qa`
- `connection`, `scenario`, `comparison`, `historical`, `language`, `visual`

### GET /health
**Check server health**

Returns: Server status, model info, rate limits

### GET /
**Root endpoint**

Returns: Service info and version

---

## 💰 Cost Estimate

**Per Generation** (~10 flashcards):
- Input: ~3,700 tokens ($0.009)
- Output: ~1,500 tokens ($0.015)
- **Total**: ~$0.024 per generation

**Monthly** (300 Premium users × 10 gen/day × 15 days):
- 45,000 generations × $0.024 = **$1,080/month**

**Revenue** (1,000 Premium @ $6.99/month):
- Revenue: $6,990/month
- AI cost: $1,080/month
- **Profit**: $5,910/month (85% margin)

---

## 🐛 Troubleshooting

### Server won't start
```bash
# Make sure virtual environment is activated
venv\Scripts\activate

# Reinstall dependencies
pip install -r requirements.txt

# Check .env file exists
dir .env
```

### "OPENAI_API_KEY not found" error
- Check `.env` file has `OPENAI_API_KEY=sk-proj-...`
- Restart the server after editing `.env`

### "Firebase credentials not found" error
- Check `firebase-credentials.json` exists in project root
- Verify `FIREBASE_CREDENTIALS_PATH=./firebase-credentials.json` in `.env`

### Token expired error
- Get a new token from Flutter app (tokens expire after 1 hour)
- Use the debug screen: Profile tab → "🔑 Get API Token"

### Rate limit exceeded (429)
- Default limits: 30/day, 900/month per user
- Reset at midnight UTC
- Check `rate_limit_info` in response for remaining quota

---

## 🧹 Before Production

**Remove these debug files:**
```bash
# Flutter app
lib/debug_token_screen.dart
lib/debug_floating_button.dart

# In profile_tab.dart, remove:
# - Import: import 'package:qvise/debug_token_screen.dart';
# - The "Get API Token" ListTile (lines 252-266)
```

**Deploy to Cloud Run:**
```bash
# Build Docker image
docker build -t gcr.io/qvise-test-1/flashcard-ai-server .

# Push to registry
docker push gcr.io/qvise-test-1/flashcard-ai-server

# Deploy
gcloud run deploy flashcard-ai-server \
  --image gcr.io/qvise-test-1/flashcard-ai-server \
  --platform managed \
  --region us-central1 \
  --allow-unauthenticated
```

---

## 📚 Documentation

- **API Docs**: http://localhost:8000/docs (Swagger UI)
- **ReDoc**: http://localhost:8000/redoc (Alternative docs)
- **OpenAI Docs**: https://platform.openai.com/docs
- **Firebase Docs**: https://firebase.google.com/docs

---

## ✅ Next Steps

1. **Test the API** with your Flutter app token
2. **Integrate** the API into your Qvise Flutter app
3. **Monitor costs** at https://platform.openai.com/usage
4. **Deploy to production** when ready

---

**Setup completed**: October 25, 2025
**Project**: Qvise AI Flashcard Generation Server
**Status**: ✅ Ready for testing
