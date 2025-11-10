import json
from typing import List, Dict, Any
from pathlib import Path
from datetime import datetime
from jinja2 import Environment, FileSystemLoader
from collections import defaultdict
from core.severity import enrich_finding, get_severity, SEVERITY_LEVELS

def write_json_report(obj: Dict[str,Any], filename: str):
	Path(filename).write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")
	print(f"[+] Đã lưu báo cáo JSON -> {filename}")

def generate_html_report(results: List[Dict[str,Any]], findings: List[Dict[str,Any]], base_url: str, out_file: str):
	# Filter out skipped tests from findings (safe mode protections are not vulnerabilities)
	real_findings = []
	for f in findings:
		evidence = f.get("evidence", {})
		# Evidence can be string or dict - only filter if it's dict with skipped flag
		if isinstance(evidence, dict) and evidence.get("skipped", False):
			continue  # Skip this finding
		real_findings.append(f)
	
	# Enrich findings with severity and OWASP info
	enriched_findings = [enrich_finding(f) for f in real_findings]
	
	# Calculate summary statistics
	severity_counts = {"CRITICAL": 0, "HIGH": 0, "MEDIUM": 0, "LOW": 0, "INFO": 0}
	for f in enriched_findings:
		severity = f.get("severity", "INFO")
		severity_counts[severity] = severity_counts.get(severity, 0) + 1
	
	total_endpoints = len(results)
	vulnerable_endpoints = len([r for r in results if r.get("possible_issue")])
	
	html_parts = []
	html_parts.append("<!doctype html><html><head><meta charset='utf-8'><title>API Security Scan Report</title>")
	
	# Enhanced CSS with severity colors and dashboard
	html_parts.append("""<style>
		body{font-family:Segoe UI,Arial,sans-serif;padding:20px;background:#f5f5f5}
		.container{max-width:1400px;margin:0 auto;background:white;padding:30px;border-radius:8px;box-shadow:0 2px 4px rgba(0,0,0,0.1)}
		h1{color:#2c3e50;border-bottom:3px solid #3498db;padding-bottom:10px}
		h2{color:#34495e;margin-top:30px;border-left:4px solid #3498db;padding-left:10px}
		
		/* Dashboard */
		.dashboard{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:20px;margin:20px 0}
		.metric{background:linear-gradient(135deg,#667eea 0%,#764ba2 100%);color:white;padding:20px;border-radius:8px;text-align:center;box-shadow:0 4px 6px rgba(0,0,0,0.1)}
		.metric h3{margin:0;font-size:36px;font-weight:bold}
		.metric p{margin:5px 0 0;font-size:14px;opacity:0.9}
		.metric.critical{background:linear-gradient(135deg,#f093fb 0%,#f5576c 100%)}
		.metric.high{background:linear-gradient(135deg,#fa709a 0%,#fee140 100%)}
		.metric.medium{background:linear-gradient(135deg,#ffecd2 0%,#fcb69f 100%);color:#333}
		.metric.low{background:linear-gradient(135deg,#a8edea 0%,#fed6e3 100%);color:#333}
		.metric.info{background:linear-gradient(135deg,#667eea 0%,#764ba2 100%)}
		
		table{border-collapse:collapse;width:100%;margin:20px 0;background:white}
		th,td{border:1px solid #ddd;padding:12px;text-align:left}
		th{background:#34495e;color:white;font-weight:600}
		tr:nth-child(even){background:#f9f9f9}
		tr:hover{background:#e8f4f8}
		
		.severity-badge{display:inline-block;padding:4px 12px;border-radius:12px;font-size:11px;font-weight:bold;text-transform:uppercase}
		.severity-CRITICAL{background:#e74c3c;color:white}
		.severity-HIGH{background:#e67e22;color:white}
		.severity-MEDIUM{background:#f39c12;color:white}
		.severity-LOW{background:#3498db;color:white}
		.severity-INFO{background:#95a5a6;color:white}
		
		.finding{background:#fff;border-left:4px solid #e74c3c;padding:15px;margin:15px 0;border-radius:4px;box-shadow:0 2px 4px rgba(0,0,0,0.05)}
		.finding.HIGH{border-left-color:#e67e22}
		.finding.MEDIUM{border-left-color:#f39c12}
		.finding.LOW{border-left-color:#3498db}
		.finding h4{margin:0 0 10px;color:#2c3e50}
		.finding-header{display:flex;justify-content:space-between;align-items:center;margin-bottom:10px}
		
		.owasp-tag{background:#3498db;color:white;padding:3px 8px;border-radius:4px;font-size:11px;font-weight:bold}
		.remediation{background:#ecf0f1;padding:15px;border-radius:4px;margin-top:10px}
		.remediation h5{margin:0 0 10px;color:#2c3e50}
		.remediation ul{margin:5px 0;padding-left:20px}
		.remediation li{margin:5px 0}
		
		pre{background:#2c3e50;color:#ecf0f1;padding:15px;border-radius:4px;overflow-x:auto;font-size:12px}
		code{background:#ecf0f1;padding:2px 6px;border-radius:3px;font-family:monospace;color:#e74c3c}
		
		.warn{background:#fff3cd}
		.high{background:#f8d7da}
		
		.summary-box{background:#e8f4f8;padding:15px;border-radius:8px;margin:20px 0}
		.summary-box p{margin:5px 0}
	</style>""")
	
	html_parts.append("</head><body><div class='container'>")
	html_parts.append(f"<h1>🔒 Báo cáo Kiểm tra Bảo mật API</h1>")
	html_parts.append(f"<p><strong>URL Cơ sở:</strong> <code>{base_url}</code></p>")
	
	# Dashboard with metrics
	html_parts.append("<div class='dashboard'>")
	html_parts.append(f"<div class='metric critical'><h3>{severity_counts['CRITICAL']}</h3><p>Lỗ hổng Nghiêm trọng</p></div>")
	html_parts.append(f"<div class='metric high'><h3>{severity_counts['HIGH']}</h3><p>Lỗ hổng Cao</p></div>")
	html_parts.append(f"<div class='metric medium'><h3>{severity_counts['MEDIUM']}</h3><p>Lỗ hổng Trung bình</p></div>")
	html_parts.append(f"<div class='metric low'><h3>{severity_counts['LOW']}</h3><p>Lỗ hổng Thấp</p></div>")
	html_parts.append(f"<div class='metric info'><h3>{total_endpoints}</h3><p>Endpoints Đã Test</p></div>")
	html_parts.append("</div>")
	
	# Summary box
	total_issues = sum(severity_counts.values())
	html_parts.append(f"<div class='summary-box'>")
	html_parts.append(f"<p>📊 <strong>Tổng số Lỗ hổng Phát hiện:</strong> {total_issues}</p>")
	html_parts.append(f"<p>🎯 <strong>Endpoints có Vấn đề Auth:</strong> {vulnerable_endpoints} / {total_endpoints}</p>")
	if severity_counts['CRITICAL'] > 0:
		html_parts.append(f"<p>⚠️ <strong>Cần Xử lý Khẩn cấp:</strong> {severity_counts['CRITICAL']} lỗ hổng nghiêm trọng cần được sửa ngay!</p>")
	html_parts.append(f"</div>")
	
	# Endpoint baseline results
	html_parts.append("<h2>📋 Kết quả Cơ bản Xác thực Endpoint</h2>")
	html_parts.append("<table><tr><th>Endpoint</th><th>Trạng thái Auth</th><th>Trạng thái NoAuth</th><th>Có Vấn đề</th><th>Lý do</th></tr>")
	for r in results:
		endpoint = r.get("endpoint", "")
		auth = r.get("auth_status","-")
		noauth = r.get("noauth_status","-")
		issue = str(r.get("possible_issue",False))
		reason = r.get("reason","")
		cls = ""
		if r.get("possible_issue"):
			cls = "class='warn'"
		html_parts.append(f"<tr {cls}><td><code>{endpoint}</code></td><td>{auth}</td><td>{noauth}</td><td>{issue}</td><td>{reason}</td></tr>")
	html_parts.append("</table>")

	# Security Findings with enhanced details
	html_parts.append("<h2>🔍 Phát hiện Bảo mật</h2>")
	if not enriched_findings:
		html_parts.append("<p>✅ Không phát hiện lỗ hổng bảo mật nào.</p>")
	else:
		# Group by severity
		for severity in ["CRITICAL", "HIGH", "MEDIUM", "LOW", "INFO"]:
			severity_findings = [f for f in enriched_findings if f.get("severity") == severity]
			if not severity_findings:
				continue
			
			severity_names = {
				"CRITICAL": "NGHIÊM TRỌNG",
				"HIGH": "CAO", 
				"MEDIUM": "TRUNG BÌNH",
				"LOW": "THẤP",
				"INFO": "THÔNG TIN"
			}
			html_parts.append(f"<h3>Mức độ {severity_names[severity]} ({len(severity_findings)} vấn đề)</h3>")
			
			for f in severity_findings:
				finding_type = f.get("type", "UNKNOWN")
				endpoint = f.get("endpoint", "")
				details = f.get("details", f.get("description", ""))
				owasp = f.get("owasp", {})
				remediation = f.get("remediation", {})
				evidence = f.get("evidence", {})
				
				html_parts.append(f"<div class='finding {severity}'>")
				html_parts.append("<div class='finding-header'>")
				html_parts.append(f"<h4>{finding_type}</h4>")
				html_parts.append(f"<div><span class='severity-badge severity-{severity}'>{severity}</span>")
				if owasp.get("owasp_id"):
					html_parts.append(f" <span class='owasp-tag'>{owasp.get('owasp_id')}: {owasp.get('name', '')}</span>")
				html_parts.append("</div></div>")
				
				if endpoint:
					html_parts.append(f"<p><strong>Endpoint:</strong> <code>{endpoint}</code></p>")
				
				if details:
					html_parts.append(f"<p><strong>Mô tả:</strong> {details}</p>")
				
				if owasp.get("description"):
					html_parts.append(f"<p><strong>Mô tả OWASP:</strong> {owasp.get('description')}</p>")
				
				if owasp.get("impact"):
					html_parts.append(f"<p><strong>Tác động:</strong> {owasp.get('impact')}</p>")
				
				if owasp.get("cwe"):
					html_parts.append(f"<p><strong>CWE:</strong> {owasp.get('cwe')}</p>")
				
				# Remediation section
				if remediation.get("remediation"):
					html_parts.append("<div class='remediation'>")
					html_parts.append("<h5>🛠️ Khắc phục</h5>")
					if isinstance(remediation["remediation"], list):
						html_parts.append("<ul>")
						for item in remediation["remediation"]:
							html_parts.append(f"<li>{item}</li>")
						html_parts.append("</ul>")
					else:
						html_parts.append(f"<p>{remediation['remediation']}</p>")
					
					if remediation.get("code_example"):
						html_parts.append("<p><strong>Ví dụ Code:</strong></p>")
						html_parts.append(f"<pre>{remediation['code_example']}</pre>")
					html_parts.append("</div>")
				
				# Evidence
				if evidence:
					html_parts.append("<p><strong>Bằng chứng:</strong></p>")
					html_parts.append(f"<pre>{json.dumps(evidence, indent=2, ensure_ascii=False)}</pre>")
				
				html_parts.append("</div>")

	html_parts.append("</div></body></html>")
	Path(out_file).write_text("\n".join(html_parts), encoding="utf-8")
	print(f"[+] Đã ghi báo cáo HTML nâng cao -> {out_file}")