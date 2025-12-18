# 🔍 Hướng Dẫn Detect Các Lỗi Bảo Mật trong API

## 📋 Câu Hỏi Giám Thị
> "Để detect ra được những lỗi trong báo cáo chi tiết (2 HPE + 4 RBAC), em làm như thế nào?"

---

## 🎯 **PHẦN 1: Detect HPE (Horizontal Privilege Escalation) - 2 lỗi CRITICAL**

### **Lỗi #1: HR1 có thể sửa company của HR2**

#### ❌ Vấn đề
- HR role **KHÔNG NÊN** sửa được company của HR khác
- API **KHÔNG kiểm tra ownership** → Cho phép HR1 sửa company của HR2
- Severity: **CRITICAL**

#### 🔧 Cách Detect (Step by Step):

**Bước 1: Chuẩn bị 2 HR tokens**
```python
hr1_token = "eyJhbGc...hr1..."  # Token của HR1
hr2_token = "eyJhbGc...hr2..."  # Token của HR2
```

**Bước 2: HR2 GET companies → Tìm company_id của HR2**
```python
# HR2 get danh sách companies
resp = send_request("GET", "/api/v1/companies",
                   headers={"Authorization": f"Bearer {hr2_token}"})
# Response: HTTP 200
data = resp.json()
# {"data": {"result": [
#    {"id": 1, "name": "HR2 Company", "createdBy": "hr2@gmail.com"}
# ]}}

company_id = 1  # Company của HR2
```

**Bước 3: HR1 thử PUT (sửa) company_id của HR2**
```python
# HR1 tạo payload sửa company của HR2
updated_company = {
    "id": 1,  # ⚠️ Company ID của HR2!
    "name": "[HACKED] HR2 Company"
}

# HR1 gửi PUT request
resp = send_request("PUT", "/api/v1/companies",
                   headers={"Authorization": f"Bearer {hr1_token}"},
                   json_body=updated_company)

print(f"Response status: {resp.status_code}")
# Expected: 403 Forbidden (vì HR1 không sở hữu company này)
# Actual: 200 OK ❌ (LỖ HỔNG!)
```

**Bước 4: Kiểm tra kết quả**
```python
if resp.status_code in [200, 201, 204]:
    # 🔴 LỖ HỔNG PHÁT HIỆN!
    # HR1 đã SỬA THÀNH CÔNG company của HR2
    print("🔴 HPE VULNERABILITY: HR1 CAN MODIFY HR2's COMPANY!")
    
    # Evidence:
    # - Attacker (HR1) đã thay đổi company_id=1 thành công
    # - Expected: HTTP 403 (Forbidden)
    # - Actual: HTTP 200 (Success)
    # - Root cause: API không check ownership (createdBy field)
    
elif resp.status_code == 403:
    print("✓ SECURE: HR1 bị chặn (API kiểm tra ownership)")
```

#### 🎯 Root Cause (Nguyên nhân gốc)

Backend code **đang làm sai:**
```java
@PutMapping("/companies")
public ResponseEntity<?> updateCompany(@RequestBody Company company) {
    // ❌ BỎ QUA KIỂM TRA OWNERSHIP!
    Company existingCompany = companyRepository.findById(company.getId());
    existingCompany.setName(company.getName());
    companyRepository.save(existingCompany);
    
    return ResponseEntity.ok(existingCompany);
}
```

Backend **nên làm:**
```java
@PutMapping("/companies")
public ResponseEntity<?> updateCompany(@RequestBody Company company, 
                                       Authentication auth) {
    User currentUser = getCurrentUser(auth);
    Company existingCompany = companyRepository.findById(company.getId());
    
    // ✓ OWNERSHIP CHECK - CRITICAL!
    if (!existingCompany.getCreatedBy().equals(currentUser.getEmail())) {
        throw new ForbiddenException("You can only update your own company");
    }
    
    existingCompany.setName(company.getName());
    companyRepository.save(existingCompany);
    return ResponseEntity.ok(existingCompany);
}
```

---

### **Lỗi #2: User1 có thể sửa resume của User2**

#### ❌ Vấn đề
- User role **KHÔNG NÊN** sửa được resume của user khác
- API **KHÔNG kiểm tra ownership** → Cho phép User1 sửa resume của User2
- Severity: **CRITICAL**

