"""
Enhanced Authentication and Authorization testing
Focus on AuthN/AuthZ vulnerabilities and token manipulation
"""
from typing import Optional, Dict, Any, List
from core.http_client import send_request
from core.token_utils import looks_like_jwt, tamper_jwt_change_role, extract_token_from_json
from core.utils import logger
from config.safe_mode import is_safe_to_test
from config.permissions import is_public_endpoint
# Import helper to check if data is private vs public
from core.idor import _is_user_specific_data
import time
import json
import base64
import re

RATE_LIMIT_SLEEP = 0.3


def test_endpoint_authentication(path: str, method: str = "GET", body: dict = None) -> Dict[str, Any]:
    """
    Comprehensive authentication test for an endpoint
    Tests: no auth, invalid token, expired token, etc.
    
    CHÚ Ý: Bỏ qua các public endpoints (companies, jobs, skills, email)
    """
    result = {
        "endpoint": f"{method} {path}",
        "tests": {},
        "issues": []
    }
    
    # KIỂM TRA: Nếu là public endpoint thì bỏ qua
    if is_public_endpoint(path):
        logger.info(f"Bỏ qua test auth cho public endpoint: {method} {path}")
        result["tests"]["public_endpoint"] = {
            "status": "skipped",
            "reason": "Public endpoint - không yêu cầu authentication"
        }
        return result
    
    # Test 1: No authentication
    try:
        resp = send_request(method, path, headers={}, json_body=body)
        result["tests"]["no_auth"] = {
            "status": resp.status_code,
            "body_preview": str(resp.text[:200]) if resp.text else ""
        }
        
        if resp.status_code in [200, 201]:
            result["issues"].append({
                "type": "BROKEN_AUTH",
                "severity": "HIGH",
                "description": "Endpoint accessible without authentication",
                "evidence": {
                    "test_type": "No Authentication",
                    "endpoint": f"{method} {path}",
                    "request": {
                        "method": method,
                        "path": path,
                        "headers": {},
                        "body": body
                    },
                    "response": {
                        "status_code": resp.status_code,
                        "headers": dict(resp.headers),
                        "body": resp.text[:500] if resp.text else ""
                    },
                    "vulnerability": "Endpoint returned success status without any authentication token"
                }
            })
    except Exception as e:
        result["tests"]["no_auth"] = {"error": str(e)}
    
    time.sleep(RATE_LIMIT_SLEEP)
    
    # Test 2: Invalid token format
    try:
        resp = send_request(method, path, headers={"Authorization": "Bearer invalid_token_format"}, json_body=body)
        result["tests"]["invalid_token"] = {
            "status": resp.status_code,
            "body_preview": str(resp.text[:200]) if resp.text else ""
        }
        
        if resp.status_code in [200, 201]:
            result["issues"].append({
                "type": "BROKEN_AUTH",
                "severity": "HIGH",
                "description": "Endpoint accepts invalid token format",
                "evidence": {
                    "test_type": "Invalid Token Format",
                    "endpoint": f"{method} {path}",
                    "request": {
                        "method": method,
                        "path": path,
                        "headers": {"Authorization": "Bearer invalid_token_format"},
                        "body": body
                    },
                    "response": {
                        "status_code": resp.status_code,
                        "headers": dict(resp.headers),
                        "body": resp.text[:500] if resp.text else ""
                    },
                    "vulnerability": "Endpoint accepted completely invalid token format and returned success"
                }
            })
    except Exception as e:
        result["tests"]["invalid_token"] = {"error": str(e)}
    
    time.sleep(RATE_LIMIT_SLEEP)
    
    # Test 3: Empty Bearer token
    try:
        resp = send_request(method, path, headers={"Authorization": "Bearer "}, json_body=body)
        result["tests"]["empty_token"] = {
            "status": resp.status_code
        }
        
        if resp.status_code in [200, 201]:
            result["issues"].append({
                "type": "BROKEN_AUTH",
                "severity": "HIGH",
                "description": "Endpoint accepts empty Bearer token",
                "evidence": {
                    "test_type": "Empty Bearer Token",
                    "endpoint": f"{method} {path}",
                    "request": {
                        "method": method,
                        "path": path,
                        "headers": {"Authorization": "Bearer "},
                        "body": body
                    },
                    "response": {
                        "status_code": resp.status_code,
                        "headers": dict(resp.headers),
                        "body": resp.text[:500] if resp.text else ""
                    },
                    "vulnerability": "Endpoint accepted empty Bearer token (just 'Bearer ' with no actual token)"
                }
            })
    except Exception as e:
        result["tests"]["empty_token"] = {"error": str(e)}
    
    time.sleep(RATE_LIMIT_SLEEP)
    
    # Test 4: Wrong auth scheme
    try:
        resp = send_request(method, path, headers={"Authorization": "Basic dGVzdDp0ZXN0"}, json_body=body)
        result["tests"]["wrong_scheme"] = {
            "status": resp.status_code
        }
        
        if resp.status_code in [200, 201]:
            result["issues"].append({
                "type": "BROKEN_AUTH",
                "severity": "MEDIUM",
                "description": "Endpoint accepts wrong authentication scheme",
                "evidence": {
                    "test_type": "Wrong Authentication Scheme",
                    "endpoint": f"{method} {path}",
                    "request": {
                        "method": method,
                        "path": path,
                        "headers": {"Authorization": "Basic dGVzdDp0ZXN0"},
                        "body": body
                    },
                    "response": {
                        "status_code": resp.status_code,
                        "headers": dict(resp.headers),
                        "body": resp.text[:500] if resp.text else ""
                    },
                    "vulnerability": "Endpoint accepted Basic authentication when it should only accept Bearer tokens"
                }
            })
    except Exception as e:
        result["tests"]["wrong_scheme"] = {"error": str(e)}
    
    return result


