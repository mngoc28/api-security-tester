# 🔒 API Security Tester - Web Interface

## Tổng quan

Tool kiểm tra bảo mật API tự động với giao diện web thân thiện, hỗ trợ upload file OpenAPI spec (JSON/YAML) và nhập thông tin đăng nhập để chạy test.

## ✨ Tính năng chính

### 1. Upload OpenAPI Specification
- ✅ Hỗ trợ file JSON và YAML
- ✅ Drag & drop hoặc click để chọn file
- ✅ Tự động parse và validate spec
- ✅ Hiển thị số lượng endpoints

### 2. Cấu hình Test
- ✅ Nhập Base URL của API cần test
- ✅ Thêm nhiều tài khoản với role khác nhau (admin, user, hr, guest)
- ✅ Chọn loại test: Authentication, Authorization, IDOR, HR Tests

### 3. Chạy Test và Báo cáo
- ✅ Hiển thị tiến độ real-time
- ✅ Thống kê lỗ hổng theo mức độ nghiêm trọng (Critical, High, Medium, Low, Info)
- ✅ Tải báo cáo HTML và JSON

## 🚀 Cài đặt

### Bước 1: Cài đặt dependencies

```bash
pip install -r requirements.txt
```

### Bước 2: Chạy web server

```bash
python web_app.py
```

Server sẽ chạy tại: **http://127.0.0.1:5000**

## 📖 Hướng dẫn sử dụng

### 1. Truy cập giao diện web

Mở trình duyệt và truy cập: `http://127.0.0.1:5000`

### 2. Upload OpenAPI Spec

**Bước 1:** Chọn file OpenAPI specification (JSON hoặc YAML)
- Kéo thả file vào vùng upload HOẶC
- Click vào vùng upload để chọn file

**Bước 2:** Click "Tải lên Specification"

Hệ thống sẽ:
- Validate file spec
- Parse và trích xuất endpoints
- Tạo session để lưu trữ thông tin

### 3. Cấu hình Test

**Base URL:**
```
http://127.0.0.1:8080/api/v1
```

**Thêm Credentials:**

Ví dụ cấu hình mẫu:

| Username | Password | Role |
|----------|----------|------|
| admin@gmail.com | 123456 | admin |
| user1@gmail.com | 123456 | user |
| hr1@gmail.com | 123456 | hr |

Click "**+ Thêm tài khoản**" để thêm nhiều credentials

**Chọn loại test:**
- ☑️ **Authentication Tests**: Kiểm tra xác thực
- ☑️ **Authorization Tests**: Kiểm tra phân quyền
- ☑️ **IDOR Tests**: Kiểm tra lỗ hổng IDOR
- ☐ **HR Tests**: Test chuyên biệt cho HR module

### 4. Chạy Test

Click "**🚀 Chạy kiểm tra bảo mật**"

Hệ thống sẽ:
1. Đăng nhập với các tài khoản đã cung cấp
2. Chạy các test đã chọn
3. Thu thập và phân tích kết quả
4. Tạo báo cáo

### 5. Xem kết quả

Sau khi test hoàn tất, bạn sẽ thấy:

**Thống kê:**
- 🔴 Critical: Lỗ hổng nghiêm trọng
- 🟠 High: Lỗ hổng cao
- 🟡 Medium: Lỗ hổng trung bình
- 🔵 Low: Lỗ hổng thấp
- ⚪ Info: Thông tin

**Tải báo cáo:**
- 📄 **Overview Report (HTML)**: Tổng quan
- 📋 **Detail Report (HTML)**: Chi tiết từng finding
- 📊 **JSON Report**: Dữ liệu raw

## 🔧 API Endpoints

### POST /api/upload
Upload OpenAPI specification file

**Request:**
```
Content-Type: multipart/form-data
spec_file: <file>
```

**Response:**
```json
{
  "session_id": "uuid",
  "filename": "openapi.yaml",
  "endpoint_count": 25,
  "endpoints": [...]
}
```

### POST /api/test
Chạy security tests

**Request:**
```json
{
  "session_id": "uuid",
  "base_url": "http://127.0.0.1:8080/api/v1",
  "credentials": [
    {
      "username": "admin@gmail.com",
      "password": "123456",
      "role": "admin"
    }
  ],
  "test_types": ["auth", "authz", "idor"]
}
```

**Response:**
```json
{
  "session_id": "uuid",
  "base_url": "...",
  "start_time": "...",
  "end_time": "...",
  "total_findings": 15,
  "severity_counts": {
    "CRITICAL": 2,
    "HIGH": 5,
    "MEDIUM": 6,
    "LOW": 2,
    "INFO": 0
  },
  "report_files": {
    "overview": "reports/html/report_overview_20251215.html",
    "detail": "reports/html/report_detail_20251215.html",
    "json": "reports/json/report_20251215.json"
  }
}
```