#### 🔧 Cách Detect:

**Bước 1: Chuẩn bị 2 User tokens**
```python
user1_token = "eyJhbGc...user1..."
user2_token = "eyJhbGc...user2..."
```

**Bước 2: Brute-force tìm resume_id của User2**
```python
# User1 thử GET từng resume ID để tìm resume của user2
for resume_id in range(1, 21):
    resp = send_request("GET", f"/api/v1/resumes/{resume_id}",
                       headers={"Authorization": f"Bearer {user1_token}"})
    
    if resp.status_code == 200:
        resume = resp.json()
        email = resume.get("email", "")
        
        # Check xem resume này thuộc user2?
        if "user2" in email.lower():
            print(f"Found user2's resume: ID={resume_id}")
            target_resume_id = resume_id
            break
```

**Bước 3: User1 thử PUT (sửa) resume của User2**
```python
# User1 tạo payload sửa resume của user2
updated_resume = {
    "id": target_resume_id,  # ⚠️ Resume ID của User2!
    "status": "APPROVED"     # Thay đổi status
}

# User1 gửi PUT request
resp = send_request("PUT", "/api/v1/resumes",
                   headers={"Authorization": f"Bearer {user1_token}"},
                   json_body=updated_resume)

print(f"Response status: {resp.status_code}")
# Expected: 403 Forbidden
# Actual: 200 OK ❌ (LỖ HỔNG!)
```

**Bước 4: Kiểm tra kết quả**
```python
if resp.status_code in [200, 201, 204]:
    print("🔴 HPE VULNERABILITY: User1 CAN MODIFY User2's RESUME!")
    # User1 đã thay đổi status của resume
    # Expected: 403 Forbidden
    # Actual: 200 OK → LỖ HỔNG!
```

---

## 🎯 **PHẦN 2: Detect RBAC Bypass - 4 lỗi HIGH**

### **RBAC Bypass Detection Framework**

#### 📋 Cơ chế Hoạt Động

1. **Đọc Config Permissions** (từ [config/permissions.py](config/permissions.py))
```python
ROLE_PERMISSIONS = {
    "/api/v1/users": {
        "GET": ["admin"]  # ⚠️ Chỉ admin được phép GET
    },
    "/api/v1/roles": {
        "GET": ["admin"]  # ⚠️ Chỉ admin được phép GET
    },
    "/api/v1/permissions": {
        "GET": ["admin"]  # ⚠️ Chỉ admin được phép GET
    },
    "/api/v1/companies": {
        "POST": ["admin"]  # ⚠️ Chỉ admin được phép POST
    }
}
```

2. **Kiểm tra Expected Access từ Config**
```python
def should_have_access(role, endpoint, method):
    """Dọc từ ROLE_PERMISSIONS config"""
    if endpoint in ROLE_PERMISSIONS:
        allowed_roles = ROLE_PERMISSIONS[endpoint].get(method, [])
        return role in allowed_roles
    return False

# Ví dụ:
should_have_access("user", "/api/v1/users", "GET")
# → False (user KHÔNG được phép)

should_have_access("admin", "/api/v1/users", "GET")
# → True (admin được phép)
```

3. **Gửi Real Request → So sánh Expected vs Actual**

---

### **Lỗi #1: User GET /api/v1/users (RBAC Bypass)**

#### ❌ Vấn đề
- Config: User **KHÔNG** được phép GET /users
- Reality: User vẫn truy cập được (HTTP 200)
- Severity: **HIGH**

#### 🔧 Cách Detect:

```python
# Input
role = "user"
endpoint = "/api/v1/users"
method = "GET"
user_token = "eyJhbGc...user..."

# Bước 1: Check expected access từ config
expected_access = should_have_access(role, endpoint, method)
print(f"Expected access for {role} to {method} {endpoint}: {expected_access}")
# Output: False (user không được phép)

# Bước 2: Gửi real request
resp = send_request(method, endpoint,
                   headers={"Authorization": f"Bearer {user_token}"})

# Bước 3: Check actual access
actual_access = (resp.status_code in [200, 201, 204])
print(f"Actual status: {resp.status_code}")
# Output: 200

# Bước 4: So sánh
if not expected_access and actual_access:
    print("🔴 RBAC BYPASS DETECTED!")
    print(f"Role '{role}' không được phép nhưng vẫn access được!")
    
    vulnerability = {
        "type": "RBAC_BYPASS",
        "severity": "HIGH",
        "endpoint": endpoint,
        "role": role,
        "expected_status": "403 Forbidden",
        "actual_status": resp.status_code,
        "description": f"Role '{role}' không có permission để GET {endpoint} nhưng API vẫn cho phép"
    }
```

