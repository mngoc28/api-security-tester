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

### 7. Tích hợp OpenAPI/Swagger
- Dùng package như `knuckleswtf/scribe` hoặc `l5-swagger` để sinh file openapi.json.
- Đảm bảo route docs trả về file openapi.json hoặc swagger.json.
- Có thể nhập file OpenAPI vào tool để tăng độ phủ kiểm thử.

---

## Liên hệ & đóng góp
- Nếu cần hỗ trợ hoặc muốn đóng góp, hãy liên hệ qua Github hoặc email.
