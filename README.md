# 🔒 API Security Tester

Công cụ kiểm tra bảo mật API tự động với giao diện web và CLI.

## 🚀 Quick Start

### Phiên bản 2.0 - Web Interface (Khuyên dùng)

```bash
# 1. Cài đặt dependencies
pip install -r requirements.txt

# 2. Khởi động web server
python web_app.py

# 3. Mở trình duyệt
http://127.0.0.1:5000
```

**Windows**: Double-click `start_web.bat`

👉 Xem hướng dẫn chi tiết: [QUICK_START_WEB.md](QUICK_START_WEB.md)

### Phiên bản CLI (Legacy)

```bash
# Cấu hình trong config/settings.py
python main.py
```

## ✨ Tính năng

### 🌐 Web Interface
- ✅ Upload OpenAPI spec (JSON/YAML) qua drag & drop
- ✅ Nhập credentials với nhiều tài khoản
- ✅ Chọn loại test: Auth, AuthZ, IDOR, HR
- ✅ Real-time progress tracking
- ✅ Interactive results dashboard
- ✅ Download reports (HTML & JSON)

### 🔍 Security Tests
- **Authentication Tests**: Missing auth, weak auth, token issues
- **Authorization Tests**: Vertical/horizontal privilege escalation
- **IDOR Tests**: Object reference manipulation
- **HR Tests**: Cross-company data access

### 📊 Reports
- Overview report với statistics
- Detail report với từng vulnerability
- JSON export cho automation

## 📖 Documentation

- [QUICK_START_WEB.md](QUICK_START_WEB.md) - Hướng dẫn nhanh giao diện web
- [WEB_INTERFACE_README.md](WEB_INTERFACE_README.md) - Documentation đầy đủ
- [CHANGELOG.md](CHANGELOG.md) - Version history
- [ARCHITECTURE.md](ARCHITECTURE.md) - Technical details

## 🎯 Use Cases

### 1. Upload và Test qua Web UI

```
1. Truy cập http://127.0.0.1:5000
2. Upload file specs/openapi.yaml
3. Nhập Base URL: http://127.0.0.1:8080/api/v1
4. Thêm credentials:
   - admin@gmail.com / 123456 / admin
   - user1@gmail.com / 123456 / user
5. Click "Chạy kiểm tra bảo mật"
6. Xem kết quả và tải báo cáo
```

### 2. Sử dụng API programmatically

```python
import requests

# Upload spec
files = {'spec_file': open('openapi.yaml', 'rb')}
r = requests.post('http://127.0.0.1:5000/api/upload', files=files)
session_id = r.json()['session_id']

# Run tests
payload = {
    'session_id': session_id,
    'base_url': 'http://127.0.0.1:8080/api/v1',
    'credentials': [
        {'username': 'admin@gmail.com', 'password': '123456', 'role': 'admin'}
    ],
    'test_types': ['auth', 'authz', 'idor']
}
r = requests.post('http://127.0.0.1:5000/api/test', json=payload)

# Download report
report_url = f"http://127.0.0.1:5000/api/download/{session_id}/overview"
```

### 3. Quick Demo

```bash
python demo.py
```

## ⚙️ Configuration

Edit [config/settings.py](config/settings.py):

```python
BASE_URL = "http://127.0.0.1:8080/api/v1"

TEST_USERS = [
    {"email": "admin@gmail.com", "password": "123456", "role": "admin"},
    {"email": "user1@gmail.com", "password": "123456", "role": "user"},
    {"email": "hr1@gmail.com", "password": "123456", "role": "hr"},
]

LOGIN_FLOW = {
    "endpoint": "/auth/login",
    "method": "POST",
    "body_template": {"username": "", "password": ""},
    "token_path": ["data.token", "accessToken", "token"],
}
```

## 🔧 Setup Target API (Laravel Example)

### 1. Create test users

```bash
php artisan tinker
>>> \App\Models\User::create(['name'=>'Admin','email'=>'admin@gmail.com','password'=>bcrypt('123456')]);
>>> \App\Models\User::create(['name'=>'User1','email'=>'user1@gmail.com','password'=>bcrypt('123456')]);
```

### 2. Test login endpoint

```bash
curl -X POST http://127.0.0.1:8080/api/v1/auth/login \
   -H "Content-Type: application/json" \
   -d '{"username":"admin@gmail.com","password":"123456"}'
```

### 3. Export OpenAPI spec

```bash
# If using Laravel
php artisan l5-swagger:generate
cp storage/api-docs/api-docs.json specs/openapi.json
```