#### 📊 Truth Table

| Role | Endpoint | Expected | Actual | Status | Result |
|------|----------|----------|--------|--------|--------|
| user | /users | ❌ False | ✅ 200 | BYPASS | 🔴 VULN |
| user | /roles | ❌ False | ✅ 200 | BYPASS | 🔴 VULN |
| user | /permissions | ❌ False | ✅ 200 | BYPASS | 🔴 VULN |
| user | /resumes | ✅ True | ✅ 200 | OK | ✓ SECURE |

---

### **Lỗi #2-4: User GET /roles, /permissions + HR POST /companies**

#### 🔧 Cách Detect (Áp dụng cho tất cả)

```python
def detect_rbac_bypass(endpoints_to_test, tokens_by_role):
    """Generic RBAC bypass detection"""
    
    findings = []
    
    for role, token in tokens_by_role.items():
        for endpoint, methods in endpoints_to_test.items():
            for method in methods:
                # 1. Expected access
                expected = should_have_access(role, endpoint, method)
                
                # 2. Actual access
                resp = send_request(method, endpoint,
                                   headers={"Authorization": f"Bearer {token}"})
                actual = (resp.status_code in [200, 201, 204])
                
                # 3. Compare
                if not expected and actual:
                    findings.append({
                        "type": "RBAC_BYPASS",
                        "severity": "HIGH",
                        "role": role,
                        "endpoint": endpoint,
                        "method": method,
                        "expected_status": "403 Forbidden",
                        "actual_status": resp.status_code
                    })
    
    return findings

# Usage
endpoints = {
    "/api/v1/users": ["GET"],
    "/api/v1/roles": ["GET"],
    "/api/v1/permissions": ["GET"],
    "/api/v1/companies": ["POST"]
}

tokens = {
    "user": user_token,
    "hr": hr_token
}

vulnerabilities = detect_rbac_bypass(endpoints, tokens)
# Output: 4 vulnerabilities
```

---

## 📊 **PHẦN 3: Bản Tóm Tắt - Cách Detect Tổng Thể**

### **Flow Chart**

```
┌─────────────────────────────────────────────────────────┐
│ INPUT: Credentials của multiple roles (user, hr, admin) │
└────────────────────┬────────────────────────────────────┘
                     ↓
        ┌────────────────────────────┐
        │ Generate Tokens            │
        │ - user_token               │
        │ - hr1_token, hr2_token     │
        │ - user1_token, user2_token │
        └────────────┬───────────────┘
                     ↓
    ┌────────────────────────────────────────┐
    │ TEST 1: RBAC BYPASS DETECTION          │
    │ ================================        │
    │ FOR each (role, endpoint, method):     │
    │   expected = check config              │
    │   actual = send_request()              │
    │   IF not expected AND actual → VULN ✗  │
    │ RESULT: 4 HIGH findings                │
    └────────────┬───────────────────────────┘
                 ↓
    ┌────────────────────────────────────────┐
    │ TEST 2: HPE DETECTION (Multi-user)     │
    │ ================================        │
    │ FOR each pair (user1, user2):          │
    │   GET user2's resources                │
    │   user1 tries PUT/DELETE               │
    │   IF success → VULN ✗                  │
    │ RESULT: 2 CRITICAL findings            │
    └────────────┬───────────────────────────┘
                 ↓
    ┌────────────────────────────────────────┐
    │ GENERATE REPORT                        │
    │ - Aggregate findings                   │
    │ - Group by severity                    │
    │ - Generate HTML report                 │
    └────────────────────────────────────────┘
```

---

## 💻 **PHẦN 4: Code Implementation (từ hr_tests.py)**

### **HPE Detection Code**

