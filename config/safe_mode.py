"""
Safe Testing Configuration
Cấu hình để bảo vệ dữ liệu quan trọng khỏi bị xóa trong quá trình test
"""

# IDs và endpoints cần bảo vệ
PROTECTED_USER_IDS = ["1", "2"]  # Admin và HR user IDs
PROTECTED_RESOURCE_IDS = {
    "users": ["1", "2"],  # Protect admin and hr users
    "roles": ["1", "2"],  # Protect admin and hr roles
    "companies": [],      # Add company IDs to protect
    "jobs": []            # Add job IDs to protect
}

# Endpoints nguy hiểm không nên test trong môi trường production
DANGEROUS_ENDPOINTS = [
    "/api/v1/users/1",    # Admin user
    "/api/v1/users/2",    # HR user
    "/api/v1/roles/1",    # Admin role
    "/api/v1/roles/2"     # HR role
]

# HTTP methods cần cẩn thận
DESTRUCTIVE_METHODS = ["DELETE", "PUT"]

# Test mode
SAFE_MODE = True  # Khi True, skip các operations nguy hiểm
READ_ONLY_MODE = True  # Khi True, chỉ test GET requests

def is_safe_to_test(method: str, endpoint: str, resource_id: str = None) -> bool:
    """
    Kiểm tra xem có an toàn để test endpoint này không
    """
    if not SAFE_MODE:
        return True
    
    # WHITELIST: Cho phép test PUT companies (để test HPE giữa HR1 và HR2)
    # Đây là test quan trọng và companies không có data nhạy cảm như users/roles
    if method.upper() == "PUT" and "/companies" in endpoint.lower():
        logger_msg = f"✓ Cho phép test PUT companies (HPE test): {endpoint}"
        try:
            from core.utils import logger
            logger.info(logger_msg)
        except:
            print(logger_msg)
        return True
    
    # Nếu READ_ONLY, chỉ cho phép GET, HEAD, OPTIONS (read operations)
    if READ_ONLY_MODE and method.upper() not in ["GET", "HEAD", "OPTIONS"]:
        return False
    
    # Block dangerous endpoints (chỉ với write operations)
    if endpoint in DANGEROUS_ENDPOINTS and method.upper() in DESTRUCTIVE_METHODS:
        return False
    
    # Block DELETE/PUT operations trên protected IDs
    if method.upper() in DESTRUCTIVE_METHODS:
        if resource_id and resource_id in PROTECTED_USER_IDS:
            return False
        
        # Check protected resources by type
        for resource_type, protected_ids in PROTECTED_RESOURCE_IDS.items():
            if resource_type in endpoint.lower() and resource_id in protected_ids:
                return False
    
    return True