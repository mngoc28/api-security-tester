import os
import json
import logging
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict

from config import settings

# Ensure report directories exist
Path(settings.REPORTS_DIR, "json").mkdir(parents=True, exist_ok=True)
Path(settings.REPORTS_DIR, "html").mkdir(parents=True, exist_ok=True)
Path(settings.REPORTS_DIR, "logs").mkdir(parents=True, exist_ok=True)

LOG_PATH = Path(settings.REPORTS_DIR, "logs", f"scan_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log")

# Configure logger with Unicode support
logger = logging.getLogger("api-tester")
logger.setLevel(getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO))

# File handler (supports Unicode)
file_handler = logging.FileHandler(LOG_PATH, encoding='utf-8')
file_handler.setFormatter(logging.Formatter("%(asctime)s - %(levelname)s - %(message)s"))

# Console handler - use default but try to handle Unicode
console_handler = logging.StreamHandler()
console_handler.setFormatter(logging.Formatter("%(levelname)s - %(message)s"))

logger.addHandler(file_handler)
logger.addHandler(console_handler)

def safe_json_response(resp):
    """Safely extract JSON from response, or return text if not JSON.
    Returns properly formatted JSON with Unicode support."""
    try:
        if resp and resp.headers.get('content-type', '').startswith('application/json'):
            data = resp.json()
            # Return formatted JSON string with Unicode support for better readability
            return json.dumps(data, indent=2, ensure_ascii=False)
        else:
            return resp.text[:500] if resp.text else ""
    except:
        return resp.text[:500] if resp and resp.text else ""

def format_evidence(evidence: Any) -> Any:
    """Format evidence data to ensure proper JSON formatting and Unicode support.
    
    Args:
        evidence: Evidence data (dict, list, or other)
        
    Returns:
        Formatted evidence with proper JSON strings and Unicode support
    """
    if isinstance(evidence, dict):
        formatted = {}
        for key, value in evidence.items():
            if isinstance(value, (dict, list)):
                # Convert nested structures to formatted JSON strings
                formatted[key] = format_evidence(value)
            elif isinstance(value, str):
                # Try to parse and reformat if it's a JSON string
                try:
                    parsed = json.loads(value)
                    formatted[key] = json.dumps(parsed, indent=2, ensure_ascii=False)
                except:
                    formatted[key] = value
            else:
                formatted[key] = value
        return formatted
    elif isinstance(evidence, list):
        return [format_evidence(item) for item in evidence]
    else:
        return evidence

def save_json(obj: Dict[str, Any], name_prefix="report"):
    fn = Path(settings.REPORTS_DIR, "json", f"{name_prefix}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json")
    fn.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")
    logger.info(f"Saved JSON report -> {fn}")
    return str(fn)

def save_html(html_content: str, name_prefix="report"):
    fn = Path(settings.REPORTS_DIR, "html", f"{name_prefix}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html")
    fn.write_text(html_content, encoding="utf-8")
    logger.info(f"Saved HTML report -> {fn}")
    return str(fn)
