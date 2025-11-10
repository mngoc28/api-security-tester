REPORTS_DIR = "reports"
LOG_LEVEL = "INFO"
ALLOW_WRITE_TESTS = False  # Disabled to prevent data deletion
TEST_EMAIL = "admin@gmail.com"
TEST_PASSWORD = "123456"
AUTH_TOKEN = ""
SAMPLE_IDS = ["1", "2", "3"]
ALLOW_TOKEN_TAMPER = True  # Enable token manipulation tests
BASE_URL = "http://127.0.0.1:8080/api/v1"

# OpenAPI Specification
OPENAPI_SPEC_PATH = "specs/openapi.yaml"

# Test users with different roles
TEST_USERS = [
    {"email": "admin@gmail.com", "password": "123456", "role": "admin"},
    {"email": "user1@gmail.com", "password": "123456", "role": "user"},
    {"email": "hr1@gmail.com", "password": "123456", "role": "hr"},
    {"email": "hr2@gmail.com", "password": "123456", "role": "hr"},  # HR của công ty khác để test cross-company
]

# Login flow configuration
LOGIN_FLOW = {
    # use relative auth path; build_url will prepend BASE_URL
    "endpoint": "/auth/login",
    "method": "POST",
    "content_type": "json",
    "body_template": {"username": "", "password": ""},
    "token_path": ["data.token", "accessToken", "access_token", "token"],
    "headers": {"Content-Type": "application/json"}
}
