"""
Advanced Authorization Testing Module
Kiểm tra phân quyền nâng cao cho API - Tập trung vào HR role
"""
from typing import List, Dict, Optional
from core.http_client import send_request
from core.utils import logger, safe_json_response
from config.safe_mode import is_safe_to_test
from config.permissions import (
    is_public_endpoint, 
    should_have_access, 
    get_allowed_roles,
    is_resume_endpoint,
    get_hr_rules_for_resource
)
import json
import re

def test_role_based_access_control(endpoint: str, method: str, tokens: Dict[str, str], body: dict = None) -> List[Dict]:
    """
    Test Role-Based Access Control (RBAC)
    Kiểm tra xem mỗi role có access đúng endpoints không
    
    Tập trung:
    - HR chỉ được quản lý resumes của công ty mình
    - HR không được xóa resumes
    - HR chỉ được xem (GET) companies, không được POST/PUT/DELETE
    - Bỏ qua public endpoints (companies, jobs, skills, email)
    """
    findings = []
    
    # KIỂM TRA: Nếu là public endpoint thì bỏ qua
    if is_public_endpoint(endpoint):
        logger.info(f"Bỏ qua RBAC test cho public endpoint: {method} {endpoint}")
        return findings
    
    for role, token in tokens.items():
        # Kiểm tra xem role có được phép truy cập endpoint này không
        expected_access = should_have_access(role, endpoint, method)
        
        # Make request with role's token
        headers = {"Authorization": f"Bearer {token}"}
        try:
            resp = send_request(method, endpoint, headers=headers, json_body=body)
            actual_access = resp.status_code in [200, 201, 204]
            
            # Phát hiện RBAC bypass: role không có quyền nhưng vẫn truy cập được
            if not expected_access and actual_access:
                # Đặc biệt chú ý đến HR với resumes
                severity = "CRITICAL" if role == "hr" and is_resume_endpoint(endpoint) else "HIGH"
                
                # Determine vulnerability type
                if role in ['user', 'hr'] and method in ['GET', 'POST', 'PUT', 'DELETE']:
                    vuln_name = "Vertical Privilege Escalation / RBAC Bypass"
                else:
                    vuln_name = "Broken Access Control / RBAC Bypass"
                
                findings.append({
                    "vulnerability": vuln_name,
                    "type": "RBAC_BYPASS",
                    "severity": severity,
                    "endpoint": endpoint,
                    "method": method,
                    "role": f"Role: {role} (không có permission)",
                    "expected": f"Role '{role}' KHÔNG NÊN có quyền {method} {endpoint} (HTTP 403)",
                    "actual": f"Role '{role}' ĐÃ truy cập THÀNH CÔNG endpoint (HTTP {resp.status_code})",
                    "evidence": f"Request: {method} {endpoint} với token role '{role}'\n"\
                              f"Response: HTTP {resp.status_code}\n"\
                              f"Permission check: FAILED - Role không có quyền nhưng vẫn access được",
                    "description": f"LỖ HỔNG PHÂN QUYỀN: Role '{role}' không có permission để {method} {endpoint} theo cấu hình RBAC, "\
                                 f"nhưng API vẫn cho phép truy cập (HTTP {resp.status_code}). "\
                                 f"Đây là lỗ hổng Vertical Privilege Escalation - user với quyền thấp có thể thực hiện hành động của admin. "\
                                 f"Attacker có thể khai thác để truy cập chức năng bị hạn chế.",
                    "remediation": f"KHẨN CẤP: Implement Role-Based Access Control cho {method} {endpoint}:\n"\
                                 f"1. Kiểm tra permissions của current user từ JWT token\n"\
                                 f"2. Verify role '{role}' KHÔNG CÓ quyền {method} trên endpoint này\n"\
                                 f"3. Return HTTP 403 Forbidden nếu role không có permission\n"\
                                 f"4. Sử dụng @PreAuthorize annotation hoặc SecurityFilterChain\n"\
                                 f"Ví dụ: @PreAuthorize(\"hasAnyRole('ADMIN', 'MANAGER')\") cho method này",
                    "details": {
                        "role": role,
                        "method": method,
                        "endpoint": endpoint,
                        "expected_access": False,
                        "actual_access": True,
                        "expected_status": "403 Forbidden",
                        "actual_status": resp.status_code,
                        "response_preview": safe_json_response(resp)[:500]
                    }
                })
                logger.warning(f"🔴 RBAC Bypass: {role} truy cập được {method} {endpoint}")
            
            # Log truy cập hợp lệ
            if expected_access and actual_access:
                logger.info(f"✓ RBAC OK: {role} có quyền truy cập {method} {endpoint}")
            elif not expected_access and not actual_access:
                logger.info(f"✓ RBAC OK: {role} bị từ chối đúng {method} {endpoint}")
                
        except Exception as e:
            logger.error(f"Lỗi test RBAC cho {role} trên {endpoint}: {e}")
    
    return findings


