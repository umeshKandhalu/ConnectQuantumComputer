import requests
import time
import json

BASE_URL = "http://127.0.0.1:8000"
DEVICE_ID = "c3a39ce0-edc3-11ef-be0d-3325fdfc55bf"

def submit_job():
    print(f"Submitting job for {DEVICE_ID}...")
    try:
        resp = requests.post(f"{BASE_URL}/jobs/submit", json={"device_id": DEVICE_ID, "window_size": 10})
        resp.raise_for_status()
        return resp.json()["job_id"]
    except Exception as e:
        print(f"Submission failed: {e}")
        return None

def main():
    job_id = submit_job()
    if not job_id:
        return

    print(f"Job ID: {job_id}")
    
    while True:
        status_resp = requests.get(f"{BASE_URL}/jobs/status/{job_id}").json()
        status = status_resp["status"]
        print(f"Status: {status}")
        
        if status in ["COMPLETED", "FAILED"]:
            break
        
        time.sleep(2)

    if status == "COMPLETED":
        result = requests.get(f"{BASE_URL}/jobs/result/{job_id}").json()
        print("\n--- JOB RESULT ---")
        print(json.dumps(result, indent=2))
        
        # Verification
        if result.get("data_points") and result.get("features"):
            print("\n✅ SUCCESS: Data Points and Features are present.")
        else:
            print("\n❌ FAILURE: Missing Data Points or Features.")
    else:
        print("Job failed.")

if __name__ == "__main__":
    main()
