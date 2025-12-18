import os
import sys
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

import json
import yaml
import traceback
from datetime import datetime
from flask import Flask, render_template, request, jsonify, send_file, session
from flask_cors import CORS
from werkzeug.utils import secure_filename
import uuid

from config import settings
from core.openapi_parser import load_openapi_spec, extract_endpoints_from_openapi
from core.utils import logger
from core.http_client import send_request
from core.token_utils import extract_token_from_json
from core.auth_tests import comprehensive_auth_test
from core.advanced_authz import comprehensive_authorization_test
from core.hr_tests import comprehensive_hr_authorization_test
from core.user_tests import comprehensive_user_authorization_test
from core.report_generator import generate_two_page_reports

# Import new detection modules
from core.injection_tests import comprehensive_injection_tests
from core.advanced_auth_tests import comprehensive_advanced_auth_tests
from core.input_validation_tests import comprehensive_input_validation_tests
from core.rate_limiting_tests import comprehensive_rate_limiting_tests
from core.security_headers_tests import comprehensive_security_headers_tests
from core.jwt_security_tests import comprehensive_jwt_security_tests

app = Flask(__name__)
app.secret_key = os.urandom(24)
CORS(app)

# Configuration
UPLOAD_FOLDER = 'uploads'
SESSION_FOLDER = 'sessions'
ALLOWED_EXTENSIONS = {'json', 'yaml', 'yml'}
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(SESSION_FOLDER, exist_ok=True)
os.makedirs('reports/html', exist_ok=True)
os.makedirs('reports/json', exist_ok=True)

# Store test sessions
test_sessions = {}


def save_session(session_id, session_data):
    """Save session data to file"""
    try:
        session_file = os.path.join(SESSION_FOLDER, f"{session_id}.json")
        with open(session_file, 'w', encoding='utf-8') as f:
            json.dump(session_data, f, indent=2, default=str)
        logger.info(f"Session {session_id} saved to file")
    except Exception as e:
        logger.error(f"Error saving session {session_id}: {e}")


