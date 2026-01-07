#!/usr/bin/env bash
set -euo pipefail

echo "1) Containers:"
docker compose ps
echo

echo "2) Health:"
curl -s -i http://localhost:8000/health | head -20
echo

echo "3) Routes:"
curl -s http://localhost:8000/openapi.json | grep -E '"/(health|upload|photo-advice)"' | head -20
echo

echo "4) Upload + persistence:"
echo "persistent test $(date)" > test.txt
curl -s -F "file=@test.txt" http://localhost:8000/upload
echo
echo "Uploads dir:"
ls -l uploads | head
echo "Uploaded file contents:"
cat uploads/test.txt
echo

echo "5) Photo advice:"
curl -s -X POST http://localhost:8000/photo-advice \
  -H "Content-Type: application/json" \
  -d '{"lat":37.2707,"lon":-79.9414,"date":"2026-01-06","radius_m":8000,"max_spots":5}' | head -120
echo
