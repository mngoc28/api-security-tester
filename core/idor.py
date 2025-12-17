from .http_client import send_request
from deepdiff import DeepDiff
from typing import List, Dict, Any, Optional
from core.utils import logger
from config.permissions import is_public_endpoint, is_resume_endpoint
import time
import re
import json

RATE_LIMIT_SLEEP = 0.25

# Fields that indicate user-specific data (private information)
USER_SPECIFIC_FIELDS = [
    "userId", "user_id", "user", "username", "email", "phone", "phoneNumber",
    "address", "creditCard", "ssn", "password", "token", "apiKey",
    "ownerId", "owner_id", "owner", "createdBy", "created_by", "updatedBy", "updated_by",
    "accountId", "account_id", "profileId", "profile_id", "personalInfo", "private"
]

# Sensitive fields that should not be accessible to unauthorized users
SENSITIVE_FIELDS = [
    "password", "passwordHash", "hash", "salt", "token", "apiKey", "api_key",
    "secret", "privateKey", "private_key", "creditCard", "credit_card", "ssn",
    "bankAccount", "bank_account", "salary", "income", "taxId", "tax_id"
]


def _format_response_body(body: Any) -> str:
    """
    Format response body as a readable JSON string with Unicode support.
    
    Args:
        body: Response body (dict, list, or None)
        
    Returns:
        Formatted JSON string or empty string if None
    """
    if body is None:
        return ""
    try:
        return json.dumps(body, indent=2, ensure_ascii=False)
    except:
        return str(body)


def _contains_field_recursive(data: Any, field_names: List[str]) -> bool:
    """
    Recursively check if data contains any of the specified field names.
    Works with nested dicts, lists, and mixed structures.
    """
    if isinstance(data, dict):
        for key in data.keys():
            # Check if key matches any field name (case-insensitive)
            if any(field.lower() in key.lower() for field in field_names):
                return True
            # Recursively check nested values
            if _contains_field_recursive(data[key], field_names):
                return True
    elif isinstance(data, list):
        for item in data:
            if _contains_field_recursive(item, field_names):
                return True
    return False


def _is_user_specific_data(response_data: Any, owner_id: str, tested_id: str) -> bool:
    """
    Determine if response contains user-specific/private data.
    Returns True if data appears to be user-specific, False if likely public.
    """
    if not response_data:
        return False
    
    # Check for user-specific fields in response
    has_user_fields = _contains_field_recursive(response_data, USER_SPECIFIC_FIELDS)
    
    # Check if response contains the tested ID (indicates resource ownership)
    response_str = json.dumps(response_data, default=str).lower()
    contains_tested_id = str(tested_id).lower() in response_str or str(owner_id).lower() in response_str
    
    # If has user-specific fields AND contains user IDs, likely private data
    return has_user_fields and contains_tested_id


def _contains_sensitive_fields(response_data: Any) -> bool:
    """
    Check if response contains any sensitive fields that should be protected.
    """
    if not response_data:
        return False
    return _contains_field_recursive(response_data, SENSITIVE_FIELDS)


def _generate_id_variants(id_val: str) -> List[str]:
    """Return a list of ID variants to try for IDOR discovery.
    Includes off-by-one, 0/negative, large number, and UUID/string variants.
    """
    variants = []
    # numeric variants
    try:
        n = int(id_val)
        variants.extend([str(n + 1), str(max(n - 1, 0)), "0", "-1", str(10**9)])
    except Exception:
        # if not numeric, try uuid-ish and a simple string change
        variants.extend([id_val + "-x", "00000000-0000-0000-0000-000000000000"])
    # always try the original and a uuid placeholder
    variants.insert(0, id_val)
    return list(dict.fromkeys(variants))


