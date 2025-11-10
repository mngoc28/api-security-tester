import os
import sys
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

import json
from jinja2 import Environment, FileSystemLoader
from config import settings
from config.endpoints import ENDPOINTS
from config.safe_mode import is_safe_to_test
from config.permissions import is_public_endpoint
from core.utils import logger, save_json, save_html
from core.http_client import send_request
from core.token_utils import extract_token_from_json, looks_like_jwt, tamper_jwt_change_role
from core.discovery import discover_endpoints
from core.checks import baseline_auth_check
from core.idor import check_idor
from core.privilege_ext import check_token_tamper
from core.mass_assignment import check_mass_assignment
from core.openapi_parser import load_openapi_spec, extract_endpoints_from_openapi, get_path_variants, generate_sample_request_body
from core.auth_tests import comprehensive_auth_test, test_token_manipulation, test_vertical_privilege_escalation
from core.report import generate_html_report
from core.report_generator import generate_two_page_reports
from core.advanced_authz import comprehensive_authorization_test
from core.hr_tests import comprehensive_hr_authorization_test
from dotenv import load_dotenv

load_dotenv()



def try_login(username, password):
    candidate_paths = ["/login", "/auth/login", "/api/login", "/api/v1/login", "/v1/login", "/api/v1/auth/login"]
    for p in candidate_paths:
        try:
            r = send_request("POST", p, json_body={"username": username, "password": password})
        except Exception:
            continue
        try:
            j = r.json()
        except Exception:
            continue
        token = extract_token_from_json(j)
        if token:
            logger.info(f"Đã lấy token từ {p}")
            return token
    # fallback: try numeric password if password is digits
    try:
        if isinstance(password, str) and password.isdigit():
            for p in candidate_paths:
                try:
                    r = send_request("POST", p, json_body={"username": username, "password": int(password)})
                except Exception:
                    continue
                try:
                    j = r.json()
                except Exception:
                    continue
                token = extract_token_from_json(j)
                if token:
                    logger.info(f"Đã lấy token từ {p} (mật khẩu số)")
                    return token
    except Exception:
        pass
    return None

def render_report(baseline, findings):
    env = Environment(loader=FileSystemLoader("templates"))
    tpl = env.get_template("report_template.html")
    return tpl.render(base_url=settings.BASE_URL, baseline=baseline, findings=findings)

def auto_login(user):
    """
    Use settings.LOGIN_FLOW if present; supports:
      - endpoint (relative or absolute)
      - method (default POST)
      - body_template (dict)
      - token_path (list)
      - content_type: "json" or "form"
    """
    try:
        logger.info(f"Đang thử đăng nhập cho user {user['email']}")
        lf = getattr(settings, "LOGIN_FLOW", None) or {}
        endpoint = lf.get("endpoint", "/login")
        method = lf.get("method", "POST").upper()
        body_template = lf.get("body_template", {"username": "", "password": ""}).copy()
        token_paths = lf.get("token_path", ["access_token", "token", "jwt"])

        # fill template
        body = body_template.copy()
        # Always populate username and password from user object
        body["username"] = user.get("email")
        body["password"] = user.get("password")
        
        logger.info(f"Login payload: username={body['username']}, password={'*' * len(str(body['password']))}")

        content_type = lf.get("content_type", "json")

        # build headers
        headers = lf.get("headers", {}).copy()
        if content_type == "json":
            headers.setdefault("Content-Type", "application/json")
            resp = send_request(method, endpoint, headers=headers, json_body=body)
        else:
            # default to json
            headers.setdefault("Content-Type", "application/json")
            resp = send_request(method, endpoint, headers=headers, json_body=body)

        if resp is None:
            logger.warning(f"Request failed for {user['email']}")
            return None
        try:
            j = resp.json()
            logger.info(f"Response status: {resp.status_code}, keys: {list(j.keys()) if isinstance(j, dict) else 'not dict'}")
            if isinstance(j, dict) and 'message' in j:
                logger.info(f"Response message: {j.get('message', '')}")
        except Exception:
            # some APIs return token in plain text or header
            # try Authorization header
            authh = resp.headers.get("Authorization") or resp.headers.get("authorization")
            if authh:
                token = authh.split()[-1]
                return token
            logger.warning(f"Failed to parse JSON response for {user['email']}")
            return None

        # try to extract token from response json using configured token_paths
        token = None
        for k in token_paths:
            # support dot notation: "data.token"
            if "." in k:
                cur = j
                for seg in k.split("."):
                    if isinstance(cur, dict) and seg in cur:
                        cur = cur[seg]
                    else:
                        cur = None
                        break
                if cur:
                    token = cur
                    break
            else:
                if k in j and j[k]:
                    token = j[k]
                    break

        # also try common locations
        if not token and isinstance(j, dict):
            # Try root level tokens first
            for t in ("access_token", "token", "jwt", "accessToken"):
                if t in j and j[t]:
                    token = j[t]
                    logger.info(f"Tìm thấy token ở root level {t}")
                    break

            # Then try data.token pattern
            if not token and "data" in j and isinstance(j["data"], dict):
                for t in ("token", "access_token", "jwt", "accessToken"):
                    if t in j["data"]:
                        token = j["data"][t]
                        logger.info(f"Tìm thấy token ở data.{t}")
                        break

        if token:
            logger.info(f"✓ Đã lấy token cho {user['email']}: {token[:30]}...")
            return token
        else:
            logger.warning(f"Không tìm thấy token trong response cho {user['email']}")
            return None
    except Exception as e:
        logger.error(f"Lỗi khi đăng nhập cho {user['email']}: {e}")
        return None

