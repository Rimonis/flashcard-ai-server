# Test script for Flashcard AI Server API
# Replace YOUR_FIREBASE_TOKEN_HERE with actual token from Flutter app

$token = "YOUR_FIREBASE_TOKEN_HERE"
$url = "http://localhost:8000/api/generate"
$settingsJson = '{"max_cards":5,"difficulty":"medium","tags":["definition","concept"]}'

Write-Host "Testing Flashcard Generation API..." -ForegroundColor Cyan
Write-Host "URL: $url" -ForegroundColor Gray
Write-Host ""

# Test with text file
$response = curl.exe -X POST $url `
  -H "Authorization: Bearer $token" `
  -F "settings_json=$settingsJson" `
  -F "files=@test_note.txt"

Write-Host "Response:" -ForegroundColor Green
$response | ConvertFrom-Json | ConvertTo-Json -Depth 10

Write-Host ""
Write-Host "Test completed!" -ForegroundColor Cyan