def test_horizontal_privilege_escalation(endpoint: str, method: str, user_tokens: Dict[str, Dict], resource_ids: List[str], body: dict = None) -> List[Dict]:
    """
    Test Horizontal Privilege Escalation  
    Kiểm tra xem user có thể truy cập resource của user khác không
    
    CHÚ Ý: Bỏ qua public endpoints (jobs, companies)
    
    Args:
        endpoint: API endpoint với {id} placeholder
        method: HTTP method
        user_tokens: Dict of {user_id: {"token": "...", "role": "..."}}
        resource_ids: List of resource IDs to test
    """
    findings = []
    
    # KIỂM TRA: Nếu là public endpoint thì bỏ qua
    if is_public_endpoint(endpoint):
        logger.info(f"Bỏ qua Horizontal Privilege Escalation test cho public endpoint: {method} {endpoint}")
        return findings
    
    for user_id, user_info in user_tokens.items():
        token = user_info["token"]
        role = user_info.get("role", "unknown")
        
        # Skip admin (admin can access all)
        if role == "admin":
            continue
        
        # Test accessing other users' resources
        for resource_id in resource_ids:
            # Skip own resource
            if str(resource_id) == str(user_id):
                continue
            
            # Safe mode check - skip protected resources
            test_endpoint = endpoint.replace("{id}", str(resource_id))
            if not is_safe_to_test(method, test_endpoint, str(resource_id)):
                logger.info(f"⚠️ Skipping protected resource: {method} {test_endpoint} (ID: {resource_id})")
                continue
            
            # Try to access other user's resource
            headers = {"Authorization": f"Bearer {token}"}
            
            try:
                resp = send_request(method, test_endpoint, headers=headers, json_body=body)
                
                # If can access others' resource -> Security issue!
                if resp.status_code in [200, 201, 204]:
                    # Tạo mô tả attack scenario chi tiết
                    attack_scenario = f"""Kịch bản tấn công chi tiết:
1. Attacker đăng nhập với tài khoản hợp lệ (User ID: {user_id}, Role: {role})
2. Attacker lấy được JWT token của chính mình
3. Attacker gửi request: {method} {test_endpoint}
4. API trả về HTTP {resp.status_code} và dữ liệu của User {resource_id}
5. Attacker có thể lặp lại với nhiều resource IDs khác để thu thập dữ liệu của nhiều users"""
                    
                    exploitation_steps = f"""Các bước khai thác lỗ hổng:
→ Bước 1: Login với tài khoản bất kỳ để lấy valid JWT token
→ Bước 2: Phân tích API endpoint pattern: {method} {endpoint}
→ Bước 3: Thử các resource IDs khác nhau (brute-force): {endpoint.replace('{id}', '1')}, {endpoint.replace('{id}', '2')}, {endpoint.replace('{id}', '3')}, ...
→ Bước 4: API trả về dữ liệu của users khác mà không kiểm tra ownership
→ Bước 5: Attacker có thể dump toàn bộ database bằng cách iterate qua tất cả IDs"""
                    
                    findings.append({
                        "vulnerability": f"Horizontal Privilege Escalation (IDOR)",
                        "type": "HORIZONTAL_PRIVILEGE_ESCALATION",
                        "severity": "CRITICAL",
                        "endpoint": test_endpoint,
                        "vulnerable_endpoint_pattern": f"{method} {endpoint}",
                        "method": method,
                        "role": f"User {user_id} (Role: {role})",
                        "expected": f"User {user_id} KHÔNG NÊN truy cập được resource của user {resource_id} (HTTP 403)",
                        "actual": f"User {user_id} ĐÃ truy cập THÀNH CÔNG resource của user {resource_id} (HTTP {resp.status_code})",
                        "evidence": f"Request: {method} {test_endpoint} với token của user {user_id}\nResponse: HTTP {resp.status_code}\nResource owner: User {resource_id}\nAttacker: User {user_id} (role: {role})",
                        "attack_scenario": attack_scenario,
                        "exploitation_steps": exploitation_steps,
                        "description": f"LỖ HỔNG NGHIÊM TRỌNG: User {user_id} (vai trò: {role}) có thể truy cập và đọc dữ liệu của user {resource_id}. "\
                                     f"API endpoint {method} {test_endpoint} không kiểm tra ownership, cho phép user này xem dữ liệu của user khác. "\
                                     f"Đây là lỗ hổng Horizontal Privilege Escalation (IDOR) - attacker có thể brute-force resource IDs để truy cập toàn bộ dữ liệu người dùng khác.",
                        "remediation": f"KHẨN CẤP: Thêm ownership validation trong API endpoint {method} {endpoint}:\n"\
                                     f"1. Kiểm tra current user ID từ JWT token\n"\
                                     f"2. So sánh với owner ID của resource\n"\
                                     f"3. Chỉ cho phép access nếu current_user_id == resource_owner_id HOẶC user là admin\n"\
                                     f"4. Return HTTP 403 Forbidden nếu không có quyền\n"\
                                     f"Ví dụ code: if (currentUserId != resource.getOwnerId() && !isAdmin()) {{ throw new ForbiddenException(); }}",
                        "details": {
                            "attacker_user_id": user_id,
                            "attacker_role": role,
                            "victim_resource_id": resource_id,
                            "method": method,
                            "endpoint": test_endpoint,
                            "endpoint_pattern": endpoint,
                            "expected_access": False,
                            "actual_access": True,
                            "expected_status": "403 Forbidden",
                            "actual_status": resp.status_code,
                            "response_preview": safe_json_response(resp)[:500]
                        }
                    })
                    logger.warning(f"🔴 Horizontal Escalation: User {user_id} truy cập resource {resource_id}")
                else:
                    logger.info(f"✓ Horizontal Protection OK: User {user_id} không thể truy cập resource {resource_id}")
                    
            except Exception as e:
                logger.error(f"Error testing horizontal escalation: {e}")
    
    return findings


