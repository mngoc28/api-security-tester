import time
import os
import httpx
from typing import Optional

from config import settings
from core.utils import logger

# Use settings.BASE_URL when available to keep behaviour consistent across the tool
BASE_URL = getattr(settings, "BASE_URL", os.getenv("BASE_URL", "http://127.0.0.1:8080/api/v1")).rstrip("/")
TIMEOUT = float(os.getenv("REQUEST_TIMEOUT", "10.0"))
MAX_RETRIES = int(os.getenv("MAX_RETRIES", "2"))

def build_url(path: str) -> str:
	# If a full URL is provided, return it unchanged
	if path.startswith("http://") or path.startswith("https://"):
		return path
	# If the path already starts with the BASE_URL, return as-is
	if path.startswith(BASE_URL):
		return path

	# If path already includes the base path component (e.g. "/api/v1/..."),
	# strip the duplicate base path before joining to avoid "/api/v1/api/v1/...".
	try:
		from urllib.parse import urlparse
		base_path = urlparse(BASE_URL).path.rstrip("/") or ""
	except Exception:
		base_path = ""

	if base_path and path.startswith(base_path):
		# remove the leading base_path from path
		path = path[len(base_path):]
	# Ensure leading slash
	if not path.startswith("/"):
		path = "/" + path
	return BASE_URL.rstrip("/") + path

def send_request(method: str, path: str, headers: dict = None, params: dict = None, json_body: dict = None, timeout: int = None) -> Optional[httpx.Response]:
	headers = headers or {}
	url = build_url(path)

	# Prepare safe headers for logging: mask Authorization value
	safe_headers = headers.copy()
	if "Authorization" in safe_headers:
		try:
			safe_headers["Authorization"] = safe_headers["Authorization"][:20] + "...[masked]"
		except Exception:
			safe_headers["Authorization"] = "[masked]"

	# Log the outgoing request for debugging
	try:
		logger.debug("HTTP REQUEST -> %s %s", method.upper(), url)
		logger.debug("Headers: %s", safe_headers)
		if json_body is not None:
			logger.debug("JSON Body: %s", json_body)
		if params:
			logger.debug("Query Params: %s", params)
	except Exception:
		# Logging should never break request flow
		pass

	for attempt in range(1, MAX_RETRIES + 1):
		try:
			request_timeout = timeout if timeout is not None else TIMEOUT
			with httpx.Client(timeout=request_timeout) as client:
				resp = client.request(method, url, headers=headers, params=params, json=json_body)

			# Log response summary (truncate body to avoid huge logs)
			try:
				body_txt = resp.text
			except Exception:
				body_txt = "<unreadable>"
			truncated = body_txt if len(body_txt) <= 2000 else body_txt[:2000] + "...[truncated]"
			logger.debug("HTTP RESPONSE <- %s %s | status=%s", method.upper(), url, resp.status_code)
			logger.debug("Response body: %s", truncated)

			return resp
		except Exception as e:
			logger.warning("Request attempt %s failed for %s %s: %s", attempt, method, url, str(e))
			if attempt == MAX_RETRIES:
				raise
			time.sleep(0.5 * attempt)