## 📁 Project Structure

```
api-security-tester/
├── web_app.py              # Flask web application (NEW)
├── main.py                 # CLI version
├── demo.py                 # Quick demo script
├── test_web_api.py         # API testing script
├── start_web.bat           # Windows launcher
├── requirements.txt        # Dependencies
├── templates/              # HTML templates
│   ├── web_index.html     # Main web UI
│   ├── report_overview.html
│   └── report_detail.html
├── core/                   # Core testing modules
│   ├── openapi_parser.py
│   ├── auth_tests.py
│   ├── advanced_authz.py
│   ├── idor.py
│   └── ...
├── config/                 # Configuration
│   └── settings.py
├── specs/                  # OpenAPI specs
├── uploads/                # Uploaded files
└── reports/                # Generated reports
    ├── html/
    └── json/
```

## 🛡️ Security Notes

⚠️ **Important:**
- Chỉ dùng trên môi trường test/staging
- KHÔNG test production mà không có phép
- Tool có thể gây impact đến hệ thống
- Credentials lưu tạm trong memory
- Review code trước khi dùng

## 🐛 Troubleshooting

**Q: Không kết nối được web server?**
```bash
# Kiểm tra port 5000 có đang dùng không
netstat -ano | findstr :5000
# Hoặc thay đổi port trong web_app.py
```

**Q: Lỗi "Failed to authenticate"?**
- Kiểm tra Base URL
- Kiểm tra credentials
- Xem logs trong terminal

**Q: Upload file bị lỗi?**
- Chỉ hỗ trợ .json, .yaml, .yml
- File phải < 10MB
- Validate spec tại https://editor.swagger.io/

## 📦 Requirements

- Python 3.8+
- Flask 2.3+
- httpx 0.24+
- pyyaml 6.0+
- See [requirements.txt](requirements.txt) for full list

## 🤝 Contributing

Contributions welcome! Please:
1. Fork the repo
2. Create feature branch
3. Commit changes
4. Push to branch
5. Create Pull Request

## 📄 License

MIT License - see LICENSE file

## 📞 Support

- 📧 Email: [your-email]
- 🐛 Issues: GitHub Issues
- 📖 Docs: Check `/docs` folder

---

**Made with ❤️ for API Security**

### 6. Fix các vấn đề AuthN/AuthZ phổ biến trong Laravel
- Sử dụng middleware `auth:api` hoặc `jwt.auth` cho route API.
- Áp dụng Policy/Gate cho object-level authorization.
- Sử dụng `$fillable` hoặc `$guarded` trong model để kiểm soát mass assignment.
- Xử lý exception để trả về mã lỗi và payload JSON chuẩn.

### 8. Cách Tool Detect Vertical Privilege Escalation

**Vertical Privilege Escalation** xảy ra khi người dùng cấp thấp (ví dụ: user thường) có thể truy cập các chức năng hoặc dữ liệu chỉ dành cho vai trò cao hơn (ví dụ: admin).

#### Cách Tool Detect:

1. **Xác định Endpoints Admin**:
   - Tool tự động scan tất cả endpoints từ OpenAPI spec hoặc config
   - Phát hiện endpoints có chứa từ khóa admin: `admin`, `management`, `system`, `users`, `roles`, `permissions`
   - Ví dụ: `/api/v1/users`, `/api/v1/roles`, `/api/v1/admin`

2. **Test với Token User Thường**:
   - Tool lấy token của user có role thấp nhất (thường là "user")
   - Gửi request GET đến các endpoints admin với token này
   - Kiểm tra response status code

3. **Logic Phát Hiện**:
   ```python
   # Nếu user thường có thể truy cập endpoint admin -> VULNERABLE
   if response.status_code == 200:
       # Phát hiện Vertical Privilege Escalation
       finding = {
           "type": "PRIVILEGE_ESCALATION",
           "severity": "CRITICAL",
           "description": "Regular user can access admin-only endpoint"
       }
   ```

4. **Ví dụ thực tế**:
   - User thường (role: "user") gọi `GET /api/v1/users` 
   - Nếu trả về danh sách tất cả users (status 200) -> **VULNERABLE**
   - User thường không nên xem được danh sách users khác

#### Remediation:
- Sử dụng RBAC (Role-Based Access Control)
- Thêm middleware kiểm tra quyền cho admin endpoints
- Sử dụng decorators như `@require_role("admin")`

---

## Liên hệ & đóng góp
- Nếu cần hỗ trợ hoặc muốn đóng góp, hãy liên hệ qua Github hoặc email.
