import json
import os
from typing import List, Dict, Any
from pathlib import Path
from datetime import datetime
from jinja2 import Environment, FileSystemLoader
from collections import defaultdict
from core.severity import enrich_finding

def enrich_finding_with_details(finding: Dict[str, Any]) -> Dict[str, Any]:
    """
    Enrich finding with additional details extracted from evidence
    """
    enriched = finding.copy()
    evidence = finding.get("evidence", {})
    
    # Extract endpoint from evidence if available
    if not enriched.get("endpoint"):
        # Try to extract from various evidence formats
        if isinstance(evidence, dict):
            # Try to get endpoint from 'endpoint' key in evidence
            if "endpoint" in evidence:
                enriched["endpoint"] = evidence["endpoint"]
            # For IDOR: try to extract from results
            elif "results" in evidence:
                results = evidence["results"]
                if isinstance(results, dict):
                    # Get first result to extract endpoint pattern
                    for key, val in results.items():
                        if isinstance(val, dict) and "endpoint" in val:
                            enriched["endpoint"] = val["endpoint"]
                            break
            # For auth tests with path_template
            elif "path_template" in evidence:
                enriched["endpoint"] = evidence["path_template"]
            # Check if finding has 'endpoint' in root but not yet set
            elif "endpoint" in finding:
                enriched["endpoint"] = finding["endpoint"]
            # Default fallback based on type
            else:
                finding_type = finding.get("type", "")
                if "IDOR" in finding_type:
                    enriched["endpoint"] = "Multiple Resource Endpoints (IDOR)"
                elif "AUTH" in finding_type:
                    enriched["endpoint"] = "Authentication Endpoints"
                else:
                    enriched["endpoint"] = "Unknown Endpoint"
    
    # Add formatted evidence info
    if isinstance(evidence, dict):
        # For IDOR findings
        if "owner_response" in evidence:
            owner_resp = evidence["owner_response"]
            if isinstance(owner_resp, dict):
                enriched["evidence_summary"] = {
                    "owner_status": owner_resp.get("statusCode", "N/A"),
                    "has_data": bool(owner_resp.get("data")),
                    "message": owner_resp.get("message", "")
                }
        
        if "attacker_response" in evidence:
            att_resp = evidence["attacker_response"]
            if isinstance(att_resp, dict):
                if "evidence_summary" not in enriched:
                    enriched["evidence_summary"] = {}
                enriched["evidence_summary"]["attacker_status"] = att_resp.get("statusCode", "N/A")
                enriched["evidence_summary"]["attacker_has_data"] = bool(att_resp.get("data"))
        
        # Extract method and resource info
        if "results" in evidence:
            results = evidence["results"]
            if isinstance(results, dict):
                # Try to get resource IDs being tested
                resource_ids = []
                for key, val in results.items():
                    if isinstance(val, dict):
                        # Extract resource ID from key (like "owner_5", "attacker_3")
                        if "_" in key:
                            parts = key.split("_")
                            if len(parts) > 1 and parts[1].isdigit():
                                resource_ids.append(parts[1])
                if resource_ids:
                    enriched["tested_resources"] = f"Resource IDs: {', '.join(set(resource_ids))}"
    
    return enriched

