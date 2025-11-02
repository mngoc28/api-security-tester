import json
from typing import List, Dict, Any
from pathlib import Path

def write_json_report(obj: Dict[str,Any], filename: str):
	Path(filename).write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")
	print(f"[+] Saved JSON report -> {filename}")

def generate_html_report(results: List[Dict[str,Any]], findings: List[Dict[str,Any]], base_url: str, out_file: str):
	html_parts = []
	html_parts.append("<!doctype html><html><head><meta charset='utf-8'><title>API Security Scan Report</title>")
	html_parts.append("<style>body{font-family:Segoe UI,Arial;padding:18px}table{border-collapse:collapse;width:100%}th,td{border:1px solid #ddd;padding:8px}th{background:#f4f4f4}tr:nth-child(even){background:#f9f9f9} .high{background:#ffdddd} .warn{background:#fff4cc}</style></head><body>")
	html_parts.append(f"<h1>API Security Scan Report</h1><p>Base URL: {base_url}</p>")
	html_parts.append("<h2>Endpoint baseline results</h2>")
	html_parts.append("<table><tr><th>Endpoint</th><th>Auth status</th><th>NoAuth status</th><th>Possible issue</th><th>Reason</th></tr>")
	for r in results:
		endpoint = r.get("endpoint")
		auth = r.get("auth_status","-")
		noauth = r.get("noauth_status","-")
		issue = str(r.get("possible_issue",False))
		reason = r.get("reason","")
		cls = ""
		if r.get("possible_issue"):
			cls = "class='warn'"
		html_parts.append(f"<tr {cls}><td>{endpoint}</td><td>{auth}</td><td>{noauth}</td><td>{issue}</td><td>{reason}</td></tr>")
	html_parts.append("</table>")

	html_parts.append("<h2>Findings (IDOR / Privilege Escalation)</h2>")
	if not findings:
		html_parts.append("<p>No findings detected.</p>")
	else:
		html_parts.append("<ul>")
		for f in findings:
			html_parts.append("<li><b>{type}</b> - {endpoint} - {details}<pre>{evidence}</pre></li>".format(
				type=f.get("type"), endpoint=f.get("endpoint"), details=f.get("details",""), evidence=json.dumps(f.get("evidence",{}), indent=2, ensure_ascii=False)))
		html_parts.append("</ul>")

	html_parts.append("</body></html>")
	Path(out_file).write_text("\n".join(html_parts), encoding="utf-8")
	print(f"[+] HTML report written -> {out_file}")