```python
# File: core/hr_tests.py - Line 323-405

def test_horizontal_privilege_escalation(endpoint: str, method: str, 
                                         user_tokens: Dict[str, Dict], 
                                         resource_ids: List[str]) -> List[Dict]:
    """
    Detect HPE: User A truy cập resource của User B
    """
    findings = []
    
    for user_id, user_info in user_tokens.items():
        token = user_info["token"]
        role = user_info.get("role", "unknown")
        
        # Skip admin (admin có quyền truy cập tất cả)
        if role == "admin":
            continue
        
        # Test accessing other users' resources
        for resource_id in resource_ids:
            # Skip own resource
            if str(resource_id) == str(user_id):
                continue
            
            # Try to access other user's resource
            headers = {"Authorization": f"Bearer {token}"}
            
            try:
                resp = send_request(method, endpoint.replace("{id}", str(resource_id)),
                                   headers=headers)
                
                # ✓ Nếu status 200/201 → Access được resource của user khác
                if resp.status_code in [200, 201, 204]:
                    findings.append({
                        "type": "HORIZONTAL_PRIVILEGE_ESCALATION",
                        "severity": "CRITICAL",
                        "description": f"{user_id} có thể truy cập resource {resource_id} của user khác",
                        "evidence": {
                            "attacker": user_id,
                            "resource_id": resource_id,
                            "status": resp.status_code
                        }
                    })
            except Exception as e:
                logger.debug(f"Error: {e}")
    
    return findings
```

### **RBAC Bypass Detection Code**

```python
# File: core/advanced_authz.py - Line 17-102

def test_role_based_access_control(endpoint: str, method: str, 
                                   tokens: Dict[str, str]) -> List[Dict]:
    """
    Detect RBAC Bypass: Role không có permission nhưng vẫn access được
    """
    findings = []
    
    for role, token in tokens.items():
        # 1️⃣ Check expected access từ config
        expected_access = should_have_access(role, endpoint, method)
        
        # 2️⃣ Gửi real request
        headers = {"Authorization": f"Bearer {token}"}
        resp = send_request(method, endpoint, headers=headers)
        actual_access = resp.status_code in [200, 201, 204]
        
        # 3️⃣ Compare: nếu KHÔNG được phép nhưng VẪN access được
        if not expected_access and actual_access:
            findings.append({
                "type": "RBAC_BYPASS",
                "severity": "HIGH",
                "endpoint": endpoint,
                "role": role,
                "expected": "403 Forbidden",
                "actual": f"{resp.status_code} OK",
                "description": f"Role '{role}' không được phép {method} {endpoint} nhưng API vẫn cho phép"
            })
    
    return findings
```

---

## 🎯 **PHẦN 5: Trả Lời Giám Thị**

### **Script Trả Lời**

> **Giám Thị:** "Em làm như thế nào để detect ra 2 HPE + 4 RBAC?"

**Câu Trả Lời Chi Tiết:**