def generate_two_page_reports(results: List[Dict[str,Any]], findings: List[Dict[str,Any]], base_url: str, out_dir: str):
    """
    Generate two separate HTML reports:
    1. Overview page - Summary statistics and API list
    2. Detail page - Detailed vulnerability information
    """
    # Filter out skipped tests from findings (safe mode protections are not vulnerabilities)
    # Also filter out IDOR and VERTICAL_PRIVILEGE_ESCALATION for HTML display only
    real_findings = []
    excluded_types_for_html = ["IDOR", "IDOR_ERROR", "VERTICAL_PRIVILEGE_ESCALATION", "PRIVILEGE_ESCALATION"]
    
    for f in findings:
        evidence = f.get("evidence", {})
        finding_type = f.get("type", "")
        
        # Skip if evidence is marked as skipped
        if isinstance(evidence, dict) and evidence.get("skipped", False):
            continue
        
        # Skip IDOR and VERTICAL_PRIVILEGE_ESCALATION for HTML display
        if finding_type in excluded_types_for_html:
            continue
        
        real_findings.append(f)
    
    # Enrich findings with severity and additional details
    enriched_findings = [enrich_finding(enrich_finding_with_details(f)) for f in real_findings]
    
    # Prepare data
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    # Calculate statistics
    stats = {
        "critical": len([f for f in enriched_findings if f.get("severity") == "CRITICAL"]),
        "high": len([f for f in enriched_findings if f.get("severity") == "HIGH"]),
        "medium": len([f for f in enriched_findings if f.get("severity") == "MEDIUM"]),
        "total": len(results)
    }
    
    # Count vulnerability types
    vuln_types = defaultdict(int)
    for f in enriched_findings:
        vuln_type = f.get("type", "UNKNOWN")
        vuln_types[vuln_type] += 1
    
    # Build API list from baseline results (all endpoints tested)
    # Also map vulnerabilities to endpoints
    api_list = []
    endpoint_vulns_map = defaultdict(list)  # Map endpoint to vulnerability list
    
    # Build vulnerability map by endpoint
    for idx, f in enumerate(enriched_findings):
        endpoint = f.get("endpoint", "")
        if endpoint:
            endpoint_vulns_map[endpoint].append({
                "index": idx,
                "type": f.get("type", ""),
                "severity": f.get("severity", ""),
                "description": f.get("description", "")[:100]  # Short preview
            })
    
    # Debug: Print mapping statistics
    print(f"\n=== VULNERABILITY MAPPING DEBUG ===")
    print(f"Total findings: {len(enriched_findings)}")
    print(f"Total endpoints in results: {len(results)}")
    print(f"Unique endpoints in findings: {len(endpoint_vulns_map)}")
    print(f"Findings per endpoint:")
    for ep, vulns in sorted(endpoint_vulns_map.items(), key=lambda x: len(x[1]), reverse=True):
        print(f"  {ep}: {len(vulns)} vulnerabilities")
    print(f"===================================\n")
    
    # Track which endpoints from results have vulns
    mapped_endpoints = set()
    
    for r in results:
        endpoint = r.get("endpoint", "")
        if endpoint:
            # Extract method and path
            parts = endpoint.split(" ", 1)
            method = parts[0] if len(parts) > 0 else "GET"
            path = parts[1] if len(parts) > 1 else endpoint
            
            # Check if this endpoint has any auth issues from baseline test
            has_issue = r.get("possible_issue", False)
            
            # Get vulnerabilities for this endpoint
            vulns = endpoint_vulns_map.get(endpoint, [])
            
            # ONLY add endpoints with vulnerabilities (skip safe endpoints)
            if len(vulns) > 0:
                mapped_endpoints.add(endpoint)
                api_list.append({
                    "method": method,
                    "path": path,
                    "has_issue": has_issue,
                    "vulnerabilities": vulns,  # Add vulnerability list for this endpoint
                    "vuln_count": len(vulns),
                    "critical": len([v for v in vulns if v["severity"] == "CRITICAL"]),
                    "high": len([v for v in vulns if v["severity"] == "HIGH"]),
                    "medium": len([v for v in vulns if v["severity"] == "MEDIUM"])
                })
    
    # Add unmapped vulnerabilities (e.g., IDOR tests across multiple endpoints)
    unmapped_vulns = []
    for endpoint, vulns in endpoint_vulns_map.items():
        if endpoint not in mapped_endpoints:
            unmapped_vulns.extend(vulns)
    
    # If there are unmapped vulnerabilities, add them as a special section
    if unmapped_vulns:
        api_list.append({
            "method": "CROSS-ENDPOINT",
            "path": "Multiple Resources (IDOR/RBAC/etc)",
            "has_issue": True,
            "vulnerabilities": unmapped_vulns,
            "vuln_count": len(unmapped_vulns),
            "critical": len([v for v in unmapped_vulns if v["severity"] == "CRITICAL"]),
            "high": len([v for v in unmapped_vulns if v["severity"] == "HIGH"]),
            "medium": len([v for v in unmapped_vulns if v["severity"] == "MEDIUM"])
        })
    
    # Setup Jinja2
    template_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "templates")
    env = Environment(loader=FileSystemLoader(template_dir))
    
    # Add custom filter for JSON formatting
    def format_json_filter(value):
        """Format JSON string with proper indentation"""
        if isinstance(value, str):
            try:
                # Try to parse as JSON
                obj = json.loads(value)
                return json.dumps(obj, indent=2, ensure_ascii=False)
            except:
                # If not valid JSON, return as-is
                return value
        elif isinstance(value, (dict, list)):
            # Already a dict/list, just format it
            return json.dumps(value, indent=2, ensure_ascii=False)
        else:
            return str(value)
    
    env.filters['format_json'] = format_json_filter
    
    # Generate Overview Report
    overview_template = env.get_template("report_overview.html")
    overview_html = overview_template.render(
        base_url=base_url,
        stats=stats,
        vuln_types=dict(vuln_types),
        api_list=api_list,
        timestamp=timestamp
    )
    
    overview_file = os.path.join(out_dir, "report_overview.html")
    Path(overview_file).write_text(overview_html, encoding="utf-8")
    print(f"[+] Đã lưu báo cáo tổng quan -> {overview_file}")
    
    # Generate Detail Report
    detail_template = env.get_template("report_detail.html")
    detail_html = detail_template.render(
        base_url=base_url,
        findings=enriched_findings,
        timestamp=timestamp
    )
    
    detail_file = os.path.join(out_dir, "report_detail.html")
    Path(detail_file).write_text(detail_html, encoding="utf-8")
    print(f"[+] Đã lưu báo cáo chi tiết -> {detail_file}")
    
    return overview_file, detail_file