def test_token_manipulation(token: str, endpoint: str, method: str = "GET") -> List[Dict[str, Any]]:
    """
    Test various JWT token manipulation attacks
    """
    findings = []
    
    if not token or not looks_like_jwt(token):
        return findings
    
    try:
        parts = token.split('.')
        if len(parts) != 3:
            return findings
        
        header_b64, payload_b64, signature = parts
        
        # Decode payload
        rem = len(payload_b64) % 4
        if rem == 2:
            payload_b64_padded = payload_b64 + "=="
        elif rem == 3:
            payload_b64_padded = payload_b64 + "="
        else:
            payload_b64_padded = payload_b64
        
        payload_bytes = base64.urlsafe_b64decode(payload_b64_padded.encode('utf-8'))
        payload = json.loads(payload_bytes)
        
        logger.info(f"Payload token gốc: {json.dumps(payload, indent=2)}")
        
        # Test 1: None algorithm attack
        try:
            # Create header with "alg": "none"
            none_header = {"alg": "none", "typ": "JWT"}
            none_header_b64 = base64.urlsafe_b64encode(
                json.dumps(none_header, separators=(',', ':')).encode()
            ).decode().rstrip('=')
            
            payload_b64_clean = base64.urlsafe_b64encode(
                json.dumps(payload, separators=(',', ':')).encode()
            ).decode().rstrip('=')
            
            # JWT with none algorithm (no signature)
            none_token = f"{none_header_b64}.{payload_b64_clean}."
            
            resp = send_request(method, endpoint, headers={"Authorization": f"Bearer {none_token}"})
            time.sleep(RATE_LIMIT_SLEEP)
            
            if resp.status_code in [200, 201]:
                findings.append({
                    "type": "TOKEN_TAMPER",
                    "severity": "CRITICAL",
                    "endpoint": f"{method} {endpoint}",
                    "description": "JWT None Algorithm Attack successful - token signature not verified",
                    "evidence": {
                        "tampered_token": none_token[:50] + "...",
                        "status": resp.status_code,
                        "response_preview": str(resp.text[:200])
                    }
                })
                logger.warning(f"Thuật toán JWT None được chấp nhận trên {endpoint}")
        except Exception as e:
            logger.debug(f"Lỗi kiểm tra thuật toán None: {e}")
        
        # Test 2: Remove signature
        try:
            no_sig_token = f"{header_b64}.{payload_b64}."
            resp = send_request(method, endpoint, headers={"Authorization": f"Bearer {no_sig_token}"})
            time.sleep(RATE_LIMIT_SLEEP)
            
            if resp.status_code in [200, 201]:
                findings.append({
                    "type": "TOKEN_TAMPER",
                    "severity": "CRITICAL",
                    "endpoint": f"{method} {endpoint}",
                    "description": "Token accepted without signature",
                    "evidence": {
                        "status": resp.status_code
                    }
                })
        except Exception as e:
            logger.debug(f"Lỗi kiểm tra không có chữ ký: {e}")
        
        # Test 3: Modify role/permissions in payload
        tampering_attempts = []
        
        # Try to escalate to admin
        if "role" in payload:
            for new_role in ["admin", "ADMIN", "superuser", "root"]:
                tampered = payload.copy()
                tampered["role"] = new_role
                tampering_attempts.append(("role", new_role, tampered))
        
        # Try to set isAdmin flag
        for admin_flag in ["isAdmin", "is_admin", "admin", "superuser"]:
            tampered = payload.copy()
            tampered[admin_flag] = True
            tampering_attempts.append((admin_flag, True, tampered))
        
        # Try to modify user ID
        if "sub" in payload or "userId" in payload or "user_id" in payload:
            for id_field in ["sub", "userId", "user_id", "id"]:
                if id_field in payload:
                    tampered = payload.copy()
                    original_id = tampered[id_field]
                    # Try to change to another user's ID
                    try:
                        tampered[id_field] = str(int(original_id) + 1) if str(original_id).isdigit() else "1"
                    except:
                        tampered[id_field] = "1"
                    tampering_attempts.append((id_field, tampered[id_field], tampered))
        
        # Test each tampering attempt
        for field, new_value, tampered_payload in tampering_attempts[:5]:  # Limit attempts
            try:
                tampered_payload_b64 = base64.urlsafe_b64encode(
                    json.dumps(tampered_payload, separators=(',', ':')).encode()
                ).decode().rstrip('=')
                
                # Keep original signature (signature not verified)
                tampered_token = f"{header_b64}.{tampered_payload_b64}.{signature}"
                
                resp = send_request(method, endpoint, headers={"Authorization": f"Bearer {tampered_token}"})
                time.sleep(RATE_LIMIT_SLEEP)
                
                if resp.status_code in [200, 201]:
                    findings.append({
                        "type": "TOKEN_TAMPER",
                        "severity": "CRITICAL",
                        "endpoint": f"{method} {endpoint}",
                        "description": f"JWT accepted with tampered '{field}' claim (changed to '{new_value}')",
                        "evidence": {
                            "field_modified": field,
                            "new_value": new_value,
                            "status": resp.status_code,
                            "original_payload": payload,
                            "tampered_payload": tampered_payload
                        }
                    })
                    logger.warning(f"Thao tác token thành công trên {endpoint}: {field} -> {new_value}")
            except Exception as e:
                logger.debug(f"Lỗi kiểm tra thao tác token ({field}): {e}")
        
    except Exception as e:
        logger.debug(f"Lỗi kiểm tra thao tác token: {e}")
    
    return findings


