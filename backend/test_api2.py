import requests
import io

BASE_URL = "http://127.0.0.1:8000/api/v1"

print("Logging in...")
res = requests.post(f"{BASE_URL}/auth/login", json={
    "email": "test@example.com",
    "password": "password123"
})
token = res.json().get("access_token")
if not token:
    print("Login failed", res.text)
    exit(1)
headers = {"Authorization": f"Bearer {token}"}

print("Getting projects...")
res = requests.get(f"{BASE_URL}/projects/", headers=headers)
projects = res.json()
if not projects:
    print("No projects found")
    exit(1)
project_id = projects[0]["id"]

# Create a dummy docx
import docx
doc = docx.Document()
doc.add_heading('Hello World', 0)
doc.add_paragraph('This is a test document.')
doc.save('test.docx')

print("Uploading document...")
with open("test.docx", "rb") as f:
    files = {"file": ("test.docx", f, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")}
    res = requests.post(f"{BASE_URL}/documents/{project_id}/upload", files=files, headers=headers)
print(res.status_code, res.text)
if res.status_code not in (200, 201):
    exit(1)

print("Starting translation...")
res = requests.post(f"{BASE_URL}/translation/{project_id}/translate", headers=headers)
print(res.status_code, res.text)