def check_idor(path_template: str, owner_token: Optional[str], attacker_token: Optional[str], ids: List[str]) -> List[Dict[str, Any]]:
    """Check IDOR by comparing responses when fetching resources as owner, as attacker, and anonymous.

    - path_template: endpoint containing {id}
    - owner_token: token representing the owner of ids[0] (may be None)
    - attacker_token: token for a different user (may be None)
    - ids: list of sample ids; first is considered owner baseline
    
    CHÚ Ý: Bỏ qua các public endpoints (companies, jobs, skills)
    Tập trung vào resumes và các endpoints cần authorization
    """
    findings = []
    if "{id}" not in path_template or not ids:
        return findings
    
    # KIỂM TRA: Nếu là public endpoint thì bỏ qua IDOR test
    if is_public_endpoint(path_template):
        logger.info(f"Bỏ qua IDOR test cho public endpoint: {path_template}")
        return findings

    owner_id = ids[0]
    owner_variants = _generate_id_variants(owner_id)

    # build headers for contexts
    owner_headers = {"Authorization": f"Bearer {owner_token}"} if owner_token else {}
    attacker_headers = {"Authorization": f"Bearer {attacker_token}"} if attacker_token else {}

    # fetch owner baseline (try a few variants until success)
    owner_body = None
    owner_status = None
    for v in owner_variants:
        owner_path = path_template.replace("{id}", str(v))
        try:
            resp = send_request("GET", owner_path, headers=owner_headers)
        except Exception as e:
            logger.debug("Owner fetch error for %s: %s", owner_path, e)
            time.sleep(RATE_LIMIT_SLEEP)
            continue
        if resp is None:
            time.sleep(RATE_LIMIT_SLEEP)
            continue
        owner_status = resp.status_code
        try:
            owner_body = resp.json() if resp.status_code == 200 else None
        except Exception:
            owner_body = None
        # stop at first 200
        if owner_status == 200:
            break

    # now test other ids and contexts
    for test_id in ids[1:]:
        # try variants for the test id as well
        test_variants = _generate_id_variants(test_id)
        for tv in test_variants:
            path = path_template.replace("{id}", str(tv))
            evidence = {
                "path_tested": path, 
                "variant": tv, 
                "results": {},
                "endpoint": path_template,  # Add endpoint to evidence
                "method": "GET",
                "owner_id": owner_id,  # Add owner ID for clarity
                "tested_id": test_id,  # Add tested ID
                "owner_token_used": bool(owner_token),
                "attacker_token_used": bool(attacker_token)
            }

            # as attacker (or anonymous if attacker_token is None)
            try:
                resp_att = send_request("GET", path, headers=attacker_headers)
            except Exception as e:
                logger.debug("IDOR attacker request error for %s: %s", path, e)
                time.sleep(RATE_LIMIT_SLEEP)
                continue

            if resp_att is None:
                time.sleep(RATE_LIMIT_SLEEP)
                continue

            status_att = resp_att.status_code
            try:
                body_att = resp_att.json()
            except Exception:
                body_att = None

            evidence["results"]["attacker"] = {
                "status": status_att, 
                "body": _format_response_body(body_att)
            }

            # as owner (if available) -- to detect when attacker sees owner data
            try:
                owner_path = path_template.replace("{id}", str(tv))
                resp_owner = send_request("GET", owner_path, headers=owner_headers)
            except Exception as e:
                logger.debug("IDOR owner request error for %s: %s", owner_path, e)
                resp_owner = None

            status_owner = resp_owner.status_code if resp_owner else None
            try:
                body_owner = resp_owner.json() if resp_owner and resp_owner.status_code == 200 else None
            except Exception:
                body_owner = None

            evidence["results"]["owner"] = {
                "status": status_owner, 
                "body": _format_response_body(body_owner)
            }

            # anonymous (no auth)
            try:
                resp_anon = send_request("GET", path, headers={})
            except Exception as e:
                logger.debug("IDOR anon request error for %s: %s", path, e)
                resp_anon = None
            status_anon = resp_anon.status_code if resp_anon else None
            try:
                body_anon = resp_anon.json() if resp_anon and resp_anon.status_code == 200 else None
            except Exception:
                body_anon = None
            evidence["results"]["anon"] = {
                "status": status_anon, 
                "body": _format_response_body(body_anon)
            }

            # analyze results
            # Case: attacker or anon gets 200 while owner had 200 => possible IDOR
            if status_att == 200 and owner_body and body_att:
                try:
                    diff = DeepDiff(owner_body, body_att, ignore_order=True)
                    
                    # Check if responses are identical
                    if diff == {}:
                        # ADDITIONAL CHECK: Is this a user-specific resource?
                        # Look for indicators that this is private data
                        is_user_specific = _is_user_specific_data(body_att, owner_id, test_id)
                        
                        # Only report IDOR if:
                        # 1. Data is identical AND
                        # 2. Contains user-specific indicators (userId, email, private info)
                        if is_user_specific:
                            # Phân tích chi tiết dữ liệu bị lộ
                            leaked_fields = []
                            if isinstance(body_att, dict):
                                for field in USER_SPECIFIC_FIELDS + SENSITIVE_FIELDS:
                                    if field.lower() in str(body_att).lower():
                                        leaked_fields.append(field)
                            
                            leaked_fields_str = ", ".join(leaked_fields[:5]) if leaked_fields else "userId, email, etc."
                            findings.append({
                                "vulnerability": f"IDOR - Insecure Direct Object Reference",
                                "type": "IDOR",
                                "severity": "HIGH",
                                "endpoint": path_template,
                                "method": "GET",
                                "role": f"User {owner_id} (attacker)",
                                "expected": f"User {owner_id} KHÔNG NÊN xem được data của user {tv} (HTTP 403)",
                                "actual": f"User {owner_id} ĐÃ xem THÀNH CÔNG data của user {tv} (HTTP 200)",
                                "evidence": f"Request: GET {path_template.replace('{id}', str(tv))} với token của user {owner_id}\n"\
                                          f"Response: HTTP 200\n"\
                                          f"Leaked sensitive fields: {leaked_fields_str}\n"\
                                          f"Victim user ID: {tv}",
                                "description": f"LỖ HỔNG IDOR: User {owner_id} có thể truy cập dữ liệu riêng tư của user {tv} bằng cách thay đổi ID trong URL. "\
                                             f"API endpoint GET {path_template} không kiểm tra ownership, trả về HTTP 200 với dữ liệu nhạy cảm ({leaked_fields_str}). "\
                                             f"Attacker có thể brute-force IDs từ 1..N để thu thập toàn bộ dữ liệu người dùng trong hệ thống.",
                                "remediation": f"KHẨN CẤP: Thêm authorization check trong GET {path_template}:\n"\
                                             f"1. Lấy current user ID từ JWT token\n"\
                                             f"2. Lấy owner ID của resource từ database\n"\
                                             f"3. So sánh: if (currentUserId != resource.getOwnerId() && !isAdmin()) {{ return 403; }}\n"\
                                             f"4. Chỉ trả về data nếu user là owner hoặc admin\n"\
                                             f"5. Log failed access attempts để detect attacks",
                                "analysis": {
                                    "owner_id": owner_id,
                                    "accessed_id": tv,
                                    "data_identical": True,
                                    "is_user_specific": True,
                                    "leaked_sensitive_fields": leaked_fields[:5],
                                    "vulnerability": "Attacker có thể truy cập tài nguyên của user khác mà không có quyền"
                                }
                            })
                            logger.warning(f"🔴 IDOR: Attacker truy cập được dữ liệu riêng tư ID {tv}")
                            # once flagged for this variant, move to next id
                            break
                        else:
                            # Likely a public resource, skip
                            logger.debug(f"Bỏ qua: ID {tv} có vẻ là public resource (không có user-specific data)")
                    else:
                        # Responses differ, but attacker still got 200
                        # This could indicate partial access or filtered data
                        # Check if attacker got any sensitive data
                        if _contains_sensitive_fields(body_att):
                            sensitive_found = []
                            if isinstance(body_att, dict):
                                for field in SENSITIVE_FIELDS:
                                    if field.lower() in str(body_att).lower():
                                        sensitive_found.append(field)
                            
                            sensitive_str = ", ".join(sensitive_found[:5]) if sensitive_found else "password, token, etc."
                            findings.append({
                                "vulnerability": f"IDOR - Sensitive Data Leakage",
                                "type": "IDOR",
                                "severity": "MEDIUM",
                                "endpoint": path_template,
                                "method": "GET",
                                "role": f"User {owner_id} (attacker)",
                                "expected": f"User {owner_id} KHÔNG NÊN xem được sensitive data của resource {tv}",
                                "actual": f"User {owner_id} nhận được data chứa sensitive fields: {sensitive_str}",
                                "evidence": f"Request: GET {path_template.replace('{id}', str(tv))} với token của user {owner_id}\n"\
                                          f"Response: HTTP 200 với sensitive data\n"\
                                          f"Sensitive fields leaked: {sensitive_str}\n"\
                                          f"Resource ID: {tv}",
                                "description": f"IDOR với Sensitive Data Leakage: User {owner_id} truy cập resource {tv} và nhận được dữ liệu nhạy cảm ({sensitive_str}). "\
                                             f"Mặc dù response khác với owner response, nhưng vẫn chứa sensitive information không nên public.",
                                "remediation": f"1. Thêm authorization check cho GET {path_template}\n"\
                                             f"2. Filter sensitive fields ({sensitive_str}) trước khi return response\n"\
                                             f"3. Chỉ trả về public fields cho unauthorized users",
                                "analysis": {
                                    "owner_id": owner_id,
                                    "accessed_id": tv,
                                    "data_identical": False,
                                    "sensitive_fields_found": sensitive_found[:5],
                                    "vulnerability": "Dữ liệu nhạy cảm bị lộ dù response khác nhau"
                                }
                            })
                            break
                except Exception as e:
                    logger.debug(f"Lỗi phân tích IDOR: {e}")
                    pass

            # Case: attacker gets 200 while owner did not have 200 => suspicious (may indicate broken ACL)
            if status_att == 200 and status_owner not in (200, None):
                findings.append({
                    "type": "IDOR",
                    "severity": "HIGH",
                    "endpoint": f"GET {path_template}",
                    "evidence": evidence,
                    "details": f"Attacker lấy được HTTP 200 cho ID {tv} trong khi owner bị từ chối ({status_owner}).",
                    "analysis": {
                        "owner_id": owner_id,
                        "accessed_id": tv,
                        "owner_status": status_owner,
                        "attacker_status": status_att,
                        "vulnerability": "ACL bị bypass - attacker truy cập thành công khi owner bị từ chối"
                    }
                })
                logger.warning(f"🔴 IDOR: Attacker 200 OK nhưng owner {status_owner} cho ID {tv}")
                break

            # Case: 500 or unexpected statuses
            if status_att and status_att >= 500:
                findings.append({
                    "type": "IDOR_ERROR",
                    "severity": "LOW",
                    "endpoint": f"GET {path_template}",
                    "evidence": evidence,
                    "details": f"Server trả về lỗi {status_att} khi test với ID {tv}",
                    "analysis": {
                        "accessed_id": tv,
                        "status_code": status_att,
                        "vulnerability": "Server error có thể tiết lộ thông tin hoặc có bug xử lý"
                    }
                })
                break

            time.sleep(RATE_LIMIT_SLEEP)

    return findings

