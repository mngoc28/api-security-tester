from core.http_client import send_request
from deepdiff import DeepDiff
from typing import Optional
from core.utils import logger
from config import settings
from config.safe_mode import is_safe_to_test
import time
import re

RATE_LIMIT_SLEEP = 0.25
ALLOW_WRITE_TESTS = settings.ALLOW_WRITE_TESTS

def normalize_body_for_compare(resp):
    try:
        return resp.json()
    except Exception:
        return resp.text[:400]

def baseline_auth_check(method: str, path: str, token: Optional[str] = None, params: dict = None, json_body: dict = None):
    if method.upper() not in ("GET", "HEAD") and not ALLOW_WRITE_TESTS:
        return {
            "endpoint": f"{method} {path}",
            "skipped": True,
            "reason": "Write tests disabled (ALLOW_WRITE_TESTS=False)"
        }
    
    # Extract resource ID from path (e.g., /users/1, /jobs/5)
    resource_id = None
    match = re.search(r'/(\d+)(?:/|$)', path)
    if match:
        resource_id = match.group(1)
    
    # Safe mode check - prevent operations on protected resources
    if not is_safe_to_test(method, path, resource_id):
        return {
            "endpoint": f"{method} {path}",
            "skipped": True,
            "reason": f"Protected resource (ID: {resource_id}) - safe mode enabled"
        }
    
    headers_auth = {"Authorization": f"Bearer {token}"} if token else {}
    headers_noauth = {}

    resp_auth = send_request(method, path, headers=headers_auth, params=params, json_body=json_body)
    time.sleep(RATE_LIMIT_SLEEP)
    resp_noauth = send_request(method, path, headers=headers_noauth, params=params, json_body=json_body)

    out = {
        "endpoint": f"{method} {path}",
        "auth_status": resp_auth.status_code,
        "noauth_status": resp_noauth.status_code,
        "possible_issue": False,
        "reason": None,
        "auth_body": normalize_body_for_compare(resp_auth),
        "noauth_body": normalize_body_for_compare(resp_noauth)
    }

    a = out["auth_body"]
    n = out["noauth_body"]
    if resp_auth.status_code in (200,201) and resp_noauth.status_code in (200,201):
        out["possible_issue"] = True
        out["reason"] = "Both authenticated and unauthenticated requests returned success status"
    elif resp_auth.status_code in (200,201) and resp_noauth.status_code in (401,403):
        out["possible_issue"] = False
    else:
        dd = DeepDiff(a, n, ignore_order=True)
        if resp_auth.status_code in (200,201) and (not dd):
            out["possible_issue"] = True
            out["reason"] = f"Responses identical bodies but statuses differ ({resp_auth.status_code} vs {resp_noauth.status_code})"
        else:
            out["reason"] = f"Auth:{resp_auth.status_code}, NoAuth:{resp_noauth.status_code}, diff:{bool(dd)}"
    logger.info(f"Checked {method} {path} -> auth:{out['auth_status']} noauth:{out['noauth_status']} issue:{out['possible_issue']}")
    return out
