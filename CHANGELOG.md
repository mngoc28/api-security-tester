# Changelog - API Security Tester

## Version 2.0.0 - Web Interface (2025-12-15)

### 🎉 Major Changes

#### New Features
- **Web Interface**: Giao diện web hoàn chỉnh để sử dụng tool
  - Upload OpenAPI spec (JSON/YAML) qua drag & drop
  - Form nhập credentials với nhiều tài khoản
  - Chọn loại test muốn chạy
  - Real-time progress indicator
  - Hiển thị kết quả với charts và statistics
  - Download reports (HTML và JSON)

- **RESTful API**: Web API endpoints
  - `POST /api/upload` - Upload specification
  - `POST /api/test` - Run security tests
  - `GET /api/results/{session_id}` - Get test results
  - `GET /api/download/{session_id}/{type}` - Download reports
  - `GET /health` - Health check

#### Technical Improvements
- Flask framework cho web server
- Session management cho multiple concurrent tests
- File upload validation và security
- CORS support
- Better error handling

#### Files Added
- `web_app.py` - Flask application
- `templates/web_index.html` - Main web interface
- `WEB_INTERFACE_README.md` - Documentation
- `start_web.bat` - Windows startup script
- `test_web_api.py` - API testing script

#### Dependencies Added
- `flask>=2.3.0`
- `flask-cors>=4.0.0`
- `requests>=2.31.0`

### 📝 Migration Notes

**From CLI to Web Interface:**

Old way (CLI):
```bash
python main.py
```

New way (Web):
```bash
python web_app.py
# Then open http://127.0.0.1:5000
```

**API Usage:**

```python
# Upload spec
files = {'spec_file': open('spec.yaml', 'rb')}
response = requests.post('http://127.0.0.1:5000/api/upload', files=files)
session_id = response.json()['session_id']

# Run tests
payload = {
    'session_id': session_id,
    'base_url': 'http://api.example.com',
    'credentials': [{'username': 'admin', 'password': 'pass', 'role': 'admin'}],
    'test_types': ['auth', 'authz']
}
response = requests.post('http://127.0.0.1:5000/api/test', json=payload)
```

### 🔄 Backwards Compatibility

- CLI version (`main.py`) vẫn hoạt động bình thường
- Tất cả core modules không thay đổi
- Config files vẫn tương thích

---

## Version 1.x - CLI Version

### Features
- Command-line interface
- OpenAPI spec parsing
- Authentication tests
- Authorization tests
- IDOR detection
- HR-specific tests
- HTML and JSON reports

---

## Roadmap

### Version 2.1.0 (Planned)
- [ ] WebSocket support for real-time progress
- [ ] Multi-threaded testing
- [ ] Test history and comparison
- [ ] User authentication for web interface
- [ ] Rate limiting

### Version 2.2.0 (Planned)
- [ ] GraphQL support
- [ ] OAuth 2.0 testing
- [ ] API key authentication
- [ ] PDF report export
- [ ] Scheduled testing

### Version 3.0.0 (Future)
- [ ] Distributed testing
- [ ] AI-powered vulnerability detection
- [ ] Integration with CI/CD
- [ ] Cloud deployment support
