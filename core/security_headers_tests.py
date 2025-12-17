"""
Security Headers and Information Disclosure detection module
Tests for missing security headers, sensitive data exposure
"""
from typing import Dict, List, Any
import logging
import re
from .http_client import send_request

logger = logging.getLogger(__name__)

# Security headers that should be present
REQUIRED_SECURITY_HEADERS = {
    'X-Frame-Options': ['DENY', 'SAMEORIGIN'],
    'X-Content-Type-Options': ['nosniff'],
    'X-XSS-Protection': ['1; mode=block', '0'],  # 0 is also acceptable (CSP preferred)
    'Strict-Transport-Security': ['max-age='],
    'Content-Security-Policy': ['default-src'],
    'X-Permitted-Cross-Domain-Policies': ['none', 'master-only'],
}

# Sensitive data patterns
SENSITIVE_PATTERNS = {
    'api_key': r'api[_-]?key[\"\']?\s*[:=]\s*[\"\']?([a-zA-Z0-9]{20,})',
    'secret': r'secret[\"\']?\s*[:=]\s*[\"\']?([a-zA-Z0-9]{20,})',
    'password': r'password[\"\']?\s*[:=]\s*[\"\']?([^\s\"\']+)',
    'jwt_secret': r'jwt[_-]?secret[\"\']?\s*[:=]\s*[\"\']?([a-zA-Z0-9]{10,})',
    'database_url': r'(mongodb|mysql|postgresql|redis)://[^\s\"\']+',
    'aws_key': r'AKIA[0-9A-Z]{16}',
    'private_key': r'-----BEGIN (RSA |EC |DSA )?PRIVATE KEY-----',
    'email': r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}',
    'credit_card': r'\b\d{4}[\s-]?\d{4}[\s-]?\d{4}[\s-]?\d{4}\b',
    'ssn': r'\b\d{3}-\d{2}-\d{4}\b',
}

# Error disclosure patterns
ERROR_PATTERNS = {
    'stack_trace': [
        'at java.',
        'at org.',
        'at com.',
        'Exception in thread',
        'Traceback (most recent call last)',
        'File "/',
        'line [0-9]+',
    ],
    'database_error': [
        'SQLException',
        'ORA-',
        'mysql_',
        'PostgreSQL',
        'SQLite',
        'JDBC',
    ],
    'framework_error': [
        'Spring Framework',
        'Hibernate',
        'Tomcat',
        'Express.js',
        'Django',
    ],
    'internal_path': [
        'C:\\',
        '/home/',
        '/usr/',
        '/var/',
        'file:///',
    ]
}


def test_security_headers(endpoint: str, token: str = None) -> List[Dict[str, Any]]:
    """
    Test for missing security headers
    """
    findings = []
    headers = {}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    
    logger.info(f"Testing Security Headers on {endpoint}")
    
    try:
        resp = send_request("GET", endpoint, headers=headers)
        response_headers = {k.lower(): v for k, v in resp.headers.items()}
        
        missing_headers = []
        
        for header_name, expected_values in REQUIRED_SECURITY_HEADERS.items():
            header_lower = header_name.lower()
            
            if header_lower not in response_headers:
                missing_headers.append(header_name)
            else:
                # Check if value is correct
                header_value = response_headers[header_lower]
                if not any(exp in header_value for exp in expected_values):
                    missing_headers.append(f"{header_name} (incorrect value)")
        
        if missing_headers:
            findings.append({
                'vulnerability': 'Missing Security Headers',
                'type': 'Missing Security Headers',
                'severity': 'MEDIUM',
                'endpoint': endpoint,
                'method': 'GET',
                'role': 'N/A - Server Configuration',
                'expected': 'All security headers should be present (X-Frame-Options, CSP, HSTS, etc.)',
                'actual': f'Missing {len(missing_headers)} critical headers',
                'evidence': f"Missing headers: {', '.join(missing_headers)}",
                'missing_headers': missing_headers,
                'description': f'Application is missing {len(missing_headers)} important security headers: {", ".join(missing_headers[:3])}. '
                             'These headers protect against common attacks like XSS, clickjacking, and content sniffing.',
                'remediation': 'Add all recommended security headers: X-Frame-Options, '
                             'X-Content-Type-Options, Content-Security-Policy, '
                             'Strict-Transport-Security, X-XSS-Protection.'
            })
            logger.warning(f"🚨 Missing security headers: {missing_headers}")
        
        # Check for information disclosure headers
        risky_headers = []
        for header_name, header_value in response_headers.items():
            if any(x in header_name for x in ['server', 'x-powered-by', 'x-aspnet-version']):
                risky_headers.append(f"{header_name}: {header_value}")
        
        if risky_headers:
            findings.append({
                'type': 'Information Disclosure via Headers',
                'severity': 'LOW',
                'endpoint': endpoint,
                'method': 'GET',
                'evidence': f"Risky headers found: {', '.join(risky_headers)}",
                'risky_headers': risky_headers,
                'description': 'Server reveals technology stack information through response headers. '
                             'This helps attackers identify vulnerabilities.',
                'remediation': 'Remove or obfuscate headers like Server, X-Powered-By, X-AspNet-Version.'
            })
            logger.warning(f"🚨 Information disclosure via headers")
        
    except Exception as e:
        logger.debug(f"Error testing security headers: {e}")
    
    return findings


