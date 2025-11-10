"""
Severity levels and OWASP API Security Top 10 2023 mapping
"""

SEVERITY_LEVELS = {
    "CRITICAL": ["IDOR", "SQL_INJECTION", "AUTH_BYPASS", "BROKEN_OBJECT_LEVEL_AUTH", "HORIZONTAL_PRIVILEGE_ESCALATION"],
    "HIGH": ["BROKEN_AUTH", "SENSITIVE_DATA_EXPOSURE", "TOKEN_TAMPER", "PRIVILEGE_ESCALATION", "BROKEN_FUNCTION_LEVEL_AUTH", "RBAC_BYPASS"],
    "MEDIUM": ["MASS_ASSIGNMENT", "EXCESSIVE_DATA_EXPOSURE", "SECURITY_MISCONFIGURATION", "INSUFFICIENT_LOGGING", "IDOR_ERROR"],
    "LOW": ["SERVER_ERROR", "RATE_LIMIT_MISSING", "IMPROPER_INVENTORY"],
    "INFO": ["MULTI_PAYLOAD_TEST", "ENDPOINT_DISCOVERY"]
}

OWASP_MAPPING = {
    "IDOR": {
        "owasp_id": "API1:2023",
        "title": "Broken Object Level Authorization",
        "description": "Người dùng có thể truy cập tài nguyên của người dùng khác bằng cách thao tác ID đối tượng",
        "cwe": ["CWE-284", "CWE-285"]
    },
    "BROKEN_AUTH": {
        "owasp_id": "API2:2023",
        "title": "Broken Authentication",
        "description": "Xác thực không đúng cách cho phép người dùng chưa được xác thực truy cập tài nguyên được bảo vệ",
        "cwe": ["CWE-287", "CWE-288"]
    },
    "TOKEN_TAMPER": {
        "owasp_id": "API2:2023",
        "title": "Broken Authentication",
        "description": "Token JWT có thể bị giả mạo hoặc sửa đổi để leo thang đặc quyền",
        "cwe": ["CWE-347", "CWE-345"]
    },
    "MASS_ASSIGNMENT": {
        "owasp_id": "API3:2023",
        "title": "Broken Object Property Level Authorization",
        "description": "Người dùng có thể sửa đổi các thuộc tính đối tượng mà họ không được phép truy cập",
        "cwe": ["CWE-915", "CWE-284"]
    },
    "PRIVILEGE_ESCALATION": {
        "owasp_id": "API8:2023",
        "title": "Security Misconfiguration",
        "description": "Người dùng có thể leo thang đặc quyền do cấu hình bảo mật không đúng",
        "cwe": ["CWE-269", "CWE-284"]
    },
    "RATE_LIMIT_MISSING": {
        "owasp_id": "API4:2023",
        "title": "Unrestricted Resource Consumption",
        "description": "Thiếu giới hạn tốc độ có thể dẫn đến lạm dụng tài nguyên và tấn công DoS",
        "cwe": ["CWE-400", "CWE-770"]
    },
    "HORIZONTAL_PRIVILEGE_ESCALATION": {
        "owasp_id": "API1:2023",
        "title": "Broken Object Level Authorization",
        "description": "Người dùng có thể truy cập tài nguyên của người dùng khác ở cùng cấp độ đặc quyền (horizontal escalation)",
        "cwe": ["CWE-284", "CWE-639"]
    },
    "RBAC_BYPASS": {
        "owasp_id": "API5:2023",
        "title": "Broken Function Level Authorization",
        "description": "Người dùng có thể vượt qua kiểm soát truy cập dựa trên vai trò và thực hiện các hành động không được phép",
        "cwe": ["CWE-285", "CWE-862"]
    },
    "IDOR_ERROR": {
        "owasp_id": "API1:2023",
        "title": "Broken Object Level Authorization",
        "description": "API trả về lỗi hoặc thông tin nhạy cảm khi thử truy cập đối tượng của người dùng khác",
        "cwe": ["CWE-284", "CWE-200"]
    }
}

