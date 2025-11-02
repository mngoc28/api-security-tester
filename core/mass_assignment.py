from core.http_client import send_request
from core.utils import logger

def check_mass_assignment(path: str, token: str, safe_update: dict = None):
    """
    Send update payload with extra field like role=admin and observe response.
    This function is destructive by nature; only run if ALLOW_WRITE_TESTS=True.
    """
    payload = safe_update or {"name":"tester", "role":"admin"}
    try:
        resp = send_request("PUT", path, headers={"Authorization": f"Bearer {token}"}, json_body=payload)
        return {"path": path, "status": resp.status_code, "response": resp.text[:500]}
    except Exception as e:
        logger.debug("Mass assignment error: %s", e)
        return None
