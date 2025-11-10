# Safe Mode Implementation - API Security Tester

## 🚨 Vấn đề đã xảy ra

Tool đã vô tình xóa tài khoản admin (ID: 1) và hr (ID: 2) trong quá trình kiểm tra DELETE endpoints khi `ALLOW_WRITE_TESTS=True`.

## ✅ Giải pháp đã triển khai

### 1. Safe Mode Configuration (`config/safe_mode.py`)

Đã tạo file cấu hình safe mode với các tính năng:

- **SAFE_MODE = True**: Bật chế độ bảo vệ tài nguyên
- **READ_ONLY_MODE = True**: Chỉ cho phép các request READ (GET, HEAD)
- **PROTECTED_USER_IDS**: Danh sách user IDs được bảo vệ (admin: 1, hr: 2)
- **PROTECTED_RESOURCE_IDS**: Bảo vệ các resources quan trọng khác

```python
PROTECTED_USER_IDS = ["1", "2"]  # Admin & HR accounts
PROTECTED_COMPANY_IDS = ["1"]     # Main company
PROTECTED_JOB_IDS = []            # Add critical job IDs here
```

### 2. Tích hợp vào Testing Modules

Safe mode đã được tích hợp vào:

✅ **core/checks.py**: `baseline_auth_check()` - Kiểm tra trước khi gửi request
✅ **core/advanced_authz.py**: 
   - `test_horizontal_privilege_escalation()` - Bảo vệ trong horizontal escalation tests
   - `test_function_level_authorization()` - Bảo vệ trong function-level tests

### 3. Settings Update (`config/settings.py`)

```python
ALLOW_WRITE_TESTS = False  # Thay đổi từ True -> False để ngăn chặn destructive operations
```

## 🔧 Cách khôi phục tài khoản đã bị xóa

### Option 1: Tạo lại qua SQL (Khuyến nghị)

Nếu có quyền truy cập database:

```sql
-- Restore admin account (ID: 1)
INSERT INTO users (id, email, password, role, created_at)
VALUES (1, 'admin@gmail.com', '<hashed_password>', 'admin', NOW());

-- Restore hr account (ID: 2)
INSERT INTO users (id, email, password, role, created_at)
VALUES (2, 'hr@gmail.com', '<hashed_password>', 'hr', NOW());
```

**Lưu ý**: Cần dùng password đã hash đúng định dạng mà API yêu cầu.

### Option 2: Tạo lại qua API Registration

Nếu API có endpoint registration:

```python
import requests

# Register admin account
requests.post('http://127.0.0.1:8080/api/v1/auth/register', json={
    'email': 'admin@gmail.com',
    'password': 'your_password',
    'role': 'admin'
})

# Register hr account
requests.post('http://127.0.0.1:8080/api/v1/auth/register', json={
    'email': 'hr@gmail.com',
    'password': 'your_password',
    'role': 'hr'
})
```

### Option 3: Restore từ backup

Nếu có database backup trước khi chạy tool:
1. Stop API server
2. Restore database từ backup
3. Restart API server

## 🛡️ Cách sử dụng Safe Mode

### Bật/Tắt Safe Mode

Trong `config/safe_mode.py`:

```python
# Bật safe mode (khuyến nghị cho production/test database)
SAFE_MODE = True
READ_ONLY_MODE = True

# Tắt safe mode (chỉ dùng cho development/throwaway database)
SAFE_MODE = False
READ_ONLY_MODE = False
```

### Thêm Protected Resources

```python
# Bảo vệ thêm user IDs
PROTECTED_USER_IDS = ["1", "2", "5", "10"]

# Bảo vệ company IDs
PROTECTED_COMPANY_IDS = ["1", "2"]

# Bảo vệ job IDs
PROTECTED_JOB_IDS = ["1", "5", "10"]
```

### Kiểm tra log khi test

Tool sẽ log các protected resources:

```
⚠️ Skipping protected resource: DELETE /api/v1/users/1 (ID: 1)
⚠️ Skipping protected resource: PUT /api/v1/users/2 (ID: 2)
```

## 📊 Test với Safe Mode

### Chạy tool với safe mode enabled

```cmd
python main.py
```

Safe mode sẽ:
- ✅ Cho phép tất cả GET/HEAD requests
- ✅ Kiểm tra authorization issues mà không làm thay đổi data
- ❌ Block DELETE/PUT/POST operations trên protected resources
- ❌ Block tất cả write operations nếu `READ_ONLY_MODE=True`

### Testing Strategy

1. **Phase 1**: Enable `READ_ONLY_MODE=True`
   - Chạy tất cả authentication checks
   - Chạy RBAC tests
   - Chạy horizontal/vertical escalation detection (chỉ READ)

2. **Phase 2**: Disable `READ_ONLY_MODE=False` + `SAFE_MODE=True`
   - Test write operations trên non-protected resources
   - Vẫn bảo vệ critical accounts (admin, hr)

3. **Phase 3**: Full testing trên disposable database
   - `SAFE_MODE=False`, `ALLOW_WRITE_TESTS=True`
   - Restore database sau khi test

## 🔍 Kết quả phát hiện Authorization Issues

Sau khi tích hợp safe mode, tool vẫn có thể phát hiện:

- ✅ **RBAC Bypass**: User thường có thể truy cập staff endpoints
- ✅ **Horizontal Privilege Escalation**: User A có thể xem data của User B
- ✅ **Vertical Privilege Escalation**: User thường có quyền admin
- ✅ **Function-Level Authorization Bypass**: Non-admin có thể thực hiện admin functions
- ✅ **Resource Ownership Issues**: Staff A có thể edit job của công ty B

Nhưng sẽ KHÔNG làm thay đổi dữ liệu protected.

## 📝 Checklist trước khi chạy tool

- [ ] Kiểm tra `config/safe_mode.py` - `SAFE_MODE=True`?
- [ ] Kiểm tra `config/settings.py` - `ALLOW_WRITE_TESTS` setting phù hợp?
- [ ] Đã thêm protected user IDs vào `PROTECTED_USER_IDS`?
- [ ] Đã có backup database (nếu test trên data thật)?
- [ ] Đã review danh sách endpoints sẽ test?

## ⚠️ Warning

**KHÔNG BAO GIỜ** chạy tool với:
- `SAFE_MODE=False` + `ALLOW_WRITE_TESTS=True` trên production database
- Không có protected resource IDs trên test database có data quan trọng
- Không có backup database

## 📞 Support

Nếu gặp vấn đề:
1. Check logs trong `reports/logs/`
2. Review safe mode configuration
3. Verify protected resource IDs
4. Test trên disposable database trước
