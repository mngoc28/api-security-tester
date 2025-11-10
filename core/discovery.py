from .http_client import send_request
from core.utils import logger
from typing import Optional, Dict, Any

OPENAPI_CANDIDATES = ["/openapi.json", "/swagger.json", "/api-docs", "/docs.json", "/v3/api-docs"]

def try_fetch_openapi(base_url: str) -> Optional[Dict[str, Any]]:
    """
    Try fetch OpenAPI specs using full base_url + candidate paths.
    Returns dict if found, otherwise None.
    """
    for c in OPENAPI_CANDIDATES:
        full = base_url.rstrip("/") + c if c.startswith("/") else base_url.rstrip("/") + "/" + c
        logger.debug("Trying OpenAPI candidate: %s", full)
        try:
            r = send_request("GET", full, absolute_url=True, timeout=5)
        except Exception as e:
            logger.debug("OpenAPI fetch failed for %s: %s", full, e)
            continue
        if r is None:
            continue
        if r.status_code == 200:
            try:
                j = r.json()
                logger.info("[+] Found OpenAPI at %s", full)
                return j
            except Exception as e:
                logger.debug("Found 200 but not JSON at %s: %s", full, e)
                continue
        else:
            logger.debug("OpenAPI candidate %s returned %s", full, r.status_code)
    return None


def endpoints_from_openapi(spec):
    out = []
    paths = spec.get("paths", {})
    for p, methods in paths.items():
        for m in methods.keys():
            out.append({"method": m.upper(), "path": p})
    return out

def discover_endpoints(heuristic_list, base_url):
    spec = try_fetch_openapi(base_url)
    if spec:
        try:
            eps = endpoints_from_openapi(spec)
            if eps:
                return eps
        except Exception as e:
            logger.debug("Error parsing OpenAPI spec: %s", e)
    logger.warning("[!] OpenAPI not found — using heuristic endpoint list.")
    return heuristic_list