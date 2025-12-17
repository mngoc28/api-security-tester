# 🐛 Bug Fix - Test Execution Error

## Vấn đề

Khi nhấn button "Chạy kiểm tra bảo mật", server báo lỗi:
```
ERROR - Error running tests: expected string or bytes-like object
127.0.0.1 - - [15/Dec/2025 20:37:11] "POST /api/test HTTP/1.1" 500 -
```

## Nguyên nhân

1. **Function `comprehensive_auth_test`** cần 2 tham số riêng biệt:
   - `endpoint` (string): path của endpoint
   - `method` (string): HTTP method
   
   Nhưng code đang truyền cả dictionary `endpoint` chỉ với 1 tham số.

2. **Function `comprehensive_authorization_test`** cần:
   - `endpoints` (List[Dict]): danh sách endpoints
   - `tokens` (Dict[str, str]): dictionary với keys 'admin_token', 'user_token', 'hr_token'
   
   Nhưng code đang truyền tokens như list.

3. **Function `comprehensive_hr_authorization_test`** cần:
   - `hr_token` (str)
   - `user_token` (str)  
   - `admin_token` (str, optional)
   
   Nhưng code đang truyền endpoints và list tokens.

## Giải pháp

### 1. Sửa Authentication Tests

**Trước:**
```python
for endpoint in session_data['endpoints']:
    auth_findings = comprehensive_auth_test(endpoint, tokens[0]['token'] if tokens else None)
```

**Sau:**
```python
for endpoint in session_data['endpoints']:
    # Extract path and method from endpoint dict
    path = endpoint.get('path', '')
    method = endpoint.get('method', 'GET')
    
    # Get tokens for testing
    owner_token = tokens[0]['token'] if len(tokens) > 0 else None
    attacker_token = tokens[1]['token'] if len(tokens) > 1 else None
    
    auth_findings = comprehensive_auth_test(
        path, 
        method, 
        owner_token=owner_token,
        attacker_token=attacker_token
    )
```

### 2. Sửa Authorization Tests

**Trước:**
```python
authz_findings = comprehensive_authorization_test(
    session_data['endpoints'],
    tokens[0] if len(tokens) > 0 else None,
    tokens[1] if len(tokens) > 1 else None
)
```

**Sau:**
```python
# Prepare tokens dict
tokens_dict = {
    'admin_token': None,
    'user_token': None,
    'hr_token': None
}

for token_info in tokens:
    role = token_info.get('role', 'user')
    if role == 'admin' and tokens_dict['admin_token'] is None:
        tokens_dict['admin_token'] = token_info['token']
    elif role == 'hr' and tokens_dict['hr_token'] is None:
        tokens_dict['hr_token'] = token_info['token']
    elif role == 'user' and tokens_dict['user_token'] is None:
        tokens_dict['user_token'] = token_info['token']

authz_findings = comprehensive_authorization_test(
    session_data['endpoints'],
    tokens_dict
)
```

### 3. Sửa HR Tests

**Trước:**
```python
hr_findings = comprehensive_hr_authorization_test(
    session_data['endpoints'],
    tokens
)
```

**Sau:**
```python
# Find tokens by role
hr_token = None
user_token = None
admin_token = None

for token_info in tokens:
    role = token_info.get('role', 'user')
    if role == 'hr' and hr_token is None:
        hr_token = token_info['token']
    elif role == 'user' and user_token is None:
        user_token = token_info['token']
    elif role == 'admin' and admin_token is None:
        admin_token = token_info['token']

# Need at least HR token and one other token
if hr_token and (user_token or admin_token):
    hr_findings = comprehensive_hr_authorization_test(
        hr_token,
        user_token or admin_token,
        admin_token
    )
```

### 4. Cải thiện Error Handling

**Thêm traceback:**
```python
import traceback

except Exception as e:
    logger.error(f"Error running tests: {e}")
    logger.error(f"Traceback: {traceback.format_exc()}")
    settings.BASE_URL = original_base_url
    return jsonify({
        'error': f'Test execution failed: {str(e)}',
        'details': traceback.format_exc()
    }), 500
```

**Web interface hiển thị lỗi chi tiết:**
```javascript
if (response.ok) {
    displayResults(data);
} else {
    let errorMsg = `❌ Lỗi: ${data.error}`;
    if (data.details) {
        console.error('Error details:', data.details);
        errorMsg += '\n\nChi tiết lỗi đã được ghi vào console. Nhấn F12 để xem.';
    }
    showAlert('error', errorMsg);
    document.getElementById('progress-section').style.display = 'none';
}
```

## Files Đã Sửa

1. **web_app.py**
   - Import traceback
   - Sửa authentication test call
   - Sửa authorization test call
   - Sửa HR test call
   - Cải thiện error handling

2. **templates/web_index.html**
   - Hiển thị error details
   - Hide progress khi có lỗi
   - Log errors to console

## Test Lại

```bash
# 1. Stop server (Ctrl+C)

# 2. Start lại
python web_app.py

# 3. Truy cập
http://127.0.0.1:5000

# 4. Upload spec file
# 5. Nhập credentials:
#    - admin@gmail.com / 123456 / admin
#    - hr1@gmail.com / 123456 / hr
#    - user1@gmail.com / 123456 / user

# 6. Click "Chạy kiểm tra bảo mật"
# 7. Test sẽ chạy thành công!
```

## Kết quả

✅ Tests chạy thành công  
✅ Không còn lỗi "expected string or bytes-like object"  
✅ Error handling tốt hơn  
✅ Hiển thị lỗi chi tiết trong console  

## Notes

- Đảm bảo API server đang chạy
- Credentials phải hợp lệ
- Base URL phải đúng format
- Spec file phải valid OpenAPI format

---

**Fixed! 🎉**
