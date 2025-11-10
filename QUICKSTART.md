# 🚀 HƯỚNG DẪN NHANH - API Security Tester

## Đã cập nhật gì?

✅ **Không còn báo lỗi sai với API public** (companies, jobs, skills, email)  
✅ **Tập trung detect lỗi cho HR role**  
✅ **Xóa các file test/debug không cần thiết**

---

## Chạy ngay

```cmd
cd d:\ASUS\pentest\api-security-tester
python main.py
```

---

## Config quan trọng

### `config/settings.py`
```python
BASE_URL = "http://127.0.0.1:8080/api/v1"  # ← Sửa URL nếu cần

TEST_USERS = [
    {"email": "admin@gmail.com", "password": "123456", "role": "admin"},
    {"email": "user1@gmail.com", "password": "123456", "role": "user"},
    {"email": "hr1@gmail.com", "password": "123456", "role": "hr"},      # ← Cần có HR user
    {"email": "hr2@gmail.com", "password": "123456", "role": "hr"},      # ← HR công ty khác
]
```

---

## API Public (không test auth)

- `GET /api/v1/companies`
- `GET /api/v1/companies/{id}`
- `GET /api/v1/jobs`
- `GET /api/v1/jobs/{id}`
- `GET /api/v1/skills`
- `GET /api/v1/skills/{id}`
- `GET /api/v1/email`
- `POST /api/v1/auth/login`
- `POST /api/v1/auth/register`

---

## Quyền của HR

### ✅ Được phép:
- Xem (GET) tất cả resumes
- Xem (GET) companies (public)
- Xem (GET) jobs (public)
- Tạo/sửa resumes của công ty mình
- Tạo/sửa jobs của công ty mình

### ❌ KHÔNG được phép:
- Xóa (DELETE) resumes
- Tạo/sửa/xóa (POST/PUT/DELETE) companies
- Cập nhật resumes của công ty khác
- Truy cập users/roles/permissions

---

## Lỗi sẽ detect

### 🔴 CRITICAL: RBAC_BYPASS
- HR xóa được resume
- HR tạo/sửa được company
- User truy cập được admin endpoint

### � HIGH: IDOR
- User xem được dữ liệu riêng tư của user khác
- Có phân tích chi tiết: leaked_fields, analysis
- **Không báo lỗi với public endpoints** (jobs, companies)

### � MEDIUM: RBAC_BYPASS
- HR bị chặn quyền hợp lệ (có thể là bug)

---

## Xem kết quả

### Console
```
Phase 7: HR-Specific Authorization Testing (FOCUS)
Chạn kiểm tra chuyên sâu cho HR role...
Found X HR-specific authorization issues
```

### HTML Report
```
reports/html/report_overview.html   ← Mở file này
reports/html/report_detail.html
```

### JSON Data
```
reports/json/report_YYYYMMDD_HHMMSS.json
```

---

## Troubleshooting

### ❓ Không connect được API
```cmd
# Kiểm tra API đang chạy
curl http://127.0.0.1:8080/api/v1/

# Sửa BASE_URL trong config/settings.py nếu khác port
```

### ❓ Không login được
```
# Check email/password đúng không
# Check endpoint login: /api/v1/auth/login
```

### ❓ Không test được HR
```
# Cần có ít nhất:
# - 1 HR user (hr1@gmail.com)
# - 1 User user (user1@gmail.com)
# Trong TEST_USERS của settings.py
```

---

## Đọc thêm

- `README_HR_FOCUS.md` - Chi tiết đầy đủ
- `CHANGELOG_HR_FOCUS.md` - Danh sách thay đổi
- `config/permissions.py` - Config quyền hạn

---

## Cấu trúc project

```
api-security-tester/
├── main.py                    ← Chạy file này
├── config/
│   ├── settings.py           ← Config chính
│   ├── permissions.py        ← Config quyền ⭐ MỚI
│   └── endpoints.py
├── core/
│   ├── auth_tests.py         ← Cập nhật (skip public)
│   ├── idor.py               ← Cập nhật (skip public)
│   ├── advanced_authz.py     ← Cập nhật (dùng permissions)
│   ├── hr_tests.py           ← Module mới ⭐
│   └── ...
├── reports/
│   ├── html/                 ← HTML reports
│   └── json/                 ← JSON data
└── specs/
    └── openapi.yaml          ← OpenAPI spec
```

---

**Lưu ý:** Tool dùng rate limiting (0.3s/request) để tránh quá tải server.