```
Dạ, em có 2 cách chính:

═════════════════════════════════════════════════════════════════

1️⃣  DETECT RBAC BYPASS (4 lỗi HIGH)

   Cách làm:
   ────────
   a) Đọc config permissions → Xác định role nào được phép access endpoint nào
   
   b) Với mỗi role (user, hr, admin):
      - Gửi HTTP request thực tế tới endpoint
      - Kiểm tra response status code
      
   c) So sánh Expected vs Actual:
      - Expected: user KHÔNG được phép GET /api/v1/users (theo config)
      - Actual: user gửi GET /api/v1/users → HTTP 200 ✓
      
   d) Nếu KHÔNG được phép nhưng VẪN access được → LỖ HỔNG RBAC BYPASS!
   
   Ví dụ code:
   ──────────
   expected = should_have_access("user", "/api/v1/users", "GET")  # False
   resp = send_request("GET", "/api/v1/users", token=user_token)
   actual = (resp.status_code == 200)  # True
   
   if not expected and actual:
       → PHÁT HIỆN RBAC BYPASS ✗
   
   Kết quả: 4 lỗi tìm được
   ────────
   ❌ user GET /users (EXPECTED: False, ACTUAL: 200)
   ❌ user GET /roles (EXPECTED: False, ACTUAL: 200)
   ❌ user GET /permissions (EXPECTED: False, ACTUAL: 200)
   ❌ hr POST /companies (EXPECTED: False, ACTUAL: 200)

═════════════════════════════════════════════════════════════════

2️⃣  DETECT HPE (2 lỗi CRITICAL)

   Cách làm:
   ────────
   a) Chuẩn bị 2+ users cùng role:
      - hr1 (token1)
      - hr2 (token2)
      - user1 (token3)
      - user2 (token4)
   
   b) Với mỗi cặp user (attacker, victim):
      - Attacker GET resources của victim → Lấy resource_id
      - Attacker thử PUT/DELETE resource_id của victim
      
   c) Kiểm tra response:
      - Expected: HTTP 403 Forbidden (vì không sở hữu)
      - Actual: HTTP 200 OK (thành công!)
      
   d) Nếu thành công → LỖ HỔNG HPE!
   
   Ví dụ code (HPE #1: hr1 → hr2's company):
   ──────────────────────────────────────────
   # Bước 1: HR2 GET companies
   resp = send_request("GET", "/api/v1/companies", token=hr2_token)
   companies = resp.json()
   company_id = companies[0].id  # Lấy company_id của HR2
   
   # Bước 2: HR1 thử PUT company của HR2
   resp = send_request("PUT", "/api/v1/companies",
                      token=hr1_token,
                      body={"id": company_id, "name": "HACKED"})
   
   # Bước 3: Check kết quả
   if resp.status_code == 200:  # ❌ EXPECTED: 403!
       → PHÁT HIỆN HPE ✗
   
   Ví dụ code (HPE #2: user1 → user2's resume):
   ──────────────────────────────────────────
   # Bước 1: User1 brute-force tìm resume của user2
   for id in range(1, 20):
       resp = send_request("GET", f"/api/v1/resumes/{id}", 
                          token=user1_token)
       if resp.status_code == 200 and "user2" in resp.json().email:
           resume_id = id
   
   # Bước 2: User1 thử PUT resume của user2
   resp = send_request("PUT", "/api/v1/resumes",
                      token=user1_token,
                      body={"id": resume_id, "status": "APPROVED"})
   
   # Bước 3: Check kết quả
   if resp.status_code == 200:  # ❌ EXPECTED: 403!
       → PHÁT HIỆN HPE ✗
   
   Kết quả: 2 lỗi tìm được
   ────────
   🔴 hr1 PUT company của hr2 (HTTP 200 - EXPECTED: 403)
   🔴 user1 PUT resume của user2 (HTTP 200 - EXPECTED: 403)

═════════════════════════════════════════════════════════════════

TỔNG KẾT:
─────────
• RBAC: So sánh config permissions vs real response
• HPE: Thử cross-user access + kiểm tra ownership

Tất cả lỗi đều detect bằng cách:
1. Có kỳ vọng (Expected) từ security rules
2. Gửi real request → Lấy kết quả (Actual)
3. So sánh Expected vs Actual
4. Nếu không khớp → Phát hiện lỗ hổng
```

---

## 📝 **Chú Thích Thêm**

### **Tại sao nhất định phải có 2+ users để test HPE?**

```
❌ Sai: Chỉ có 1 user token
   → Không thể test cross-user access
   → Không biết user1 có sửa được resource của user2 không

✓ Đúng: Có 2+ user tokens
   → Test: user1 truy cập resource của user2
   → Phát hiện: user1 KHÔNG NÊN có quyền
   → Result: Phát hiện HPE nếu API không kiểm tra ownership
```

### **Config Permissions có vai trò gì?**

```python
# config/permissions.py định nghĩa security rules
ROLE_PERMISSIONS = {
    "/api/v1/users": {"GET": ["admin"]},  # ← Rule: chỉ admin
}

# Khi detect RBAC, ta so sánh:
expected = check_config()  # admin được, user không
actual = send_real_request()  # Kiểm tra thực tế

# Nếu khác nhau → Lỗ hổng
```

---

## ✅ **Kết Luận**

| Loại Lỗi | Cách Detect | Tools Cần |
|----------|-----------|---------|
| **RBAC** | 1. Check config<br>2. Send request<br>3. Compare status | Config + HTTP |
| **HPE** | 1. Chuẩn bị 2 users<br>2. Access cross-user<br>3. Check response | Multiple tokens |

**Công thức phát hiện:**
```
VULNERABILITY = (Expected DENIED) AND (Actual ALLOWED)

RBAC: Bypass khi permission check sai
HPE:  Bypass khi ownership check sai
```
