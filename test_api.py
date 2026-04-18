"""
Test script for Flashcard AI Server API
Replace the token variable with actual Firebase ID token from Flutter app
"""

import requests
import json

# ⚠️ REPLACE THIS with your actual Firebase ID token
FIREBASE_TOKEN = "eyJhbGciOiJSUzI1NiIsImtpZCI6IjlkMjEzMGZlZjAyNTg3ZmQ4ODYxODg2OTgyMjczNGVmNzZhMTExNjUiLCJ0eXAiOiJKV1QifQ.eyJpc3MiOiJodHRwczovL3NlY3VyZXRva2VuLmdvb2dsZS5jb20vcXZpc2UtdGVzdC0xIiwiYXVkIjoicXZpc2UtdGVzdC0xIiwiYXV0aF90aW1lIjoxNzYwOTk1Nzk3LCJ1c2VyX2lkIjoicXdwTW5uZmE4VmUzZVBBRFhkRGtWaWZkaWkxMiIsInN1YiI6InF3cE1ubmZhOFZlM2VQQURYZERrVmlmZGlpMTIiLCJpYXQiOjE3NjE0MDY1ODUsImV4cCI6MTc2MTQxMDE4NSwiZW1haWwiOiJzaGFocml5YXIwNDhAZ21haWwuY29tIiwiZW1haWxfdmVyaWZpZWQiOnRydWUsImZpcmViYXNlIjp7ImlkZW50aXRpZXMiOnsiZW1haWwiOlsic2hhaHJpeWFyMDQ4QGdtYWlsLmNvbSJdfSwic2lnbl9pbl9wcm92aWRlciI6InBhc3N3b3JkIn19.VqxtO-Mm3B2iHJeSk2I43r1_2GZvrtA8IyuA2OXxXVXmU4gmdXx85ZHudLZzW0kul0Vfy8QPDQFg9Ph4p-jpSEk9EBWwUe0DyrpmFhbFy0J20AmeAC18BkKBlp9Atxs-QEfyHYaobGtdeqZ5H5tQCWMcu7i-nKq_xjO6YHJPwC09Ou7iKaxTb9B4lzgwqrGe0E3TDkD0I4yOaVAGHNZUC3Z4RaIsRif5TNzik8dW9UiEb1vkLr2O-KZ1ZmHkYGdlfsbtYSXABqqReEyLloMquEFklknebASLktPlVh6SlOhZXPVer5mtgqaxzyZF6OD7FPk8Qaf75b5q5GUsvJKb0g"

API_URL = "http://localhost:8000/api/generate"

def test_generation():
    """Test flashcard generation with a text file"""

    print("🧪 Testing Flashcard Generation API...")
    print(f"📍 URL: {API_URL}\n")

    # Prepare the request
    headers = {
        "Authorization": f"Bearer {FIREBASE_TOKEN}"
    }

    settings = {
        "max_cards": 5,
        "difficulty": "medium",
        "tags": ["definition", "concept"]
    }

    files = {
        "files": ("test_note.txt", open("test_note.txt", "rb"), "text/plain")
    }

    data = {
        "settings_json": json.dumps(settings)
    }

    # Make the request
    try:
        print("⏳ Sending request...")
        response = requests.post(API_URL, headers=headers, files=files, data=data)

        print(f"✅ Status Code: {response.status_code}\n")

        if response.status_code == 200:
            result = response.json()
            print("📊 Response:")
            print(json.dumps(result, indent=2))

            print(f"\n🎴 Generated {result['count']} flashcards:")
            for i, card in enumerate(result['flashcards'], 1):
                print(f"\n  Card {i}:")
                print(f"    Front: {card['front_content'][:60]}...")
                print(f"    Back: {card['back_content'][:60]}...")
                print(f"    Tag: {card['tag_id']}")
                print(f"    Difficulty: {card['difficulty']}")

            print(f"\n📈 Rate Limit Info:")
            rl = result['rate_limit_info']
            print(f"    Daily: {rl['daily_used']}/{rl['daily_limit']} (remaining: {rl['daily_remaining']})")
            print(f"    Monthly: {rl['monthly_used']}/{rl['monthly_limit']} (remaining: {rl['monthly_remaining']})")

        else:
            print("❌ Error Response:")
            print(response.text)

    except Exception as e:
        print(f"❌ Error: {e}")

    finally:
        files['files'][1].close()

def test_health():
    """Test health endpoint"""
    print("\n🏥 Testing Health Endpoint...")
    try:
        response = requests.get("http://localhost:8000/health")
        print(f"✅ Status: {response.status_code}")
        print(json.dumps(response.json(), indent=2))
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    # First test health endpoint (no auth required)
    test_health()

    print("\n" + "="*60 + "\n")

    # Check if token is set
    if FIREBASE_TOKEN == "YOUR_FIREBASE_TOKEN_HERE":
        print("⚠️  Please set FIREBASE_TOKEN in the script first!")
        print("   Get token from your Flutter app using:")
        print("   final token = await FirebaseAuth.instance.currentUser?.getIdToken();")
    else:
        # Test generation endpoint (requires auth)
        test_generation()
