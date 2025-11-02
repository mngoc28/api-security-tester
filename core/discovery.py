from typing import Optional, Dict, Any, List
from .http_client import send_request
import json

OPENAPI_CANDIDATES = ["/openapi.json", "/swagger.json", "/api-docs", "/docs.json", "/v3/api-docs"]

def try_fetch_openapi() -> Optional[Dict[str, Any]]:
	for c in OPENAPI_CANDIDATES:
		try:
			r = send_request("GET", c)
			if r.status_code == 200:
				try:
					j = r.json()
					print(f"[+] Found OpenAPI at {c}")
					return j
				except Exception:
					continue
		except Exception:
			continue
	return None

def endpoints_from_openapi(spec: Dict[str, Any]) -> List[Dict[str,str]]:
	out = []
	paths = spec.get("paths", {})
	for p, methods in paths.items():
		for m in methods.keys():
			out.append({"method": m.upper(), "path": p})
	return out

def discover_endpoints(heuristic_list: List[Dict[str,str]]) -> List[Dict[str,str]]:
	spec = try_fetch_openapi()
	if spec:
		try:
			eps = endpoints_from_openapi(spec)
			if eps:
				return eps
		except Exception:
			pass
	print("[!] OpenAPI not found  using heuristic endpoint list.")
	return heuristic_list