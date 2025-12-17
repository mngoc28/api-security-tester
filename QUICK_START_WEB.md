# 🚀 Quick Start - Web Interface

## Chạy trong 3 bước

### 1️⃣ Cài đặt

```bash
pip install -r requirements.txt
```

### 2️⃣ Khởi động server

```bash
python web_app.py
```

Hoặc trên Windows:
```bash
start_web.bat
```

### 3️⃣ Sử dụng

Mở trình duyệt: **http://127.0.0.1:5000**

## 📋 Workflow cơ bản

```
1. Upload OpenAPI Spec (JSON/YAML)
   ↓
2. Nhập Base URL: http://127.0.0.1:8080/api/v1
   ↓
3. Thêm Credentials:
   - admin@gmail.com / 123456 / admin
   - user1@gmail.com / 123456 / user
   ↓
4. Chọn test types: Auth, Authz, IDOR
   ↓
5. Click "Chạy kiểm tra"
   ↓
6. Xem kết quả và tải báo cáo
```

## 🎯 Ví dụ nhanh

### Sử dụng giao diện web

1. Truy cập http://127.0.0.1:5000
2. Upload file `specs/openapi.yaml`
3. Nhập thông tin:
   - Base URL: `http://127.0.0.1:8080/api/v1`
   - Username: `admin@gmail.com`
   - Password: `123456`
   - Role: `admin`
4. Click "Chạy kiểm tra bảo mật"

### Sử dụng API

```python
import requests

# 1. Upload spec
files = {'spec_file': open('specs/openapi.yaml', 'rb')}
r = requests.post('http://127.0.0.1:5000/api/upload', files=files)
session_id = r.json()['session_id']

# 2. Run test
payload = {
    'session_id': session_id,
    'base_url': 'http://127.0.0.1:8080/api/v1',
    'credentials': [
        {'username': 'admin@gmail.com', 'password': '123456', 'role': 'admin'}
    ],
    'test_types': ['auth', 'authz', 'idor']
}
r = requests.post('http://127.0.0.1:5000/api/test', json=payload)

# 3. Download report
report_url = f"http://127.0.0.1:5000/api/download/{session_id}/overview"
```

### Test API với script có sẵn

```bash
python test_web_api.py
```

## 🔧 Cấu hình

Edit [config/settings.py](config/settings.py):

```python
BASE_URL = "http://your-api-server:8080/api/v1"

TEST_USERS = [
    {"email": "admin@example.com", "password": "secret", "role": "admin"},
    {"email": "user@example.com", "password": "secret", "role": "user"},
]
```

## 📊 Các loại báo cáo

- **Overview Report**: Tổng quan, statistics
- **Detail Report**: Chi tiết từng vulnerability
- **JSON Report**: Raw data để xử lý tự động

## ❓ Troubleshooting

**Q: Lỗi "Connection refused"?**
- A: Đảm bảo API server đang chạy

**Q: Lỗi "Failed to authenticate"?**
- A: Kiểm tra lại credentials và Base URL

**Q: Không upload được file?**
- A: Chỉ chấp nhận .json, .yaml, .yml (< 10MB)

**Q: Test chậm?**
- A: Giảm số lượng test types hoặc endpoints

## 📚 Docs

- [WEB_INTERFACE_README.md](WEB_INTERFACE_README.md) - Full documentation
- [CHANGELOG.md](CHANGELOG.md) - Version history
- [ARCHITECTURE.md](ARCHITECTURE.md) - Technical details

## 🆘 Support

Gặp vấn đề? Tạo issue hoặc xem logs trong terminal.

---

**Happy Testing! 🔒**