def test_multiple_payloads(method, path, base_payload, token=None):
    """Test endpoint with multiple payload variations"""
    # Extract resource ID from path for safe mode check
    import re
    resource_id = None
    match = re.search(r'/(\d+)(?:/|$)', path)
    if match:
        resource_id = match.group(1)
    
    # Safe mode check - prevent operations on protected resources
    if not is_safe_to_test(method, path, resource_id):
        logger.info(f"⚠️ Skipping protected resource in payload test: {method} {path} (ID: {resource_id})")
        return [{
            "skipped": True,
            "reason": f"Protected resource (ID: {resource_id}) - safe mode enabled",
            "endpoint": f"{method} {path}",
            "payload": "N/A - Skipped by safe mode"
        }]
    
    payloads = [base_payload]
    results = []
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    for payload in payloads:
        try:
            resp = send_request(method, path, headers=headers, json_body=payload)
            results.append({
                "payload": payload,
                "status": resp.status_code,
                "body": resp.text[:500]
            })
        except Exception as e:
            results.append({
                "payload": payload,
                "error": str(e)
            })
    return results

def main():
    logger.info("="*60)
    logger.info("Khởi động Công cụ Kiểm tra Bảo mật API Nâng cao")
    logger.info("="*60)
    logger.info(f"Mục tiêu: {settings.BASE_URL}")
    
    # Check if API server is reachable
    try:
        logger.info("Đang kiểm tra kết nối máy chủ API...")
        test_resp = send_request("GET", "/", timeout=5)
        logger.info(f"✓ Máy chủ API có thể truy cập (trạng thái: {test_resp.status_code})")
    except Exception as e:
        logger.error("="*60)
        logger.error("⚠️  KHÔNG THỂ KẾT NỐI ĐẾN MÁY CHỦ API!")
        logger.error("="*60)
        logger.error(f"URL mục tiêu: {settings.BASE_URL}")
        logger.error(f"Lỗi: {str(e)}")
        logger.error("\n📋 Khắc phục sự cố:")
        logger.error("  1. Đảm bảo máy chủ API đang chạy")
        logger.error("  2. Kiểm tra BASE_URL trong config/settings.py có đúng không")
        logger.error("  3. Xác minh cài đặt tường lửa/mạng")
        logger.error("  4. Thử nghiệm thủ công: curl " + settings.BASE_URL)
        logger.error("="*60)
        return
    
    # Try to load OpenAPI spec if available
    openapi_spec_path = getattr(settings, "OPENAPI_SPEC_PATH", "specs/openapi.yaml")
    openapi_endpoints = []
    
    if os.path.exists(openapi_spec_path):
        logger.info(f"Đang tải OpenAPI spec từ: {openapi_spec_path}")
        spec = load_openapi_spec(openapi_spec_path)
        if spec:
            openapi_endpoints = extract_endpoints_from_openapi(spec)
            logger.info(f"Đã trích xuất {len(openapi_endpoints)} endpoints từ OpenAPI spec")
    else:
        logger.warning(f"Không tìm thấy OpenAPI spec tại {openapi_spec_path}, sử dụng ENDPOINTS thủ công")
    
    # Login and get tokens for different roles
    logger.info("\n" + "="*60)
    logger.info("Đang thử đăng nhập với người dùng test...")
    logger.info("="*60)
    
    tokens = {}
    for user in getattr(settings, "TEST_USERS", []):
        token = auto_login(user)
        if token:
            tokens[user["role"]] = token
            logger.info(f"✓ Đã lấy token cho vai trò '{user['role']}': {token[:30]}...")
        else:
            logger.warning(f"✗ Could not obtain token for role '{user['role']}'")

    # fallback: dùng AUTH_TOKEN nếu không login được
    if not tokens and getattr(settings, "AUTH_TOKEN", None):
        tokens["default"] = settings.AUTH_TOKEN
        logger.info("Using AUTH_TOKEN from env")

    # Combine OpenAPI endpoints with manual ENDPOINTS
    if openapi_endpoints:
        # Use OpenAPI endpoints as primary source
        endpoints = []
        for oapi_ep in openapi_endpoints:
            endpoints.append({
                "method": oapi_ep["method"],
                "path": oapi_ep["path"],
                "requires_auth": oapi_ep["requires_auth"],
                "openapi_info": oapi_ep
            })
    else:
        # Fallback to manual discovery
        endpoints = discover_endpoints(ENDPOINTS, settings.BASE_URL)
    
    baseline_results = []
    findings = []

    logger.info("="*60)
    logger.info("Phase 1: Baseline Authentication Tests")
    logger.info("="*60)
    
    # Get tokens for testing
    token_user = tokens.get("user") or tokens.get("default")
    token_admin = tokens.get("admin")
    
    # Baseline checks with enhanced auth testing
    for e in endpoints:
        method = e["method"].upper()
        path = e["path"]
        if not path.startswith("/"):
            path = "/" + path
        
        # Generate path variants for paths with parameters
        if "{" in path:
            path_variants = get_path_variants(path, settings.SAMPLE_IDS)
        else:
            path_variants = [path]
        
        for path_expanded in path_variants[:1]:  # Test first variant only for baseline
            logger.info(f"Testing {method} {path_expanded}")
            
            # Xác định endpoint public (login/register/refresh)
            public_keywords = ["login", "register", "refresh"]
            is_public = any(k in path.lower() for k in public_keywords)
            token = None if is_public else token_user
            
            # Run baseline check
            res = baseline_auth_check(method, path_expanded, token=token)
            baseline_results.append(res)
            
            # Run comprehensive auth tests (new!)
            if not is_public and method in ["GET", "POST", "PUT", "DELETE"]:
                auth_findings = comprehensive_auth_test(
                    path_expanded, 
                    method, 
                    owner_token=token_user,
                    attacker_token=token_admin,
                    body={"test": "value"} if method in ["POST", "PUT"] else None
                )
                if auth_findings:
                    findings.extend(auth_findings)
                    logger.warning(f"Found {len(auth_findings)} auth issues in {method} {path_expanded}")

    logger.info("="*60)
    logger.info("Phase 2: Multi-Payload Testing")
    logger.info("="*60)
    
    # Chạy kiểm thử payload cho các endpoint POST/PUT/DELETE
    for e in endpoints:
        method = e["method"].upper()
        if method in ("POST", "PUT", "DELETE"):
            path = e["path"]
            if not path.startswith("/"):
                path = "/" + path
            path_expanded = path.replace("{id}", settings.SAMPLE_IDS[0] if settings.SAMPLE_IDS else "1")
            
            # Generate smarter payload based on OpenAPI spec if available
            base_payload = {"test": "value"}
            if e.get("openapi_info") and e["openapi_info"].get("request_body"):
                base_payload = generate_sample_request_body(e["openapi_info"]["request_body"])
                logger.info(f"Generated sample payload from OpenAPI: {base_payload}")
            elif "register" in path:
                base_payload = {
                    "name": "Test User",
                    "username": "admin@gmail.com",
                    "password": "123456",
                    "confirm_password": "123456",
                    "phone": "0999999999",
                    "role": "user"
                }
            elif "login" in path:
                base_payload = {
                    "username": "admin@gmail.com",
                    "password": "123456"
                }
            
            # Xác định endpoint public
            public_keywords = ["login", "register", "refresh"]
            is_public = any(k in path.lower() for k in public_keywords)
            token = None if is_public else token_user
            
            payload_results = test_multiple_payloads(method, path_expanded, base_payload, token=token)
            for pr in payload_results:
                findings.append({
                    "type": "MULTI_PAYLOAD_TEST",
                    "endpoint": f"{method} {path_expanded}",
                    "details": f"Tested with payload: {pr['payload']}",
                    "evidence": pr
                })

    logger.info("="*60)
    logger.info("Phase 3: IDOR Testing")
    logger.info("="*60)
    
    # IDOR checks
    attacker_token = None
    if tokens:
        if tokens.get("admin") and tokens.get("user") and tokens.get("admin") != tokens.get("user"):
            attacker_token = tokens.get("admin")
        else:
            for r, tkn in tokens.items():
                if tkn != token_user:
                    attacker_token = tkn
                    break

    for e in endpoints:
        if "{id}" in e["path"] and e["method"].upper() in ("GET", "HEAD"):
            logger.info(f"Running IDOR check on {e['path']}")
            idor_findings = check_idor(e["path"], token_user, attacker_token, settings.SAMPLE_IDS)
            if idor_findings:
                findings.extend(idor_findings)
                logger.warning(f"Found {len(idor_findings)} IDOR issues in {e['path']}")

    logger.info("="*60)
    logger.info("Phase 4: Vertical Privilege Escalation Testing")
    logger.info("="*60)
    
    # Vertical privilege escalation: user token trying to access admin endpoints
    if token_user:
        # Identify potential admin endpoints from all discovered endpoints
        admin_keywords = ["admin", "management", "system", "config", "users", "roles", "permissions"]
        admin_endpoints = []
        
        for e in endpoints:
            path = e["path"].lower()
            if any(keyword in path for keyword in admin_keywords):
                admin_endpoints.append(e["path"])
        
        # Add some common admin endpoints that might not be in the spec
        common_admin_paths = ["/api/v1/admin", "/api/v1/management", "/api/v1/system"]
        for path in common_admin_paths:
            if not any(path in e["path"] for e in endpoints):
                admin_endpoints.append(path)
        
        logger.info(f"Found {len(admin_endpoints)} potential admin endpoints for vertical privilege escalation testing")
        
        for admin_path in admin_endpoints[:10]:  # Limit to 10 endpoints to avoid too many requests
            if not admin_path.startswith("/"):
                admin_path = "/" + admin_path
            
            logger.info(f"Testing vertical privilege escalation on {admin_path}")
            vert_result = test_vertical_privilege_escalation(token_user, admin_path, "GET")
            if vert_result and vert_result.get("issue"):
                findings.append(vert_result["issue"])
                logger.warning(f"Vertical privilege escalation detected: {admin_path}")
    
    logger.info("="*60)
    logger.info("Phase 5: Token Manipulation Testing")
    logger.info("="*60)
    
    # Enhanced token manipulation tests
    if token_user and looks_like_jwt(token_user):
        logger.info("Running comprehensive JWT manipulation tests")
        
        # Test on a few key endpoints
        test_endpoints = [e for e in endpoints if e["method"].upper() == "GET" and "{id}" not in e["path"]][:3]
        
        for e in test_endpoints:
            path = e["path"]
            if not path.startswith("/"):
                path = "/" + path
            
            logger.info(f"Testing token manipulation on GET {path}")
            token_findings = test_token_manipulation(token_user, path, "GET")
            if token_findings:
                findings.extend(token_findings)
                logger.warning(f"Found {len(token_findings)} token manipulation issues")

    logger.info("="*60)
    logger.info("Phase 6: Advanced Authorization Testing")
    logger.info("="*60)
    
    # Comprehensive authorization testing
    if tokens:
        logger.info("Running comprehensive authorization tests...")
        authz_findings = comprehensive_authorization_test(
            endpoints=endpoints,
            tokens=tokens,
            resource_ids=settings.SAMPLE_IDS
        )
        if authz_findings:
            findings.extend(authz_findings)
            logger.warning(f"Found {len(authz_findings)} authorization issues")
    
    logger.info("="*60)
    logger.info("Phase 7: HR-Specific Authorization Testing (FOCUS)")
    logger.info("="*60)
    
    # Kiểm tra đặc biệt cho HR - ĐÂY LÀ TRỌNG TÂM
    if tokens.get("hr") and tokens.get("user"):
        logger.info("Chạy kiểm tra chuyên sâu cho HR role...")
        hr_findings = comprehensive_hr_authorization_test(
            hr_token=tokens["hr"],
            user_token=tokens["user"],
            admin_token=tokens.get("admin")
        )
        if hr_findings:
            findings.extend(hr_findings)
            logger.warning(f"Found {len(hr_findings)} HR-specific authorization issues")
    else:
        logger.warning("Không có đủ token để test HR (cần hr_token và user_token)")
    
    logger.info("="*60)
    logger.info("Phase 8: Mass Assignment Testing")
    logger.info("="*60)
    
    # mass assignment (only if allowed)
    if settings.ALLOW_WRITE_TESTS and token_user:
        ma = check_mass_assignment("/user/profile", token_user, safe_update={"name":"api-tester-test","role":"admin"})
        if ma:
            findings.append({
                "type":"MASS_ASSIGNMENT", 
                "endpoint":"/user/profile", 
                "details":"Mass assignment vulnerability detected",
                "evidence":ma
            })

    logger.info("="*60)
    logger.info("Phase 9: Generating Reports")
    logger.info("="*60)
    
    # Filter out skipped tests before saving (safe mode protections are not vulnerabilities)
    real_findings = []
    for f in findings:
        evidence = f.get("evidence", {})
        # Evidence can be string or dict - only filter if it's dict with skipped flag
        if isinstance(evidence, dict) and evidence.get("skipped", False):
            continue  # Skip this finding
        real_findings.append(f)
    
    # Save JSON + HTML with enhanced report
    out = {"base_url": settings.BASE_URL, "baseline": baseline_results, "findings": real_findings}
    json_path = save_json(out, name_prefix="report")
    
    # Generate two-page HTML reports
    reports_html_dir = os.path.join(settings.REPORTS_DIR, "html")
    os.makedirs(reports_html_dir, exist_ok=True)
    
    overview_path, detail_path = generate_two_page_reports(
        baseline_results, 
        real_findings,  # Use filtered findings
        settings.BASE_URL, 
        reports_html_dir
    )
    
    # Also generate old format for compatibility
    html_path = os.path.join(reports_html_dir, f"report_{json_path.split('_')[1].split('.')[0]}.html")
    generate_html_report(baseline_results, real_findings, settings.BASE_URL, html_path)
    
    logger.info("="*60)
    logger.info(f"✓ Scan Complete!")
    logger.info(f"  JSON Report: {json_path}")
    logger.info(f"  HTML Overview: {overview_path}")
    logger.info(f"  HTML Detail: {detail_path}")
    logger.info(f"  HTML Classic: {html_path}")
    logger.info(f"  Total Findings: {len(real_findings)}")
    logger.info("="*60)

if __name__ == "__main__":
    main()
