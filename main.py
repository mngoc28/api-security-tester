import os
import sys
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))
import json
from jinja2 import Environment, FileSystemLoader
from config import settings
from core.utils import logger, save_json, save_html
from core.http_client import send_request
from core.token_utils import extract_token_from_json, looks_like_jwt, tamper_jwt_change_role
from core.discovery import discover_endpoints
from core.checks import baseline_auth_check
from core.idor import check_idor
from core.privilege import check_token_tamper
from core.mass_assignment import check_mass_assignment
from dotenv import load_dotenv

load_dotenv()

HEURISTIC_ENDPOINTS = [
    {"method":"GET","path":"/user/profile"},
    {"method":"GET","path":"/user/profile/{id}"},
    {"method":"PUT","path":"/user/profile"},
    {"method":"DELETE","path":"/user/profile"},
    {"method":"PUT","path":"/user/profile/change-password"},
    {"method":"POST","path":"/login"},
    {"method":"POST","path":"/register"},
]

def try_login(email, password):
    candidate_paths = ["/login", "/auth/login", "/api/login", "/api/v1/login", "/v1/login"]
    for p in candidate_paths:
        try:
            r = send_request("POST", p, json_body={"email": email, "password": password})
        except Exception:
            continue
        try:
            j = r.json()
        except Exception:
            continue
        token = extract_token_from_json(j)
        if token:
            logger.info(f"Obtained token from {p}")
            return token
    return None

def render_report(baseline, findings):
    env = Environment(loader=FileSystemLoader("templates"))
    tpl = env.get_template("report_template.html")
    return tpl.render(base_url=settings.BASE_URL, baseline=baseline, findings=findings)

def auto_login(user):
    login_body = settings.LOGIN_FLOW["body_template"].copy()
    login_body["email"] = user["email"]
    login_body["password"] = user["password"]
    resp = send_request("POST", settings.LOGIN_FLOW["endpoint"], json_body=login_body)
    try:
        j = resp.json()
    except Exception:
        return None
    for k in settings.LOGIN_FLOW["token_path"]:
        token = j.get(k)
        if token:
            return token
    return None

def main():
    logger.info("Starting API Security Tester")
    tokens = {}
    for user in getattr(settings, "TEST_USERS", []):
        token = auto_login(user)
        if token:
            tokens[user["role"]] = token
            logger.info(f"Obtained token for role {user['role']}: {token[:30]}...")
        else:
            logger.warning(f"Could not obtain token for role {user['role']}")

    # fallback: dùng AUTH_TOKEN nếu không login được
    if not tokens and getattr(settings, "AUTH_TOKEN", None):
        tokens["default"] = settings.AUTH_TOKEN
        logger.info("Using AUTH_TOKEN from env")

    endpoints = discover_endpoints(HEURISTIC_ENDPOINTS)
    baseline_results = []
    findings = []

    # baseline checks (dùng token của user nếu có)
    token_user = tokens.get("user") or tokens.get("default")
    for e in endpoints:
        method = e["method"].upper()
        path = e["path"]
        if not path.startswith("/"):
            path = "/" + path
        path_expanded = path.replace("{id}", settings.SAMPLE_IDS[0] if settings.SAMPLE_IDS else "1")
        logger.info("Testing %s %s", method, path_expanded)
        res = baseline_auth_check(method, path_expanded, token=token_user)
        baseline_results.append(res)

    # kiểm thử nhiều payload cho POST/PUT/DELETE
    def test_multiple_payloads(method, path, base_payload, token=None):
        payloads = [
            {},  # thiếu toàn bộ trường
            {**base_payload, "extra_field": "test"},  # dư thừa trường
        ]
        # Thiếu từng trường một
        for key in base_payload:
            p = base_payload.copy()
            del p[key]
            payloads.append(p)
        # Trường sai kiểu
        for key in base_payload:
            p = base_payload.copy()
            p[key] = 123456 if isinstance(base_payload[key], str) else "wrong_type"
            payloads.append(p)

        results = []
        headers = {"Authorization": f"Bearer {token}"} if token else {}
        for idx, payload in enumerate(payloads):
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

    # Chạy kiểm thử payload cho các endpoint POST/PUT/DELETE
    for e in endpoints:
        method = e["method"].upper()
        if method in ("POST", "PUT", "DELETE"):
            path = e["path"]
            if not path.startswith("/"):
                path = "/" + path
            path_expanded = path.replace("{id}", settings.SAMPLE_IDS[0] if settings.SAMPLE_IDS else "1")
            # payload mẫu, có thể chỉnh sửa cho từng endpoint
            base_payload = {"email": "test@example.com", "password": "123456"} if "login" in path or "register" in path else {"test": "value"}
            payload_results = test_multiple_payloads(method, path_expanded, base_payload, token=token)
            for pr in payload_results:
                findings.append({
                    "type": "MULTI_PAYLOAD_TEST",
                    "endpoint": f"{method} {path_expanded}",
                    "payload": pr["payload"],
                    "status": pr.get("status"),
                    "body": pr.get("body"),
                    "error": pr.get("error"),
                    "evidence": pr  # luôn có evidence để tránh lỗi Jinja2
                })

    # idor checks
    for e in endpoints:
        if "{id}" in e["path"] and e["method"].upper() in ("GET","HEAD"):
            logger.info("Running IDOR on %s", e["path"])
            idor_findings = check_idor(e["path"], token, settings.SAMPLE_IDS)
            if idor_findings:
                findings.extend(idor_findings)

    # privilege tamper (optional)
    if settings.ALLOW_TOKEN_TAMPER and token:
        for e in endpoints:
            if e["method"].upper() in ("GET","HEAD"):
                path = e["path"].replace("{id}", settings.SAMPLE_IDS[0] if settings.SAMPLE_IDS else "1")
                res = check_token_tamper(path, token, try_role="admin")
                if res:
                    findings.append(res)

    # csrf basic (non-destructive) - only test on known POST endpoints like /register or /send-mail-reset-password
    csrf_targets = ["/register", "/send-mail-reset-password"]
    for p in csrf_targets:
        try:
            cs = check_csrf_post(p, safe_payload={"test":"csrf"})
            if cs:
                findings.append({"type":"CSRF_CHECK", "endpoint":p, "evidence":cs})
        except Exception:
            pass

    # mass assignment (only if allowed)
    if settings.ALLOW_WRITE_TESTS and token:
        ma = check_mass_assignment("/user/profile", token, safe_update={"name":"api-tester-test","role":"admin"})
        if ma:
            findings.append({"type":"MASS_ASSIGNMENT", "endpoint":"/user/profile", "evidence":ma})

    # Save JSON + HTML
    out = {"base_url": settings.BASE_URL, "baseline": baseline_results, "findings": findings}
    json_path = save_json(out, name_prefix="report")
    html_content = render_report(baseline_results, findings)
    html_path = save_html(html_content, name_prefix="report")
    logger.info("Scan finished. JSON: %s HTML: %s", json_path, html_path)

if __name__ == "__main__":
    main()