def test_sensitive_data_exposure(endpoint: str, token: str = None, method: str = "GET") -> List[Dict[str, Any]]:
    """
    Test for sensitive data exposure in responses
    """
    findings = []
    headers = {}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    
    logger.info(f"Testing Sensitive Data Exposure on {endpoint}")
    
    try:
        resp = send_request(method, endpoint, headers=headers)
        response_text = resp.text
        
        exposed_data = []
        
        # Check for sensitive patterns
        for data_type, pattern in SENSITIVE_PATTERNS.items():
            matches = re.findall(pattern, response_text, re.IGNORECASE)
            if matches:
                # Don't include full matched values (security concern)
                exposed_data.append({
                    'type': data_type,
                    'count': len(matches),
                    'sample': matches[0][:10] + '...' if matches[0] else ''
                })
        
        if exposed_data:
            data_types_str = ", ".join([item['type'] for item in exposed_data])
            details_str = "; ".join([f"{item['type']}: {item['count']} occurrences (sample: {item['sample']})" for item in exposed_data])
            findings.append({
                'vulnerability': 'Sensitive Data Exposure',
                'type': 'Sensitive Data Exposure',
                'severity': 'CRITICAL',
                'endpoint': endpoint,
                'method': method,
                'role': 'Any authenticated user',
                'expected': 'Sensitive data should be filtered or encrypted',
                'actual': f'Response exposes: {data_types_str}',
                'evidence': f"Exposed data types: {details_str}",
                'exposed_data_types': [item['type'] for item in exposed_data],
                'details': exposed_data,
                'description': f'Response contains sensitive data: {data_types_str}. '
                             f'This is a critical security issue. Found {sum(item["count"] for item in exposed_data)} total exposures.',
                'remediation': 'Remove sensitive data from API responses. '
                             'Filter output to only include necessary fields. '
                             'Use field-level encryption for sensitive data.'
            })
            logger.warning(f"🚨 Sensitive data exposure found: {[item['type'] for item in exposed_data]}")
        
    except Exception as e:
        logger.debug(f"Error testing sensitive data exposure: {e}")
    
    return findings