def test_horizontal_privilege_escalation(owner_token: str, attacker_token: str, path: str, method: str = "GET") -> Optional[Dict[str, Any]]:
    """
    Test if attacker with valid token can access owner's resources
    This is for same-level privilege escalation (user to user)
    """
    if not owner_token or not attacker_token:
        return None
    
    result = {
        "endpoint": f"{method} {path}",
        "type": "HORIZONTAL_PRIVILEGE_ESCALATION",
        "tests": {}
    }
    
    # Owner request
    try:
        owner_resp = send_request(method, path, headers={"Authorization": f"Bearer {owner_token}"})
        result["tests"]["owner"] = {
            "status": owner_resp.status_code,
            "body": owner_resp.json() if owner_resp.status_code == 200 else None
        }
        time.sleep(RATE_LIMIT_SLEEP)
    except Exception as e:
        result["tests"]["owner"] = {"error": str(e)}
        return None
    
    # Attacker request
    try:
        attacker_resp = send_request(method, path, headers={"Authorization": f"Bearer {attacker_token}"})
        result["tests"]["attacker"] = {
            "status": attacker_resp.status_code,
            "body": attacker_resp.json() if attacker_resp.status_code == 200 else None
        }
        time.sleep(RATE_LIMIT_SLEEP)
    except Exception as e:
        result["tests"]["attacker"] = {"error": str(e)}
        return result
    
    # Check if attacker got owner's data
    if attacker_resp.status_code == 200 and owner_resp.status_code == 200:
        try:
            owner_data = result["tests"]["owner"]["body"]
            attacker_data = result["tests"]["attacker"]["body"]
            
            # Check if responses are identical
            if owner_data == attacker_data:
                # CRITICAL: Check if this is actually PRIVATE data or just PUBLIC data
                # Use the same logic as core/idor.py to avoid false positives
                is_private = _is_user_specific_data(owner_data, owner_id="owner", tested_id="attacker")
                
                if is_private:
                    # This is a real IDOR - identical responses contain PRIVATE data
                    attack_scenario = f"""Kịch bản tấn công chi tiết:
1. Attacker đăng nhập với tài khoản hợp lệ của riêng họ
2. Attacker lấy được JWT token hợp lệ từ phiên đăng nhập
3. Attacker gửi request: {method} {path}
4. API trả về HTTP {attacker_resp.status_code} với dữ liệu PRIVATE của owner
5. Attacker có thể lặp lại với nhiều resource IDs khác để thu thập dữ liệu của nhiều users"""
                    
                    exploitation_steps = f"""Các bước khai thác lỗ hổng:
→ Bước 1: Login với tài khoản bất kỳ để lấy valid JWT token
→ Bước 2: Phân tích API endpoint: {method} {path}
→ Bước 3: Thử các resource IDs khác nhau trong path
→ Bước 4: API trả về dữ liệu PRIVATE của users khác mà không kiểm tra ownership
→ Bước 5: Attacker có thể dump toàn bộ database bằng cách iterate qua tất cả IDs"""
                    
                    result["issue"] = {
                        "type": "IDOR",
                        "severity": "CRITICAL",
                        "description": "Kẻ tấn công có thể truy cập dữ liệu PRIVATE của chủ sở hữu token hợp lệ của riêng họ",
                        "attack_scenario": attack_scenario,
                        "exploitation_steps": exploitation_steps,
                        "vulnerable_endpoint_pattern": f"{method} {path}",
                        "evidence": {
                            "owner_response": owner_data,
                            "attacker_response": attacker_data
                        }
                    }
                    return result
                else:
                    # Responses are identical BUT it's PUBLIC data (skills, jobs, companies)
                    # This is NOT a vulnerability - skip reporting
                    logger.debug(f"✓ Skipped IDOR for {path} - identical responses but PUBLIC data (skills/jobs/companies/etc.)")
                    return None
        except Exception as e:
            logger.debug(f"Lỗi so sánh leo thang đặc quyền: {e}")
    
    return None


