import os
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Any, Dict

from config import settings

# Ensure report directories exist
Path(settings.REPORTS_DIR, "json").mkdir(parents=True, exist_ok=True)
Path(settings.REPORTS_DIR, "html").mkdir(parents=True, exist_ok=True)
Path(settings.REPORTS_DIR, "logs").mkdir(parents=True, exist_ok=True)

LOG_PATH = Path(settings.REPORTS_DIR, "logs", f"scan_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log")
logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO),
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler(LOG_PATH),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger("api-tester")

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
