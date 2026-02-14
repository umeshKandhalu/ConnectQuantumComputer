import os
import sys
from app.services.thingsboard import ThingsBoardClient

# Manually set env vars for this test script if not loaded, 
# but we will rely on sourcing setup_env.sh or just paste them here for the test run context.
# Actually, better to load from the file or assume they are set in the shell.
# For this execution, I'll read them from the file or just use the values known.

# Let's read setup_env.sh to parse values (simple grep/split) 
# or just hardcode the ones we just wrote for this test.
# Since I just wrote them, I know them.

TB_URL = "https://tb.piltismart.com"
TB_TOKEN = "eyJhbGciOiJIUzUxMiJ9.eyJzdWIiOiJ1bWVzaEBwaWx0aXNtYXJ0LmNvbSIsInVzZXJJZCI6IjE4NGFlOGEwLWVkZTktMTFlZi04Njc0LTUxOTI3MjU1MGVhZiIsInNjb3BlcyI6WyJDVVNUT01FUl9VU0VSIl0sInNlc3Npb25JZCI6IjIyZjRiYmMxLTAzY2MtNDVmNS1iZjE5LWIxOTM2ZGNhYmM5MiIsImV4cCI6MTc3MDc3NzY5OSwiaXNzIjoidGhpbmdzYm9hcmQuaW8iLCJpYXQiOjE3NzA3Njg2OTksImZpcnN0TmFtZSI6IkthbmRoYWx1IEtyaXNobmFzYWtpIiwibGFzdE5hbWUiOiJVbWVzaCIsImVuYWJsZWQiOnRydWUsImlzUHVibGljIjpmYWxzZSwidGVuYW50SWQiOiI4OGU3ODI0MC1jZmY3LTExZWYtYjk5My0yNWU2ZjJmNjRkMmIiLCJjdXN0b21lcklkIjoiNjNkOTBkNzAtZWI2OC0xMWVmLTk3NWYtNDdjNmIyOWM3ZTUwIn0.2_6nld_5dCH9oyQPwvpjS3Ryab7w0_6RXCpXtQlHu6KGgfEDvIJShNESnfc2-rASRbVQgy6GS3QagB3UsXp-cg"
DEVICE_ID = "c3a39ce0-edc3-11ef-be0d-3325fdfc55bf"

print(f"Testing connection to {TB_URL} for device {DEVICE_ID}...")

client = ThingsBoardClient(base_url=TB_URL, token=TB_TOKEN)

try:
    # Try to fetch last 5 points
    data = client.fetch_telemetry(DEVICE_ID, window_size=5)
    
    if data:
        print("SUCCESS! Data received:")
        print(f"Count: {len(data)}")
        print(f"Values: {data}")
        
        features = client.extract_features(data)
        print(f"Extracted Features (Mean, Var, Slope): {features}")
        
        normalized = client.normalize_features(features)
        print(f"Normalized for Quantum: {normalized}")
    else:
        print("FAILURE: Connection successful but no 'temperature' data found or empty list.")

except Exception as e:
    print(f"FAILURE: Exception occurred: {e}")
