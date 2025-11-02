import time
import os
import httpx
from typing import Optional

BASE_URL = os.getenv("BASE_URL", "http://127.0.0.1:8000/api/v1").rstrip("/")
TIMEOUT = float(os.getenv("REQUEST_TIMEOUT", "10.0"))
MAX_RETRIES = int(os.getenv("MAX_RETRIES", "2"))

def build_url(path: str) -> str:
	if not path.startswith("/"):
		path = "/" + path
	return BASE_URL.rstrip("/") + path

def send_request(method: str, path: str, headers: dict = None, params: dict = None, json_body: dict = None):
	headers = headers or {}
	url = build_url(path)
	for attempt in range(1, MAX_RETRIES+1):
		try:
			with httpx.Client(timeout=TIMEOUT) as client:
				resp = client.request(method, url, headers=headers, params=params, json=json_body)
			return resp
		except Exception as e:
			if attempt == MAX_RETRIES:
				raise
			time.sleep(0.5 * attempt)