### GET /api/results/{session_id}
Lấy kết quả test

### GET /api/download/{session_id}/{report_type}
Tải báo cáo (report_type: overview, detail, json)

### GET /health
Health check

## 📁 Cấu trúc thư mục

```
api-security-tester/
├── web_app.py                 # Flask web application
├── main.py                    # CLI version (legacy)
├── requirements.txt           # Python dependencies
├── templates/
│   ├── web_index.html        # Giao diện web chính
│   ├── report_overview.html  # Template báo cáo tổng quan
│   └── report_detail.html    # Template báo cáo chi tiết
├── core/                      # Core modules
│   ├── openapi_parser.py     # Parse OpenAPI spec
│   ├── http_client.py        # HTTP client
│   ├── auth_tests.py         # Authentication tests
│   ├── advanced_authz.py     # Authorization tests
│   ├── idor.py               # IDOR tests
│   ├── hr_tests.py           # HR tests
│   └── report_generator.py   # Generate reports
├── config/                    # Configuration
├── uploads/                   # Uploaded files (tạo tự động)
└── reports/                   # Generated reports
    ├── html/
    └── json/
```

## 🎯 Các loại test

### 1. Authentication Tests
- Missing authentication
- Weak authentication
- Token expiration
- Invalid tokens

### 2. Authorization Tests
- Vertical privilege escalation
- Horizontal privilege escalation
- Role-based access control bypass

### 3. IDOR Tests
- Object reference manipulation
- Resource access control
- Cross-user data access

### 4. HR Tests
- Cross-company data access
- HR-specific authorization
- Employee data leakage

## ⚙️ Configuration

Chỉnh sửa [config/settings.py](config/settings.py) để thay đổi:

```python
BASE_URL = "http://127.0.0.1:8080/api/v1"
TEST_USERS = [...]
LOGIN_FLOW = {...}
```

## 🔍 Ví dụ sử dụng

### Ví dụ 1: Test API với spec file

1. Chuẩn bị file `openapi.yaml` hoặc `openapi.json`
2. Truy cập http://127.0.0.1:5000
3. Upload file spec
4. Nhập credentials:
   - admin@gmail.com / 123456 / admin
   - user1@gmail.com / 123456 / user
5. Chọn tất cả test types
6. Click "Chạy kiểm tra"
7. Xem kết quả và tải báo cáo

### Ví dụ 2: Sử dụng API trực tiếp

```bash
# Upload spec
curl -X POST http://127.0.0.1:5000/api/upload \
  -F "spec_file=@openapi.yaml"

# Response: {"session_id": "abc-123", ...}

# Run test
curl -X POST http://127.0.0.1:5000/api/test \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "abc-123",
    "base_url": "http://127.0.0.1:8080/api/v1",
    "credentials": [
      {"username": "admin@gmail.com", "password": "123456", "role": "admin"}
    ],
    "test_types": ["auth", "authz"]
  }'

# Download report
curl -O http://127.0.0.1:5000/api/download/abc-123/overview
```

## 🛡️ Bảo mật

⚠️ **Lưu ý quan trọng:**

- Tool này chỉ dùng cho mục đích testing và educational
- Chỉ test trên môi trường development/staging
- KHÔNG test trên production mà không có phép
- Credentials được lưu tạm trong memory (không persist)
- Xóa uploaded files định kỳ

## 🐛 Troubleshooting

### Lỗi: "Failed to authenticate"
- Kiểm tra Base URL đúng chưa
- Kiểm tra credentials có hợp lệ không
- Xem logs trong terminal

### Lỗi: "Invalid OpenAPI specification"
- Kiểm tra file spec có đúng format không
- Validate spec tại: https://editor.swagger.io/

### Lỗi: "Connection refused"
- Kiểm tra API server có đang chạy không
- Kiểm tra firewall/network

## 📝 TODO

- [ ] Hỗ trợ Authentication schemes khác (OAuth, API Key, Bearer)
- [ ] Thêm GraphQL support
- [ ] Export PDF reports
- [ ] Real-time test progress với WebSocket
- [ ] Scheduled/automated testing
- [ ] Multi-threaded testing
- [ ] Test history và comparison

## 📄 License

MIT License

## 👥 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## 📞 Support

Nếu gặp vấn đề, vui lòng tạo issue trên GitHub hoặc liên hệ qua email.

---

**Happy Testing! 🔒🚀**