def test_vertical_privilege_escalation(user_token: str, admin_endpoint: str, method: str = "GET", body: dict = None) -> Optional[Dict[str, Any]]:
    """
    Test if regular user can access admin-only endpoints
    This is for vertical privilege escalation (user to admin)
    """
    if not user_token:
        return None
    
    result = {
        "endpoint": f"{method} {admin_endpoint}",
        "type": "VERTICAL_PRIVILEGE_ESCALATION"
    }
    
    try:
        resp = send_request(method, admin_endpoint, 
                          headers={"Authorization": f"Bearer {user_token}"}, 
                          json_body=body)
        
        result["status"] = resp.status_code
        result["body_preview"] = str(resp.text[:200]) if resp.text else ""
        
        if resp.status_code in [200, 201]:
            result["issue"] = {
                "type": "PRIVILEGE_ESCALATION",
                "severity": "CRITICAL",
                "description": "Regular user can access admin-only endpoint",
                "evidence": {
                    "status": resp.status_code,
                    "response": resp.text[:500]
                }
            }
            return result
            
    except Exception as e:
        logger.debug(f"Lỗi kiểm tra leo thang đặc quyền dọc: {e}")
    
    return None


def comprehensive_auth_test(endpoint: str, method: str, owner_token: str = None, 
                           attacker_token: str = None, body: dict = None) -> List[Dict[str, Any]]:
    """
    Run comprehensive authentication/authorization tests on an endpoint
    """
    # Extract resource ID from endpoint for safe mode check
    resource_id = None
    match = re.search(r'/(\d+)(?:/|$)', endpoint)
    if match:
        resource_id = match.group(1)
    
    # Safe mode check - prevent operations on protected resources
    if not is_safe_to_test(method, endpoint, resource_id):
        logger.info(f"⚠️ Skipping protected resource in comprehensive auth test: {method} {endpoint} (ID: {resource_id})")
        return []
    
    all_findings = []
    
    # 1. Basic authentication tests
    logger.info(f"Đang kiểm tra xác thực cho {method} {endpoint}")
    auth_result = test_endpoint_authentication(endpoint, method, body)
    if auth_result.get("issues"):
        all_findings.extend(auth_result["issues"])
    
    # 2. Token manipulation tests (if we have a valid token)
    if owner_token:
        logger.info(f"Đang kiểm tra thao tác token cho {method} {endpoint}")
        tamper_findings = test_token_manipulation(owner_token, endpoint, method)
        all_findings.extend(tamper_findings)
    
    # 3. Horizontal privilege escalation (if we have both tokens)
    if owner_token and attacker_token and "{id}" not in endpoint:
        logger.info(f"Đang kiểm tra leo thang đặc quyền ngang cho {method} {endpoint}")
        horiz_result = test_horizontal_privilege_escalation(owner_token, attacker_token, endpoint, method)
        if horiz_result and horiz_result.get("issue"):
            all_findings.append(horiz_result["issue"])
    
    return all_findings
