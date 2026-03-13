import requests

BASE_URL = "http://127.0.0.1:8000/api/v1"

# 1. Register User
print("Registering user...")
res = requests.post(f"{BASE_URL}/auth/register", json={
    "email": "test@example.com",
    "password": "password123",
    "full_name": "Test User"
})
print(res.status_code, res.text)
if res.status_code not in (200, 201, 400):
    exit(1)

# 2. Login
print("Logging in...")
res = requests.post(f"{BASE_URL}/auth/login", json={
    "email": "test@example.com",
    "password": "password123"
})
print(res.status_code, res.text)
if res.status_code != 200:
    exit(1)
token = res.json()["access_token"]
headers = {"Authorization": f"Bearer {token}"}

# 3. Create Project
print("Creating project...")
res = requests.post(f"{BASE_URL}/projects/", json={
    "name": "Test Project",
    "source_lang": "en",
    "target_lang": "fr",
    "tone_profile": "formal"
}, headers=headers)
print(res.status_code, res.text)
