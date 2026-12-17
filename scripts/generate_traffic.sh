#!/usr/bin/env bash
# Sends normal requests and some errors for ~60 seconds.
# Usage: ./scripts/generate_traffic.sh [base_url]
BASE="${1:-http://localhost:5001}"
echo "Sending traffic to $BASE for 60 seconds..."
for i in $(seq 1 60); do
  curl -s -o /dev/null -X POST "$BASE/notes" -H "Content-Type: application/json" -d "{\"text\":\"note $i\"}"
  curl -s -o /dev/null "$BASE/notes"
  curl -s -o /dev/null "$BASE/notes/1"
  curl -s -o /dev/null "$BASE/health"
  if [ $((i % 5)) -eq 0 ]; then
    curl -s -o /dev/null "$BASE/notes/99999"            # 404 -> warning log
    curl -s -o /dev/null -X POST "$BASE/notes" -H "Content-Type: application/json" -d '{}'  # 400 -> warning log
  fi
  if [ $((i % 3)) -eq 0 ]; then
    curl -s -o /dev/null "$BASE/error-demo"             # 500 -> error log
  fi
  sleep 1
done
echo "Done."