def test_resource_ownership(endpoint: str, method: str, tokens: Dict[str, str], test_data: Dict) -> List[Dict]:
    """
    Test Resource Ownership
    Kiểm tra xem user chỉ có thể thao tác với resource mà họ sở hữu
    
    Example: Staff chỉ có thể edit job của công ty họ, không phải công ty khác
    """
    findings = []
    
    # This would require more complex setup with actual resource creation
    # and ownership tracking - implement based on your API structure
    
    return findings


def test_function_level_authorization(endpoints: List[Dict], tokens: Dict[str, str]) -> List[Dict]:
    """
    Test Function-Level Authorization
    Kiểm tra xem các functions nhạy cảm có được bảo vệ đúng cách không
    
    Examples:
    - DELETE operations should be restricted
    - Admin functions should require admin role
    - Sensitive GET endpoints should require auth
    """
    findings = []
    
    sensitive_methods = ["DELETE", "PUT", "POST"]
    admin_keywords = ["admin", "role", "permission", "user"]
    
    for ep in endpoints:
        method = ep["method"].upper()
        path = ep["path"]
        
        # Extract resource ID from path
        resource_id = None
        match = re.search(r'/(\d+)(?:/|$)', path)
        if match:
            resource_id = match.group(1)
        
        # Safe mode check - skip protected resources
        if not is_safe_to_test(method, path, resource_id):
            logger.info(f"⚠️ Skipping protected resource: {method} {path}")
            continue
        
        # Test sensitive methods with non-admin users
        if method in sensitive_methods:
            for role, token in tokens.items():
                if role == "admin":
                    continue
                
                headers = {"Authorization": f"Bearer {token}"}
                try:
                    resp = send_request(method, path, headers=headers, json_body={"test": "value"})
                    
                    # Check if admin-related endpoints are accessible by non-admin
                    if any(keyword in path.lower() for keyword in admin_keywords):
                        if resp.status_code in [200, 201, 204]:
                            findings.append({
                                "type": "FUNCTION_LEVEL_AUTHORIZATION_BYPASS",
                                "severity": "CRITICAL",
                                "endpoint": f"{method} {path}",
                                "description": f"Vai trò '{role}' có thể thực hiện function admin: {method} {path}",
                                "details": {
                                    "role": role,
                                    "method": method,
                                    "endpoint": path,
                                    "expected_access": False,  # Non-admin KHÔNG NÊN truy cập admin functions
                                    "actual_access": True,     # Nhưng thực tế ĐÃ truy cập được -> LỖ HỔNG!
                                    "expected_status": "403 Forbidden",
                                    "actual_status": resp.status_code
                                },
                                "evidence": {
                                    "request": f"{method} {path}",
                                    "response_status": resp.status_code
                                }
                            })
                            logger.warning(f"🔴 Function-Level Bypass: {role} có thể thực hiện {method} {path}")
                            
                except Exception as e:
                    logger.error(f"Error testing function-level auth: {e}")
    
    return findings


