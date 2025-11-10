from core.http_client import send_request
from core.utils import logger
from config import settings
from typing import Optional, Dict, Any, List
import time


def _build_payload_variants(base: Dict[str, Any]) -> List[Dict[str, Any]]:
    variants = [base]
    # try role as boolean flags
    if "role" in base:
        v = base.copy()
        v["isAdmin"] = True
        variants.append(v)
        v2 = base.copy()
        v2["role_id"] = 1
        variants.append(v2)
    # nested object attempt
    v3 = base.copy()
    v3.update({"profile": {"role": base.get("role", "admin")}})
    variants.append(v3)
    return variants


def check_mass_assignment(path: str, token: str, safe_update: dict = None, read_path: Optional[str] = None) -> Optional[Dict[str, Any]]:
    """Attempt mass-assignment checks by sending several payload variants and verifying changes by re-fetching resource.

    - path: update endpoint (PUT/PATCH)
    - token: auth token to use
    - safe_update: base payload to try (non-destructive defaults used if omitted)
    - read_path: optional endpoint to GET the resource for verification (if None, path is used with GET semantics)
    """
    if not getattr(settings, "ALLOW_WRITE_TESTS", False):
        logger.info("Skipping mass-assignment tests because ALLOW_WRITE_TESTS is False")
        return None

    payload_base = safe_update or {"name": "api-tester", "role": "admin"}
    variants = _build_payload_variants(payload_base)
    headers = {"Authorization": f"Bearer {token}"} if token else {}

    target_get = read_path or path

    # fetch before state
    before = None
    try:
        rb = send_request("GET", target_get, headers=headers)
        if rb is not None and rb.status_code == 200:
            try:
                before = rb.json()
            except Exception:
                before = rb.text[:500]
    except Exception as e:
        logger.debug("Mass-assignment pre-read error: %s", e)

    results = []
    for p in variants:
        try:
            # try both PUT and PATCH if server supports
            resp = send_request("PATCH", path, headers=headers, json_body=p)
            if resp is None:
                continue
            status = resp.status_code
            body_snippet = None
            try:
                body_snippet = resp.json()
            except Exception:
                body_snippet = resp.text[:500]

            # re-fetch to verify persistence (best-effort)
            time.sleep(0.25)
            try:
                rv = send_request("GET", target_get, headers=headers)
                after = None
                if rv is not None and rv.status_code == 200:
                    try:
                        after = rv.json()
                    except Exception:
                        after = rv.text[:500]
                else:
                    after = None
            except Exception:
                after = None

            results.append({"payload": p, "status": status, "response": body_snippet, "after": after})

            # if after contains evidence that role changed to admin -> flag
            if isinstance(after, dict):
                # look for common role keys
                for k in ("role", "isAdmin", "roles", "role_id"):
                    if k in after:
                        v = after[k]
                        if (k == "isAdmin" and v) or (k == "role" and str(v).lower() in ("admin", "superadmin")):
                            return {"path": path, "evidence": {"before": before, "after": after, "trial": p}}
        except Exception as e:
            logger.debug("Mass assignment error for %s: %s", path, e)
            results.append({"payload": p, "error": str(e)})

    return {"path": path, "results": results, "before": before}

