# API Security Tester

## Hướng dẫn cấu hình và sử dụng tool

### 1. Seed user test và lấy credentials
- Tạo user test bằng tinker/seeder (Laravel):

```bash
php artisan tinker
>>> \App\Models\User::create(['name'=>'User1','email'=>'user1@example.com','password'=>bcrypt('secret')]);
>>> \App\Models\User::create(['name'=>'Admin','email'=>'admin@example.com','password'=>bcrypt('secret')]);
```

### 2. Lấy token bằng login endpoint
- Dùng curl để login và lấy token:
```bash
curl -i -X POST http://127.0.0.1:8000/api/v1/login \
   -H "Content-Type: application/json" \
   -d '{"email":"user1@example.com","password":"secret"}'
```
- Copy giá trị `access_token` hoặc `token` trong response JSON.

### 3. Cấu hình tool
- Mở file `config/settings.py` và điền thông tin user, login endpoint:
```python
TEST_USERS = [
      {"email": "user1@example.com", "password": "secret", "role": "user"},
      {"email": "admin@example.com", "password": "secret", "role": "admin"}
]
LOGIN_FLOW = {
      "endpoint": "/login",
      "body_template": {"email": "", "password": ""},
      "token_path": ["access_token", "token", "jwt"]
}
```
- Nếu muốn dùng token thủ công, điền vào `AUTH_TOKEN = "<token>"`

### 4. Chạy tool
```bash
python main.py
```
- Tool sẽ tự động login, lấy token cho từng role và kiểm thử các endpoint.

### 5. Kiểm thử AuthZ/IDOR thủ công
- Đăng nhập bằng user1, lấy token.
- Gọi endpoint của user khác:
```bash
curl -s -H "Authorization: Bearer <TOKEN_USER1>" http://127.0.0.1:8000/api/v1/user/profile/2 | jq .
```
- Nếu trả về dữ liệu user2 (mã 200), có thể bị lỗ hổng IDOR/BOLA.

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