def comprehensive_authorization_test(endpoints: List[Dict], tokens: Dict[str, str], resource_ids: List[str] = None) -> List[Dict]:
    """
    Comprehensive authorization testing
    Tổng hợp tất cả các kiểm tra phân quyền
    """
    all_findings = []
    
    logger.info("="*60)
    logger.info("Bắt đầu Kiểm tra Phân quyền Toàn diện")
    logger.info("="*60)
    
    # 1. Test Role-Based Access Control
    logger.info("\n[1] Testing Role-Based Access Control (RBAC)...")
    for ep in endpoints:
        method = ep["method"].upper()
        path = ep["path"]
        
        # Skip parameterized paths for RBAC test
        if "{" not in path:
            findings = test_role_based_access_control(path, method, tokens)
            all_findings.extend(findings)
    
    # 2. Test Horizontal Privilege Escalation
    if resource_ids:
        logger.info("\n[2] Testing Horizontal Privilege Escalation...")
        # Create user_tokens dict with user info
        user_tokens = {}
        for i, (role, token) in enumerate(tokens.items(), 1):
            user_tokens[str(i)] = {"token": token, "role": role}
        
        for ep in endpoints:
            method = ep["method"].upper()
            path = ep["path"]
            
            # Only test endpoints with {id} parameter
            if "{id}" in path:
                findings = test_horizontal_privilege_escalation(path, method, user_tokens, resource_ids)
                all_findings.extend(findings)
    
    # 3. Test Function-Level Authorization
    logger.info("\n[3] Testing Function-Level Authorization...")
    findings = test_function_level_authorization(endpoints, tokens)
    all_findings.extend(findings)
    
    logger.info(f"\n✓ Hoàn thành kiểm tra phân quyền: Phát hiện {len(all_findings)} vấn đề")
    
    return all_findings