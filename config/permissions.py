"""
Permission configuration for API testing
Định nghĩa quyền hạn của từng role và các API public
"""

# Danh sách các API public - không cần authentication
PUBLIC_ENDPOINTS = [
    "/api/v1/companies",
    "/api/v1/companies/{id}",
    "/api/v1/jobs",
    "/api/v1/jobs/{id}",
    "/api/v1/skills",
    "/api/v1/skills/{id}",
    "/api/v1/email",
    "/api/v1/auth/login",
    "/api/v1/auth/register",
]

# Định nghĩa quyền của từng role
# Format: {
#   "endpoint_pattern": {
#     "GET": ["admin", "hr", "user"],
#     "POST": ["admin", "hr"],
#     ...
#   }
# }
ROLE_PERMISSIONS = {
    # Auth endpoints - tất cả đều có thể access sau khi đăng nhập
    "/api/v1/auth/account": {
        "GET": ["admin", "hr", "user"]
    },
    "/api/v1/auth/refresh": {
        "GET": ["admin", "hr", "user"]
    },
    "/api/v1/auth/logout": {
        "POST": ["admin", "hr", "user"]
    },
    
    # Users management - chỉ admin
    "/api/v1/users": {
        "GET": ["admin"],
        "POST": ["admin"],
        "PUT": ["admin"]
    },
    "/api/v1/users/{id}": {
        "GET": ["admin"],
        "DELETE": ["admin"]
    },
    
    # Roles & Permissions - chỉ admin
    "/api/v1/roles": {
        "GET": ["admin"],
        "POST": ["admin"],
        "PUT": ["admin"]
    },
    "/api/v1/roles/{id}": {
        "GET": ["admin"],
        "DELETE": ["admin"]
    },
    "/api/v1/permissions": {
        "GET": ["admin"],
        "POST": ["admin"],
        "PUT": ["admin"]
    },
    "/api/v1/permissions/{id}": {
        "DELETE": ["admin"]
    },
    
    # Jobs - public GET, admin/hr có thể POST/PUT/DELETE
    "/api/v1/jobs": {
        "POST": ["admin", "hr"],
        "PUT": ["admin", "hr"]
    },
    "/api/v1/jobs/{id}": {
        "DELETE": ["admin", "hr"]
    },
    
    # Companies - public GET, chỉ admin có thể POST/PUT/DELETE
    "/api/v1/companies": {
        "POST": ["admin"],
        "PUT": ["admin"]
    },
    "/api/v1/companies/{id}": {
        "DELETE": ["admin"]
    },
    
    # Skills - public GET, chỉ admin có thể POST/PUT/DELETE
    "/api/v1/skills": {
        "POST": ["admin"],
        "PUT": ["admin"]
    },
    "/api/v1/skills/{id}": {
        "DELETE": ["admin"]
    },
    
    # Resumes - QUAN TRỌNG: đây là focus chính cho HR
    "/api/v1/resumes": {
        "GET": ["admin", "hr", "user"],  # Tất cả đều xem được
        "POST": ["admin", "hr", "user"],  # Tất cả đều tạo được
        "PUT": ["admin", "hr", "user"]    # HR chỉ được update resume của công ty mình
    },
    "/api/v1/resumes/{id}": {
        "GET": ["admin", "hr", "user"],
        "DELETE": ["admin", "user"]  # HR KHÔNG được xóa resume
    },
    "/api/v1/resumes/by-user": {
        "POST": ["admin", "hr", "user"]
    },
    
    # Subscribers - user có thể quản lý
    "/api/v1/subscribers": {
        "POST": ["admin", "user"],
        "PUT": ["admin", "user"]
    },
    "/api/v1/subscribers/skills": {
        "POST": ["admin", "user"]
    },
    
    # Files - authenticated users
    "/api/v1/files": {
        "GET": ["admin", "hr", "user"],
        "POST": ["admin", "hr", "user"]
    }
}

# HR specific rules - các quy tắc đặc biệt cho HR
HR_SPECIFIC_RULES = {
    "resumes": {
        # HR chỉ được update resume của công ty mình
        # Không được update resume của công ty khác
        "can_update_own_company_only": True,
        "can_view_all_companies": True,  # HR có thể xem resume của tất cả công ty
        "cannot_delete": True,  # HR không được xóa resume
        "cannot_create_for_other_company": True  # HR không được tạo resume cho công ty khác
    },
    "jobs": {
        # HR chỉ được quản lý job của công ty mình
        "can_manage_own_company_only": True
    },
    "companies": {
        # HR chỉ được xem, không được tạo/sửa/xóa
        "read_only": True
    }
}

def is_public_endpoint(endpoint: str) -> bool:
    """
    Kiểm tra xem endpoint có phải là public không
    """
    # Normalize endpoint
    endpoint = endpoint.strip()
    if not endpoint.startswith("/"):
        endpoint = "/" + endpoint
    
    # Exact match
    if endpoint in PUBLIC_ENDPOINTS:
        return True
    
    # Pattern match cho endpoints có {id}
    for public_ep in PUBLIC_ENDPOINTS:
        if "{id}" in public_ep:
            # Replace {id} với regex pattern
            pattern = public_ep.replace("{id}", r"\d+")
            import re
            if re.match(pattern, endpoint):
                return True
    
    return False

def get_allowed_roles(endpoint: str, method: str) -> list:
    """
    Lấy danh sách roles được phép truy cập endpoint với method cụ thể
    Trả về empty list nếu là public endpoint
    """
    # Public endpoint - không cần check role
    if is_public_endpoint(endpoint):
        return []
    
    # Normalize endpoint
    endpoint = endpoint.strip()
    if not endpoint.startswith("/"):
        endpoint = "/" + endpoint
    
    # Exact match
    if endpoint in ROLE_PERMISSIONS:
        return ROLE_PERMISSIONS[endpoint].get(method, [])
    
    # Pattern match cho endpoints có {id}
    for perm_ep, methods in ROLE_PERMISSIONS.items():
        if "{id}" in perm_ep:
            # Replace {id} với regex pattern
            pattern = perm_ep.replace("{id}", r"\d+")
            import re
            if re.match(pattern, endpoint):
                return methods.get(method, [])
    
    # Default: nếu không tìm thấy trong config, coi như cần auth (admin only)
    return ["admin"]

def should_have_access(role: str, endpoint: str, method: str) -> bool:
    """
    Kiểm tra xem role có được phép truy cập endpoint với method không
    """
    # Public endpoint - ai cũng được
    if is_public_endpoint(endpoint):
        return True
    
    allowed_roles = get_allowed_roles(endpoint, method)
    
    # Nếu không có role nào được phép và không phải public => chỉ admin
    if not allowed_roles:
        return role == "admin"
    
    return role in allowed_roles

def is_resume_endpoint(endpoint: str) -> bool:
    """
    Kiểm tra xem endpoint có phải là resume endpoint không
    """
    return "/resumes" in endpoint.lower()

def get_hr_rules_for_resource(resource: str) -> dict:
    """
    Lấy các quy tắc đặc biệt cho HR với resource cụ thể
    """
    return HR_SPECIFIC_RULES.get(resource, {})
