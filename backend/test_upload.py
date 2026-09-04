"""
Test script - checks that the backend works correctly.

What this does:
1. Uploads a clean CSV -> backend should accept it
2. Uploads a CSV with a student name -> backend should reject it
3. Asks the backend for stored data -> checks it comes back correctly

Before running this:
- Make sure app.py is already running in another terminal (python app.py)

How to run:
    python test_upload.py
"""
import requests

# Address where our Flask backend is running
BASE_URL = "http://127.0.0.1:5000"


def test_upload(filepath):
    """
    Sends one CSV file to the /upload endpoint and prints what the backend says.
    Used for both the valid file and the bad (PII) file below.
    """
    print(f"\nUploading: {filepath}")

    # Open the file in binary mode and send it as a multipart form,
    # same way a browser would when someone picks a file to upload
    with open(filepath, "rb") as f:
        files = {"file": f}
        response = requests.post(f"{BASE_URL}/upload", files=files)

    # Print what we got back so we can check it by eye
    print("Status code:", response.status_code)
    print("Response:", response.json())


if __name__ == "__main__":
    # Test 1: this file has no personal info, so it should upload successfully
    # Expect: status 200, {"status": "success", "rows_uploaded": 3}
    test_upload("../smoke_test/smoke_test_valid.csv")

    # Test 2: this file has a "Student Name" column, so the backend should block it
    # Expect: status 400, {"status": "rejected", "reason": "..."}
    test_upload("../smoke_test/smoke_test_invalid_pii.csv")

    # Test 3: ask the backend for all stored data
    # This confirms the valid rows from Test 1 were actually saved
    print("\nChecking /data")
    r = requests.get(f"{BASE_URL}/data?department=all")
    print("Status code:", r.status_code)
    print("Response:", r.json())
