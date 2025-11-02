REPORTS_DIR = "reports"
LOG_LEVEL = "INFO"
ALLOW_WRITE_TESTS = True
TEST_EMAIL = "admin@gmail.com"
TEST_PASSWORD = "11111111"
AUTH_TOKEN = "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9.eyJpc3MiOiJodHRwOi8vbG9jYWxob3N0OjgwMDAvYXBpL3YxL2xvZ2luIiwiaWF0IjoxNzYyMDY3Mjk0LCJleHAiOjE3NjIwNzA4OTQsIm5iZiI6MTc2MjA2NzI5NCwianRpIjoid3JTR2NMZzhETFJXbmZOcyIsInN1YiI6IjEzMiIsInBydiI6IjIzYmQ1Yzg5NDlmNjAwYWRiMzllNzAxYzQwMDg3MmRiN2E1OTc2ZjcifQ.TvV1Wx-cTnuLJpo9ATCF4tYvGTeQPihDMVfsEdOJDd8"
SAMPLE_IDS = ["1", "2", "3"]
ALLOW_TOKEN_TAMPER = False
BASE_URL = "http://127.0.0.1:8000/api/v1"
TEST_USERS = [
	{"email": "admin@example.com", "password": "secret", "role": "admin"}
]
LOGIN_FLOW = {
	"endpoint": "/login",
	"body_template": {"email": "", "password": ""},
	"token_path": ["access_token", "token", "jwt"]
}
