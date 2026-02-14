#!/bin/bash
# verify_api.sh

echo "Submitting Job..."
JOB_RES=$(curl -s -X POST http://localhost:8000/jobs/submit \
  -H "Content-Type: application/json" \
  -d '{"device_id": "c3a39ce0-edc3-11ef-be0d-3325fdfc55bf", "window_size": 5}')

echo "Response: $JOB_RES"
JOB_ID=$(echo $JOB_RES | grep -o '"job_id":"[^"]*' | cut -d'"' -f4)

if [ -z "$JOB_ID" ]; then
    echo "Failed to get Job ID"
    exit 1
fi

echo "Job ID: $JOB_ID"
echo "Checking Status (looping)..."

for i in {1..5}; do
    curl -s http://localhost:8000/jobs/status/$JOB_ID
    echo ""
    sleep 2
done

echo "Attempting to get result..."
curl -s http://localhost:8000/jobs/result/$JOB_ID
echo ""