REMEDIATION_GUIDES = {
    "IDOR": {
        "impact": "Người tấn công có thể truy cập, sửa đổi hoặc xóa dữ liệu của người dùng khác bằng cách thao tác ID đối tượng",
        "remediation": [
            "Triển khai kiểm tra ủy quyền đúng cách sử dụng ngữ cảnh người dùng hiện tại",
            "Sử dụng tham chiếu đối tượng gián tiếp (ánh xạ ID cụ thể cho người dùng)",
            "Xác thực quyền sở hữu trước khi truy cập tài nguyên",
            "Sử dụng UUID thay vì ID tuần tự"
        ],
        "code_example": """
# Sai - Không kiểm tra ủy quyền
@app.get("/api/jobs/{job_id}")
def get_job(job_id: int):
    return db.query(Job).filter(Job.id == job_id).first()

# Đúng - Kiểm tra quyền sở hữu
@app.get("/api/jobs/{job_id}")
def get_job(job_id: int, current_user: User):
    job = db.query(Job).filter(Job.id == job_id).first()
    if job.owner_id != current_user.id and not current_user.is_admin:
        raise HTTPException(403, "Truy cập bị từ chối")
    return job
"""
    },
    "BROKEN_AUTH": {
        "impact": "Người dùng chưa xác thực có thể truy cập tài nguyên được bảo vệ",
        "remediation": [
            "Thêm middleware xác thực vào các route được bảo vệ",
            "Triển khai xác thực JWT đúng cách",
            "Sử dụng lưu trữ token an toàn",
            "Thực thi xác thực trên tất cả endpoints nhạy cảm"
        ],
        "code_example": """
# Sai - Không xác thực
@app.get("/api/users")
def get_users():
    return db.query(User).all()

# Đúng - Yêu cầu xác thực
@app.get("/api/users")
@require_auth  # hoặc dependency injection
def get_users(current_user: User = Depends(get_current_user)):
    return db.query(User).all()
"""
    },
    "TOKEN_TAMPER": {
        "impact": "Người tấn công có thể giả mạo token hoặc leo thang đặc quyền bằng cách sửa đổi claims JWT",
        "remediation": [
            "Luôn xác minh chữ ký JWT",
            "Sử dụng khóa bí mật mạnh",
            "Xác thực tất cả claims JWT (exp, iss, aud)",
            "Không tin tưởng claims phía client mà không xác minh",
            "Xem xét sử dụng ký bất đối xứng (RS256)"
        ],
        "code_example": """
# Sai - Không xác minh chữ ký
payload = jwt.decode(token, verify=False)
if payload.get('role') == 'admin':
    return admin_data

# Đúng - Xác minh chữ ký và claims
try:
    payload = jwt.decode(token, SECRET_KEY, algorithms=['HS256'])
    # Lấy user từ DB, không tin claims token
    user = db.query(User).filter(User.id == payload['sub']).first()
    return user.role == 'admin'
except jwt.InvalidTokenError:
    raise HTTPException(401, "Token không hợp lệ")
"""
    },
    "MASS_ASSIGNMENT": {
        "impact": "Người tấn công có thể sửa đổi các trường không có quyền truy cập (ví dụ: is_admin, role)",
        "remediation": [
            "Sử dụng whitelisting trường rõ ràng",
            "Xác định các trường được phép trong models",
            "Không bao giờ chấp nhận tất cả tham số request một cách mù quáng",
            "Sử dụng validation DTO/Schema"
        ],
        "code_example": """
# Sai - Mass assignment vulnerability
@app.put("/api/users/{user_id}")
def update_user(user_id: int, data: dict):
    user = db.query(User).filter(User.id == user_id).first()
    for key, value in data.items():
        setattr(user, key, value)  # Có thể sửa is_admin, role, etc.
    db.commit()

# Đúng - Whitelist các trường được phép
class UserUpdateSchema(BaseModel):
    name: str
    email: str
    # is_admin, role KHÔNG được bao gồm

@app.put("/api/users/{user_id}")
def update_user(user_id: int, data: UserUpdateSchema):
    user = db.query(User).filter(User.id == user_id).first()
    user.name = data.name
    user.email = data.email
    db.commit()
"""
    },
    "PRIVILEGE_ESCALATION": {
        "impact": "Người dùng cấp thấp có thể truy cập các chức năng của vai trò cao hơn",
        "remediation": [
            "Triển khai kiểm soát truy cập dựa trên vai trò (RBAC)",
            "Kiểm tra quyền trên mọi thao tác nhạy cảm",
            "Sử dụng decorators/middleware để kiểm tra quyền",
            "Tuân thủ nguyên tắc least privilege",
            "Sử dụng authorization middleware cho tất cả admin endpoints"
        ],
        "code_example": """
# Sai - Không kiểm tra quyền
@app.delete("/api/users/{user_id}")
def delete_user(user_id: int, current_user: User):
    db.query(User).filter(User.id == user_id).delete()

# Đúng - Kiểm tra quyền admin
@app.delete("/api/users/{user_id}")
@require_role("admin")
def delete_user(user_id: int, current_user: User):
    if not current_user.is_admin:
        raise HTTPException(403, "Cần quyền admin")
    db.query(User).filter(User.id == user_id).delete()

# Hoặc sử dụng middleware
@app.middleware("http")
async def check_admin_access(request: Request, call_next):
    if request.url.path.startswith("/api/admin/"):
        token = request.headers.get("Authorization")
        if not token or not is_admin_token(token):
            return JSONResponse({"error": "Admin access required"}, 403)
    return await call_next(request)
"""
    },
    "RATE_LIMIT_MISSING": {
        "impact": "Lạm dụng API, credential stuffing, DoS attacks",
        "remediation": [
            "Triển khai rate limiting theo IP/người dùng",
            "Sử dụng công cụ như slowapi, flask-limiter",
            "Đặt giới hạn phù hợp cho endpoints nhạy cảm",
            "Thêm exponential backoff cho auth thất bại"
        ],
        "code_example": """
from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)

# Áp dụng rate limit
@app.post("/api/auth/login")
@limiter.limit("5 per minute")
def login(credentials: LoginSchema):
    # Logic đăng nhập
    pass
"""
    },
    "HORIZONTAL_PRIVILEGE_ESCALATION": {
        "impact": "Người dùng có thể xem, sửa đổi hoặc xóa tài nguyên của người dùng khác ở cùng cấp độ quyền",
        "remediation": [
            "Kiểm tra quyền sở hữu tài nguyên trước khi cho phép truy cập",
            "So sánh user_id từ token với owner_id của tài nguyên",
            "Sử dụng query filter theo user_id hiện tại",
            "Log tất cả các truy cập cross-user để phát hiện abuse",
            "Sử dụng UUID thay vì sequential IDs để tăng độ khó đoán"
        ],
        "code_example": """
# Sai - Không kiểm tra ownership
@app.get("/api/orders/{order_id}")
def get_order(order_id: int):
    return db.query(Order).filter(Order.id == order_id).first()

# Đúng - Kiểm tra ownership
@app.get("/api/orders/{order_id}")
def get_order(order_id: int, current_user: User = Depends(get_current_user)):
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(404, "Order not found")
    if order.user_id != current_user.id:
        raise HTTPException(403, "Access denied - not your order")
    return order
"""
    },
    "RBAC_BYPASS": {
        "impact": "Người dùng với vai trò thấp có thể thực hiện các hành động của vai trò cao hơn",
        "remediation": [
            "Triển khai RBAC middleware cho tất cả protected endpoints",
            "Kiểm tra role/permissions từ token trước khi cho phép action",
            "Sử dụng decorators như @require_role('admin') hoặc @require_permission('delete:users')",
            "Không tin tưởng role từ client request body/query params",
            "Luôn lấy role từ authenticated token hoặc session",
            "Test với nhiều role khác nhau để đảm bảo isolation"
        ],
        "code_example": """
# Sai - Không kiểm tra role
@app.delete("/api/users/{user_id}")
def delete_user(user_id: int, current_user: User):
    db.query(User).filter(User.id == user_id).delete()
    return {"message": "User deleted"}

# Đúng - Kiểm tra role admin
@app.delete("/api/users/{user_id}")
def delete_user(user_id: int, current_user: User = Depends(get_current_user)):
    if current_user.role != "admin":
        raise HTTPException(403, "Admin access required")
    db.query(User).filter(User.id == user_id).delete()
    return {"message": "User deleted"}

# Hoặc dùng decorator
@require_role("admin")
@app.delete("/api/users/{user_id}")
def delete_user(user_id: int, current_user: User = Depends(get_current_user)):
    db.query(User).filter(User.id == user_id).delete()
    return {"message": "User deleted"}
"""
    },
    "IDOR_ERROR": {
        "impact": "API trả về lỗi chi tiết hoặc thông tin nhạy cảm khi người dùng thử truy cập tài nguyên của người khác",
        "remediation": [
            "Trả về lỗi generic 404 cho tất cả unauthorized access attempts",
            "Không tiết lộ sự tồn tại của tài nguyên trong error messages",
            "Giống nhau error response cho 'not found' và 'access denied'",
            "Tránh timing attacks bằng cách thêm consistent delays",
            "Log chi tiết về unauthorized attempts phía server (không trả về client)"
        ],
        "code_example": """
# Sai - Tiết lộ thông tin
@app.get("/api/documents/{doc_id}")
def get_document(doc_id: int, current_user: User):
    doc = db.query(Document).filter(Document.id == doc_id).first()
    if not doc:
        raise HTTPException(404, "Document not found")
    if doc.owner_id != current_user.id:
        raise HTTPException(403, f"Access denied - document belongs to user {doc.owner_id}")
    return doc

# Đúng - Generic error
@app.get("/api/documents/{doc_id}")
def get_document(doc_id: int, current_user: User):
    doc = db.query(Document).filter(
        Document.id == doc_id,
        Document.owner_id == current_user.id
    ).first()
    if not doc:
        # Same error cho cả not-found và access-denied
        raise HTTPException(404, "Document not found")
    return doc
"""
    }
}

def get_severity(finding_type: str) -> str:
    """Get severity level for a finding type"""
    for severity, types in SEVERITY_LEVELS.items():
        if finding_type in types:
            return severity
    return "INFO"

def get_owasp_info(finding_type: str) -> dict:
    """Get OWASP mapping info for a finding type"""
    return OWASP_MAPPING.get(finding_type, {
        "owasp_id": "N/A",
        "name": "Unknown",
        "description": "",
        "impact": "",
        "cwe": ""
    })

def get_remediation(finding_type: str) -> dict:
    """Get remediation guidance for a finding type"""
    return REMEDIATION_GUIDES.get(finding_type, {
        "impact": "",
        "remediation": [],
        "code_example": ""
    })

def enrich_finding(finding: dict) -> dict:
    """Enrich finding with severity, OWASP mapping, and remediation info"""
    finding_type = finding.get("type", "")
    finding["severity"] = get_severity(finding_type)
    finding["owasp"] = get_owasp_info(finding_type)
    finding["remediation"] = get_remediation(finding_type)
    return finding