def test_error_disclosure(endpoint: str, token: str = None) -> List[Dict[str, Any]]:
    """
    Test for error message disclosure (stack traces, internal paths)
    """
    findings = []
    headers = {}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    
    logger.info(f"Testing Error Disclosure on {endpoint}")
    
    # Trigger errors with malformed requests
    error_triggers = [
        {"params": {"id": "invalid_id_format"}},
        {"params": {"id": "999999999"}},
        {"json": {"invalid": "data"}},
    ]
    
    for trigger in error_triggers:
        try:
            resp = send_request(
                "GET", 
                endpoint, 
                headers=headers,
                params=trigger.get("params"),
                json=trigger.get("json")
            )
            
            # Check for error disclosure patterns
            if resp.status_code >= 400:
                response_text = resp.text.lower()
                
                disclosed_info = []
                for error_type, patterns in ERROR_PATTERNS.items():
                    for pattern in patterns:
                        if pattern.lower() in response_text:
                            disclosed_info.append(error_type)
                            break
                
                if disclosed_info:
                    findings.append({
                        'type': 'Error Message Disclosure',
                        'severity': 'MEDIUM',
                        'endpoint': endpoint,
                        'method': 'GET',
                        'trigger': trigger,
                        'evidence': f"Detailed error information disclosed: {', '.join(set(disclosed_info))}",
                        'disclosed_info': list(set(disclosed_info)),
                        'description': 'Error responses contain detailed internal information like stack traces, '
                                     'database errors, or internal paths. This helps attackers understand system architecture.',
                        'remediation': 'Return generic error messages to users. '
                                     'Log detailed errors internally only. '
                                     'Use custom error pages.'
                    })
                    logger.warning(f"🚨 Error disclosure found: {disclosed_info}")
                    break  # Don't need to test more triggers
                    
        except Exception as e:
            logger.debug(f"Error testing error disclosure: {e}")
    
    return findings


def test_cors_misconfiguration(endpoint: str) -> List[Dict[str, Any]]:
    """
    Test for CORS misconfiguration (complementary to cors_checker.py)
    """
    findings = []
    
    logger.info(f"Testing CORS Misconfiguration on {endpoint}")
    
    # Test with various origins
    test_origins = [
        "https://evil.com",
        "https://attacker.com",
        "null",
    ]
    
    for origin in test_origins:
        try:
            headers = {"Origin": origin}
            resp = send_request("GET", endpoint, headers=headers)
            
            cors_header = resp.headers.get("Access-Control-Allow-Origin", "")
            credentials_header = resp.headers.get("Access-Control-Allow-Credentials", "")
            
            # Check for reflected origin
            if cors_header == origin:
                findings.append({
                    'type': 'CORS Misconfiguration - Reflected Origin',
                    'severity': 'HIGH',
                    'endpoint': endpoint,
                    'method': 'GET',
                    'evidence': f"Origin '{origin}' is reflected in Access-Control-Allow-Origin",
                    'description': 'CORS policy reflects the Origin header, allowing any domain to access the API. '
                                 'Combined with credentials, this is a critical vulnerability.',
                    'remediation': 'Use a whitelist of allowed origins. Never reflect Origin header.'
                })
                logger.warning(f"🚨 CORS reflected origin: {origin}")
                break
                
        except Exception as e:
            logger.debug(f"Error testing CORS: {e}")
    
    return findings


def comprehensive_security_headers_tests(endpoints: List[str], token: str = None) -> List[Dict[str, Any]]:
    """
    Run comprehensive security headers and information disclosure tests
    """
    all_findings = []
    
    logger.info(f"Starting comprehensive security headers tests on {len(endpoints)} endpoints")
    
    # Test security headers on main endpoint
    if endpoints:
        main_endpoint = endpoints[0]
        header_findings = test_security_headers(main_endpoint, token)
        all_findings.extend(header_findings)
    
    # Test sensitive data exposure on all endpoints
    for endpoint in endpoints[:5]:  # Test first 5 endpoints to avoid too many requests
        sensitive_findings = test_sensitive_data_exposure(endpoint, token)
        all_findings.extend(sensitive_findings)
        
        error_findings = test_error_disclosure(endpoint, token)
        all_findings.extend(error_findings)
        
        cors_findings = test_cors_misconfiguration(endpoint)
        all_findings.extend(cors_findings)
    
    logger.info(f"Security headers tests completed. Found {len(all_findings)} vulnerabilities")
    return all_findings
