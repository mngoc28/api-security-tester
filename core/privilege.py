from core.token_utils import tamper_jwt_change_role
from core.http_client import send_request
from core.utils import logger
from typing import Optional, Dict, Any

def check_token_tamper(endpoint: str, original_token: str, try_role="admin") -> Optional[Dict[str,Any]]:
    tampered = tamper_jwt_change_role(original_token, try_role)
    if not tampered:
        return None
    try:
        resp = send_request("GET", endpoint, headers={"Authorization": f"Bearer {tampered}"})
        if resp.status_code in (200,201):
            return {
                "type": "PRIV_ESCALATION",
                "endpoint": endpoint,
                "tampered_token_snippet": tampered[:80]+"...",
                "status": resp.status_code,
                "body": resp.json() if resp.headers.get("content-type","").startswith("application/json") else resp.text[:200]
            }
    except Exception:
        return None
    return None