def load_session(session_id):
    """Load session data from file"""
    try:
        session_file = os.path.join(SESSION_FOLDER, f"{session_id}.json")
        if os.path.exists(session_file):
            with open(session_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        return None
    except Exception as e:
        logger.error(f"Error loading session {session_id}: {e}")
        return None


def load_all_sessions():
    """Load all sessions from files on startup"""
    try:
        for filename in os.listdir(SESSION_FOLDER):
            if filename.endswith('.json'):
                session_id = filename[:-5]  # Remove .json extension
                session_data = load_session(session_id)
                if session_data:
                    test_sessions[session_id] = session_data
                    logger.info(f"Restored session {session_id}")
        logger.info(f"Loaded {len(test_sessions)} sessions from disk")
    except Exception as e:
        logger.error(f"Error loading sessions: {e}")


def delete_session(session_id):
    """Delete session from memory and file"""
    try:
        # Remove from memory
        if session_id in test_sessions:
            del test_sessions[session_id]
        
        # Delete session file
        session_file = os.path.join(SESSION_FOLDER, f"{session_id}.json")
        if os.path.exists(session_file):
            os.remove(session_file)
            logger.info(f"Session {session_id} deleted")
            return True
        return False
    except Exception as e:
        logger.error(f"Error deleting session {session_id}: {e}")
        return False


def allowed_file(filename):
    """Check if file extension is allowed"""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def load_spec_file(filepath):
    """Load OpenAPI spec from JSON or YAML file"""
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            if filepath.endswith('.json'):
                return json.load(f)
            else:
                return yaml.safe_load(f)
    except Exception as e:
        logger.error(f"Error loading spec file: {e}")
        return None


def try_login(base_url, username, password):
    """Try to login and get authentication token"""
    candidate_paths = ["/login", "/auth/login", "/api/login", "/api/v1/login", "/v1/login", "/api/v1/auth/login"]
    
    for path in candidate_paths:
        try:
            full_url = base_url.rstrip('/') + path
            r = send_request("POST", full_url, json_body={"username": username, "password": password})
            
            if r.status_code in [200, 201]:
                try:
                    j = r.json()
                    token = extract_token_from_json(j)
                    if token:
                        logger.info(f"Successfully obtained token from {path}")
                        return {"token": token, "endpoint": path, "response": j}
                except Exception:
                    continue
        except Exception as e:
            logger.debug(f"Failed to login via {path}: {e}")
            continue
    
    return None


@app.route('/')
def index():
    """Main page - Upload spec and configure test"""
    return render_template('web_index.html')


@app.route('/api/upload', methods=['POST'])
def upload_spec():
    """Upload OpenAPI specification file"""
    if 'spec_file' not in request.files:
        return jsonify({'error': 'No file provided'}), 400
    
    file = request.files['spec_file']
    
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400
    
    if not allowed_file(file.filename):
        return jsonify({'error': 'Invalid file type. Only JSON and YAML files are allowed'}), 400
    
    # Save uploaded file
    filename = secure_filename(file.filename)
    session_id = str(uuid.uuid4())
    session_folder = os.path.join(UPLOAD_FOLDER, session_id)
    os.makedirs(session_folder, exist_ok=True)
    
    filepath = os.path.join(session_folder, filename)
    file.save(filepath)
    
    # Validate spec file
    spec_data = load_spec_file(filepath)
    if not spec_data:
        return jsonify({'error': 'Failed to parse specification file'}), 400
    
    # Extract endpoints
    try:
        endpoints = extract_endpoints_from_openapi(spec_data)
        endpoint_count = len(endpoints)
    except Exception as e:
        return jsonify({'error': f'Invalid OpenAPI specification: {str(e)}'}), 400
    
    # Store session info
    test_sessions[session_id] = {
        'spec_file': filepath,
        'spec_data': spec_data,
        'endpoints': endpoints,
        'created_at': datetime.now().isoformat()
    }
    
    # Save session to file
    save_session(session_id, test_sessions[session_id])
    
    return jsonify({
        'session_id': session_id,
        'filename': filename,
        'endpoint_count': endpoint_count,
        'endpoints': [{'method': e['method'], 'path': e['path']} for e in endpoints[:10]]  # Preview first 10
    }), 200


@app.route('/api/test', methods=['POST'])
def run_test():
    """Run security tests with provided credentials"""
    data = request.json
    
    session_id = data.get('session_id')
    base_url = data.get('base_url')
    credentials = data.get('credentials', [])
    test_types = data.get('test_types', ['auth', 'authz', 'idor'])
    
    if not session_id or session_id not in test_sessions:
        return jsonify({'error': 'Invalid session ID'}), 400
    
    if not base_url:
        return jsonify({'error': 'Base URL is required'}), 400
    
    if not credentials or len(credentials) == 0:
        return jsonify({'error': 'At least one credential set is required'}), 400
    
    session_data = test_sessions[session_id]
    
    # Update settings temporarily
    original_base_url = settings.BASE_URL
    settings.BASE_URL = base_url.rstrip('/')
    
    results = {
        'session_id': session_id,
        'base_url': base_url,
        'start_time': datetime.now().isoformat(),
        'test_results': [],
        'vulnerabilities': []
    }
    
    # Try to login with each credential
    tokens = []
    for cred in credentials:
        username = cred.get('username')
        password = cred.get('password')
        role = cred.get('role', 'user')
        
        login_result = try_login(base_url, username, password)
        if login_result:
            tokens.append({
                'username': username,
                'role': role,
                'token': login_result['token'],
                'endpoint': login_result['endpoint']
            })
            logger.info(f"Successfully logged in as {username} ({role})")
        else:
            logger.warning(f"Failed to login as {username}")
    
    if not tokens:
        settings.BASE_URL = original_base_url
        return jsonify({'error': 'Failed to authenticate with any provided credentials'}), 401
    
    results['authenticated_users'] = [{'username': t['username'], 'role': t['role']} for t in tokens]
    
    # Run tests
    try:
        all_findings = []
        
        if 'auth' in test_types:
            logger.info("Running authentication tests...")
            for endpoint in session_data['endpoints']:
                # Extract path and method from endpoint dict
                path = endpoint.get('path', '')
                method = endpoint.get('method', 'GET')
                
                # Get tokens for testing
                owner_token = tokens[0]['token'] if len(tokens) > 0 else None
                attacker_token = tokens[1]['token'] if len(tokens) > 1 else None
                
                auth_findings = comprehensive_auth_test(
                    path, 
                    method, 
                    owner_token=owner_token,
                    attacker_token=attacker_token
                )
                all_findings.extend(auth_findings)
        
        if 'authz' in test_types and len(tokens) >= 2:
            logger.info("Running authorization tests...")
            # Prepare tokens dict for comprehensive_authorization_test
            # Key should be role name (not role_token), value is the token string
            tokens_dict = {}
            
            for token_info in tokens:
                role = token_info.get('role', 'user')
                token_string = token_info.get('token')
                if token_string and role not in tokens_dict:
                    tokens_dict[role] = token_string
            
            logger.info(f"Authorization test with roles: {list(tokens_dict.keys())}")
            
            authz_findings = comprehensive_authorization_test(
                session_data['endpoints'],
                tokens_dict
            )
            all_findings.extend(authz_findings)
        
        if 'hr' in test_types and len(tokens) >= 1:
            logger.info("="*60)
            logger.info("Running HR authorization tests...")
            logger.info("="*60)
            
            # Find tokens by role
            hr_tokens_dict = {}  # Dict to store multiple HR tokens
            user_token = None
            admin_token = None
            
            for idx, token_info in enumerate(tokens):
                role = token_info.get('role', 'user')
                username = token_info.get('username', f'user{idx}')
                logger.info(f"  Token {idx+1}: username={username}, role={role}")
                
                if role == 'hr':
                    # Store all HR tokens with key like hr1, hr2, hr3...
                    hr_key = f"hr{len([k for k in hr_tokens_dict.keys() if k.startswith('hr')]) + 1}"
                    hr_tokens_dict[hr_key] = token_info['token']
                    logger.info(f"    ✓ Added as {hr_key} for HPE testing")
                elif role == 'user' and user_token is None:
                    user_token = token_info['token']
                elif role == 'admin' and admin_token is None:
                    admin_token = token_info['token']
            
            logger.info(f"📊 Summary: {len(hr_tokens_dict)} HR token(s), user_token={'Yes' if user_token else 'No'}, admin_token={'Yes' if admin_token else 'No'}")
            
            # Get first HR token for backward compatibility
            first_hr_token = list(hr_tokens_dict.values())[0] if hr_tokens_dict else None
            
            # Need at least HR token and one other token
            if first_hr_token and (user_token or admin_token):
                logger.info(f"✅ Running comprehensive HR tests...")
                logger.info(f"   - HR tokens for HPE test: {list(hr_tokens_dict.keys())}")
                logger.info(f"   - Will pass hr_tokens dict: {'Yes' if len(hr_tokens_dict) > 1 else 'No (need 2+ HR)'}")
                
                # Pass multiple HR tokens if available
                hr_findings = comprehensive_hr_authorization_test(
                    hr_token=first_hr_token,
                    user_token=user_token or admin_token,
                    admin_token=admin_token,
                    hr_tokens=hr_tokens_dict if len(hr_tokens_dict) > 1 else None
                )
                all_findings.extend(hr_findings)
                logger.info(f"HR tests completed: {len(hr_findings)} findings")
            else:
                logger.warning("❌ Cannot run HR tests - requires at least 1 HR token + (user or admin) token")
                logger.warning(f"   HR tokens: {len(hr_tokens_dict)}, user_token: {user_token is not None}, admin_token: {admin_token is not None}")

        if 'user' in test_types and len(tokens) >= 1:
            logger.info("="*60)
            logger.info("Running User Resume authorization tests...")
            logger.info("="*60)
            
            # Find tokens by role
            user_tokens_dict = {}  # Dict to store multiple User tokens
            
            for idx, token_info in enumerate(tokens):
                role = token_info.get('role', 'user')
                username = token_info.get('username', f'user{idx}')
                logger.info(f"  Token {idx+1}: username={username}, role={role}")
                
                if role == 'user':
                    # Store all User tokens with key like user1, user2, user3...
                    user_key = f"user{len([k for k in user_tokens_dict.keys() if k.startswith('user')]) + 1}"
                    user_tokens_dict[user_key] = token_info['token']
                    logger.info(f"    ✓ Added as {user_key} for HPE testing")
            
            logger.info(f"📊 Summary: {len(user_tokens_dict)} User token(s)")
            
            # Get first User token for backward compatibility
            first_user_token = list(user_tokens_dict.values())[0] if user_tokens_dict else None
            
            if first_user_token:
                logger.info(f"✅ Running comprehensive User Resume tests...")
                logger.info(f"   - User tokens for HPE test: {list(user_tokens_dict.keys())}")
                logger.info(f"   - Will pass user_tokens dict: {'Yes' if len(user_tokens_dict) > 1 else 'No (need 2+ User)'}")
                
                # Pass multiple User tokens if available
                user_findings = comprehensive_user_authorization_test(
                    user_token=first_user_token,
                    user_tokens=user_tokens_dict if len(user_tokens_dict) > 1 else None
                )
                all_findings.extend(user_findings)
                logger.info(f"User Resume tests completed: {len(user_findings)} findings")
            else:
                logger.warning("❌ Cannot run User Resume tests - requires at least 1 User token")
                logger.warning(f"   User tokens: {len(user_tokens_dict)}")
        
        # NEW TESTS - Injection vulnerabilities
        if 'injection' in test_types and len(tokens) >= 1:
            logger.info("Running Injection tests (SQL, Command, XSS)...")
            first_token = tokens[0]['token']
            injection_findings = comprehensive_injection_tests(
                endpoints=[ep['path'] for ep in session_data['endpoints'][:10]],
                token=first_token,
                openapi_spec=session_data.get('spec')
            )
            all_findings.extend(injection_findings)
            logger.info(f"Injection tests found {len(injection_findings)} vulnerabilities")
        
        # NEW TESTS - Advanced Authentication
        if 'advanced_auth' in test_types:
            logger.info("Running Advanced Authentication tests...")
            first_token = tokens[0]['token'] if tokens else None
            advanced_auth_findings = comprehensive_advanced_auth_tests(
                base_url=base_url,
                token=first_token
            )
            all_findings.extend(advanced_auth_findings)
            logger.info(f"Advanced auth tests found {len(advanced_auth_findings)} vulnerabilities")
        
        # NEW TESTS - Input Validation
        if 'input_validation' in test_types and len(tokens) >= 1:
            logger.info("Running Input Validation tests...")
            first_token = tokens[0]['token']
            input_findings = comprehensive_input_validation_tests(
                endpoints=[ep['path'] for ep in session_data['endpoints'][:10]],
                token=first_token
            )
            all_findings.extend(input_findings)
            logger.info(f"Input validation tests found {len(input_findings)} vulnerabilities")
        
        # NEW TESTS - Rate Limiting
        if 'rate_limiting' in test_types:
            logger.info("Running Rate Limiting tests...")
            first_token = tokens[0]['token'] if tokens else None
            rate_findings = comprehensive_rate_limiting_tests(
                base_url=base_url,
                endpoints=[ep['path'] for ep in session_data['endpoints'][:5]],
                token=first_token
            )
            all_findings.extend(rate_findings)
            logger.info(f"Rate limiting tests found {len(rate_findings)} vulnerabilities")
        
        # NEW TESTS - Security Headers & Information Disclosure
        if 'security_headers' in test_types:
            logger.info("Running Security Headers tests...")
            first_token = tokens[0]['token'] if tokens else None
            headers_findings = comprehensive_security_headers_tests(
                endpoints=[ep['path'] for ep in session_data['endpoints'][:5]],
                token=first_token
            )
            all_findings.extend(headers_findings)
            logger.info(f"Security headers tests found {len(headers_findings)} vulnerabilities")
        
        # NEW TESTS - JWT Security (Predictable tokens, etc.)
        if 'jwt_security' in test_types and len(tokens) >= 1:
            logger.info("Running JWT Security tests...")
            token_list = [t['token'] for t in tokens]
            jwt_findings = comprehensive_jwt_security_tests(
                endpoints=[ep['path'] for ep in session_data['endpoints'][:5]],
                tokens=token_list
            )
            all_findings.extend(jwt_findings)
            logger.info(f"JWT security tests found {len(jwt_findings)} vulnerabilities")
        
        # Generate reports
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        overview_path = f'reports/html/report_overview_{timestamp}.html'
        detail_path = f'reports/html/report_detail_{timestamp}.html'
        json_path = f'reports/json/report_{timestamp}.json'
        
        # Prepare results list for report generation
        # The report generator expects a list of test results
        test_results = []
        for endpoint in session_data['endpoints']:
            test_results.append({
                'method': endpoint.get('method', 'GET'),
                'path': endpoint.get('path', ''),
                'endpoint': f"{endpoint.get('method', 'GET')} {endpoint.get('path', '')}"
            })
        
        # Generate HTML reports
        overview_file, detail_file = generate_two_page_reports(
            results=test_results,
            findings=all_findings,
            base_url=base_url,
            out_dir='reports/html'
        )
        
        # Update paths to actual generated files
        overview_path = overview_file
        detail_path = detail_file
        
        logger.info(f"Generated reports: {overview_path}, {detail_path}")
        
        # Save JSON report
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump({
                'session_id': session_id,
                'base_url': base_url,
                'timestamp': timestamp,
                'findings': [
                    {
                        'endpoint': f.get('endpoint', 'N/A'),
                        'method': f.get('method', 'N/A'),
                        'vulnerability': f.get('vulnerability', 'N/A'),
                        'severity': f.get('severity', 'INFO'),
                        'description': f.get('description', ''),
                        'evidence': f.get('evidence', '')
                    }
                    for f in all_findings
                ]
            }, f, indent=2, ensure_ascii=False)
        
        # Count vulnerabilities by severity
        severity_counts = {'CRITICAL': 0, 'HIGH': 0, 'MEDIUM': 0, 'LOW': 0, 'INFO': 0}
        for finding in all_findings:
            sev = finding.get('severity', 'INFO')
            if sev in severity_counts:
                severity_counts[sev] += 1
        
        # Prepare report files dict
        report_files = {
            'overview': overview_path,
            'detail': detail_path,
            'json': json_path
        }
        
        # Store results in session
        test_sessions[session_id]['results'] = {
            'findings': all_findings,
            'overview_report': overview_path,
            'detail_report': detail_path,
            'json_report': json_path,
            'report_files': report_files,  # Add this for download endpoint
            'timestamp': timestamp
        }
        
        # Save session to file
        save_session(session_id, test_sessions[session_id])
        
        results['end_time'] = datetime.now().isoformat()
        results['total_findings'] = len(all_findings)
        results['severity_counts'] = severity_counts
        results['report_files'] = report_files
        
    except Exception as e:
        logger.error(f"Error running tests: {e}")
        logger.error(f"Traceback: {traceback.format_exc()}")
        settings.BASE_URL = original_base_url
        return jsonify({
            'error': f'Test execution failed: {str(e)}',
            'details': traceback.format_exc()
        }), 500
    
    finally:
        settings.BASE_URL = original_base_url
    
    return jsonify(results), 200


@app.route('/api/results/<session_id>')
def get_results(session_id):
    """Get test results for a session"""
    if session_id not in test_sessions:
        return jsonify({'error': 'Session not found'}), 404
    
    session_data = test_sessions[session_id]
    
    if 'results' not in session_data:
        return jsonify({'error': 'No test results available for this session'}), 404
    
    return jsonify(session_data['results']), 200


@app.route('/api/download/<session_id>/<report_type>')
def download_report(session_id, report_type):
    """Download report file"""
    if session_id not in test_sessions:
        return jsonify({'error': 'Session not found'}), 404
    
    session_data = test_sessions[session_id]
    
    if 'results' not in session_data:
        return jsonify({'error': 'No reports available'}), 404
    
    report_files = session_data['results'].get('report_files', {})
    
    if report_type not in report_files:
        return jsonify({'error': 'Invalid report type'}), 400
    
    filepath = report_files[report_type]
    
    if not os.path.exists(filepath):
        return jsonify({'error': 'Report file not found'}), 404
    
    return send_file(filepath, as_attachment=True)


@app.route('/findings/<session_id>')
def view_findings(session_id):
    """View detailed findings page"""
    try:
        if session_id not in test_sessions:
            return render_template_string(
                '<h1>Session không tồn tại</h1><a href="/">Quay lại</a>'
            )
        
        session = test_sessions[session_id]
        results = session.get('results', {})
        findings = results.get('findings', [])
        base_url = session.get('base_url', 'N/A')
        
        # Helper function to clean and format evidence
        def clean_evidence(finding):
            """Clean up evidence text for better display"""
            evidence = finding.get('evidence', '')
            if isinstance(evidence, str):
                # Remove excessive unicode escapes and format lines
                evidence = evidence.replace('\\n', '\n')
                evidence = evidence.replace('\\u', '')
                # Limit length
                if len(evidence) > 1500:
                    evidence = evidence[:1500] + '\n\n... (truncated for readability)'
            return evidence
        
        # Phân loại findings
        rbac_findings = []
        hpe_findings = []
        info_findings = []  # For TEST_SKIPPED and other INFO level findings
        
        for finding in findings:
            finding_type = finding.get('type', '').upper()
            severity = finding.get('severity', '').upper()
            
            # 🔍 FILTER: Bỏ qua FALSE POSITIVE IDOR (public API)
            # Nếu owner_response == attacker_response → KHÔNG PHẢI LỖ HỔNG
            if 'IDOR' in finding_type:
                evidence = finding.get('evidence', {})
                owner_resp = evidence.get('owner_response', {})
                attacker_resp = evidence.get('attacker_response', {})
                
                # So sánh owner và attacker response
                if owner_resp and attacker_resp:
                    # Nếu giống nhau hoặc cả 2 đều trống → Public API, không phải lỗ hổng
                    owner_data = owner_resp.get('data', {})
                    attacker_data = attacker_resp.get('data', {})
                    
                    # Check if both are empty or identical
                    if owner_data == attacker_data:
                        logger.info(f"⚠️  Filtered FALSE POSITIVE IDOR: {finding.get('endpoint', 'Unknown')} - Public API (owner == attacker)")
                        continue  # Skip this finding - it's a false positive
            
            # INFO/WARNING: Test skipped, configuration issues
            if finding_type == 'TEST_SKIPPED' or severity == 'INFO' or severity == 'WARNING':
                info_findings.append(finding)
            # HPE: Horizontal Privilege Escalation (IDOR)
            elif 'IDOR' in finding_type or 'HORIZONTAL' in finding_type.upper():
                # Clean up evidence for better display
                if finding.get('evidence'):
                    finding['evidence'] = clean_evidence(finding)
                
                # Create clean summary for HPE findings
                endpoint = finding.get('endpoint', '')
                details = finding.get('details', {})
                
                # Detect if it's resume or company test
                if 'resume' in endpoint.lower():
                    # User Resume HPE test
                    finding['evidence_summary'] = f"""
🎯 Attack: user1 → user2
📌 Target: Resume ID {details.get('victim_resume_id', 'N/A')}
🔴 Result: HTTP {details.get('actual_status', 'N/A')} (Expected: 403)
⚠️ Impact: Attacker can modify victim's resume data
                    """.strip()
                elif 'company' in endpoint.lower() or 'companies' in endpoint.lower():
                    # HR Company HPE test
                    finding['evidence_summary'] = f"""
🎯 Attack: hr1 → hr2
📌 Target: Company ID {details.get('victim_company_id', 'N/A')}
🔴 Result: HTTP {details.get('actual_status', 'N/A')} (Expected: 403)
⚠️ Impact: Attacker can modify victim's company data
                    """.strip()
                else:
                    # Generic HPE
                    finding['evidence_summary'] = f"""
🎯 Attack: {details.get('attacker_user', 'N/A')} → {details.get('victim_user', 'N/A')}
🔴 Result: HTTP {details.get('actual_status', 'N/A')} (Expected: 403)
⚠️ Impact: Horizontal Privilege Escalation detected
                    """.strip()
                
                hpe_findings.append(finding)
            # RBAC: Authorization bypass
            elif 'AUTHORIZATION' in finding_type or 'RBAC' in finding_type:
                # Clean up evidence
                if finding.get('evidence'):
                    finding['evidence'] = clean_evidence(finding)
                rbac_findings.append(finding)
            # Fallback: phân loại theo severity
            elif severity == 'CRITICAL':
                if finding.get('evidence'):
                    finding['evidence'] = clean_evidence(finding)
                hpe_findings.append(finding)
            elif severity == 'HIGH':
                if finding.get('evidence'):
                    finding['evidence'] = clean_evidence(finding)
                rbac_findings.append(finding)
        
        # Đếm số endpoints được test
        tested_endpoints = set()
        for finding in findings:
            endpoint = f"{finding.get('method', '')} {finding.get('path', '')}"
            tested_endpoints.add(endpoint)
        
        return render_template(
            'web_findings.html',
            session_id=session_id,
            base_url=base_url,
            timestamp=datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            rbac_findings=rbac_findings,
            hpe_findings=hpe_findings,
            info_findings=info_findings,
            rbac_count=len(rbac_findings),
            hpe_count=len(hpe_findings),
            info_count=len(info_findings),
            total_endpoints=len(tested_endpoints)
        )
    except Exception as e:
        logging.error(f"View findings error: {str(e)}")
        logging.error(traceback.format_exc())
        return render_template_string(
            f'<h1>Lỗi: {str(e)}</h1><a href="/">Quay lại</a>'
        )


@app.route('/api/sessions', methods=['GET'])
def list_sessions():
    """List all available sessions"""
    try:
        sessions_list = []
        for session_id, session_data in test_sessions.items():
            session_info = {
                'session_id': session_id,
                'created_at': session_data.get('created_at', 'N/A'),
                'has_results': 'results' in session_data,
                'endpoint_count': len(session_data.get('endpoints', [])),
                'spec_file': os.path.basename(session_data.get('spec_file', 'Unknown'))
            }
            if 'results' in session_data:
                results = session_data['results']
                session_info['findings_count'] = len(results.get('findings', []))
                session_info['timestamp'] = results.get('timestamp', 'N/A')
            sessions_list.append(session_info)
        
        # Sort by created_at descending
        sessions_list.sort(key=lambda x: x.get('created_at', ''), reverse=True)
        
        return jsonify({'sessions': sessions_list}), 200
    except Exception as e:
        logger.error(f"Error listing sessions: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/sessions/<session_id>', methods=['DELETE'])
def delete_session_endpoint(session_id):
    """Delete a session"""
    try:
        if session_id not in test_sessions:
            return jsonify({'error': 'Session không tồn tại'}), 404
        
        if delete_session(session_id):
            return jsonify({'message': 'Session đã được xóa thành công'}), 200
        else:
            return jsonify({'error': 'Không thể xóa session'}), 500
    except Exception as e:
        logger.error(f"Error deleting session: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/health')
def health():
    """Health check endpoint"""
    return jsonify({'status': 'ok', 'version': '2.0'}), 200


if __name__ == '__main__':
    print("=" * 60)
    print("API Security Tester - Web Interface")
    print("=" * 60)
    print(f"Server starting at http://127.0.0.1:5000")
    print("Upload your OpenAPI spec and start testing!")
    print("=" * 60)
    
    # Load existing sessions from disk
    load_all_sessions()
    print(f"Loaded {len(test_sessions)} saved sessions")
    print("=" * 60)
    
    app.run(debug=True, host='0.0.0.0', port=5000)
