from .http_client import send_request
from deepdiff import DeepDiff
from typing import List, Dict, Any
import time

RATE_LIMIT_SLEEP = 0.25

def check_idor(path_template: str, token: str, ids: List[str]) -> List[Dict[str,Any]]:
    findings = []
    if "{id}" not in path_template:
        return findings
    owner_id = ids[0]
    owner_path = path_template.replace("{id}", owner_id)
    try:
        owner_resp = send_request("GET", owner_path, headers={"Authorization": f"Bearer {token}"})
        owner_body = owner_resp.json() if owner_resp.status_code==200 else None
    except Exception:
        owner_body = None

    for test_id in ids[1:]:
        path = path_template.replace("{id}", str(test_id))
        try:
            resp = send_request("GET", path, headers={"Authorization": f"Bearer {token}"})
        except Exception:
            continue
        if resp.status_code == 200:
            try:
                body = resp.json()
            except Exception:
                body = None
            evidence = {
                "path_tested": path,
                "status": resp.status_code,
                "body_snippet": body
            }
            if owner_body and body and DeepDiff(owner_body, body, ignore_order=True):
                findings.append({
                    "type": "IDOR",
                    "endpoint": path_template,
                    "evidence": evidence,
                    "details": "Able to access resource for id " + str(test_id)
                })
            else:
                findings.append({
                    "type": "IDOR",
                    "endpoint": path_template,
                    "evidence": evidence,
                    "details": "Able to access resource (no owner baseline to compare)"
                })
        time.sleep(RATE_LIMIT_SLEEP)
    # if findings:
    #     print(f"IDOR findings for {path_template}: {len(findings)}")
    return findings
