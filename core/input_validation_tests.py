"""
Input Validation and Parameter Tampering detection module
Tests for missing validation, type confusion, boundary checks
"""
from typing import Dict, List, Any
import logging
from .http_client import send_request

logger = logging.getLogger(__name__)


def test_parameter_tampering(endpoint: str, token: str, method: str = "GET") -> List[Dict[str, Any]]:
    """
    Test for parameter tampering vulnerabilities
    """
    findings = []
    headers = {"Authorization": f"Bearer {token}"}
    
    logger.info(f"Testing Parameter Tampering on {endpoint}")
    
    # Test 1: Add extra parameters (Mass Assignment related)
    extra_params = {
        "isAdmin": "true",
        "role": "admin",
        "status": "active",
        "verified": "true",
        "premium": "true"
    }
    
    try:
        resp = send_request(method, endpoint, headers=headers, params=extra_params)
        
        if resp.status_code in [200, 201]:
            # Check if extra parameters had effect
            response_lower = resp.text.lower()
            if any(key.lower() in response_lower for key in extra_params.keys()):
                findings.append({
                    'vulnerability': 'Parameter Tampering / Mass Assignment',
                    'type': 'Parameter Tampering',
                    'severity': 'HIGH',
                    'endpoint': endpoint,
                    'method': method,
                    'role': 'Any authenticated user',
                    'expected': 'Only allowed parameters should be processed',
                    'actual': f'Extra security-critical parameters accepted: {", ".join(extra_params.keys())}',
                    'evidence': f"Extra parameters accepted: {', '.join(extra_params.keys())}",
                    'description': f'Endpoint accepts and processes additional security-critical parameters: {", ".join(extra_params.keys())}. '
                                 'This could lead to privilege escalation (isAdmin=true) or data manipulation.',
                    'remediation': 'Implement strict parameter allowlists using DTOs. Reject unexpected parameters. '
                                 'Never bind user input directly to model objects.'
                })
                logger.warning(f"🚨 Parameter Tampering vulnerability found")
    except Exception as e:
        logger.debug(f"Error testing parameter tampering: {e}")
    
    return findings


def test_type_confusion(endpoint: str, token: str, method: str = "GET") -> List[Dict[str, Any]]:
    """
    Test for type confusion vulnerabilities
    """
    findings = []
    headers = {"Authorization": f"Bearer {token}"}
    
    logger.info(f"Testing Type Confusion on {endpoint}")
    
    # Test with different data types
    test_params = [
        {"id": "string_instead_of_number"},
        {"id": ["array", "values"]},
        {"id": {"nested": "object"}},
        {"id": "true"},  # boolean as string
        {"id": "null"},
    ]
    
    for params in test_params:
        try:
            resp = send_request(method, endpoint, headers=headers, params=params)
            
            # Check for error disclosure
            if resp.status_code == 500:
                response_lower = resp.text.lower()
                if any(err in response_lower for err in ['exception', 'error', 'stack trace', 'at line']):
                    findings.append({
                        'type': 'Type Confusion / Error Disclosure',
                        'severity': 'MEDIUM',
                        'endpoint': endpoint,
                        'method': method,
                        'payload': params,
                        'evidence': f"Server error with detailed stack trace",
                        'description': 'Endpoint does not validate parameter types and exposes internal errors. '
                                     'Type confusion can lead to unexpected behavior or information disclosure.',
                        'remediation': 'Implement strict type validation. Return generic error messages.'
                    })
                    logger.warning(f"🚨 Type confusion vulnerability found")
                    break
        except Exception as e:
            logger.debug(f"Error testing type confusion: {e}")
    
    return findings


def test_boundary_validation(endpoint: str, token: str, method: str = "GET") -> List[Dict[str, Any]]:
    """
    Test for missing boundary validation
    """
    findings = []
    headers = {"Authorization": f"Bearer {token}"}
    
    logger.info(f"Testing Boundary Validation on {endpoint}")
    
    # Test extreme values
    boundary_tests = [
        {"id": "-1"},  # Negative
        {"id": "0"},   # Zero
        {"id": "999999999"},  # Very large
        {"id": "2147483648"},  # Integer overflow
        {"limit": "999999"},  # Large limit
        {"page": "-1"},  # Negative page
    ]
    
    for params in boundary_tests:
        try:
            resp = send_request(method, endpoint, headers=headers, params=params)
            
            # Check if negative/invalid values are accepted
            if resp.status_code in [200, 201]:
                if list(params.keys())[0] in ['id', 'page'] and int(list(params.values())[0]) < 0:
                    param_name = list(params.keys())[0]
                    param_value = list(params.values())[0]
                    findings.append({
                        'vulnerability': 'Missing Boundary Validation',
                        'type': 'Missing Boundary Validation',
                        'severity': 'MEDIUM',
                        'endpoint': endpoint,
                        'method': method,
                        'role': 'Any authenticated user',
                        'expected': f'{param_name} should be positive integer',
                        'actual': f'{param_name}={param_value} was accepted (negative value)',
                        'payload': params,
                        'evidence': f"Endpoint accepts negative value: {param_name}={param_value}",
                        'description': f'Endpoint does not validate boundary values for "{param_name}" parameter. '
                                     f'Negative value ({param_value}) was accepted, which may cause unexpected behavior or security issues.',
                        'remediation': f'Implement min/max value validation for "{param_name}". Ensure {param_name} >= 0. Reject invalid ranges.'
                    })
                    logger.warning(f"🚨 Missing boundary validation found")
                    break
        except Exception as e:
            logger.debug(f"Error testing boundary validation: {e}")
    
    return findings


def test_missing_input_validation(endpoint: str, token: str, method: str = "POST") -> List[Dict[str, Any]]:
    """
    Test for missing input validation
    """
    findings = []
    headers = {"Authorization": f"Bearer {token}"}
    
    logger.info(f"Testing Missing Input Validation on {endpoint}")
    
    # Test with various invalid inputs
    invalid_inputs = [
        {"email": "not-an-email"},  # Invalid email format
        {"url": "not-a-url"},  # Invalid URL
        {"phone": "abc123"},  # Invalid phone
        {"date": "invalid-date"},  # Invalid date
        {"age": "99999"},  # Unrealistic age
        {"name": "A" * 1000},  # Very long string
    ]
    
    for payload in invalid_inputs:
        try:
            resp = send_request(method, endpoint, headers=headers, json=payload)
            
            if resp.status_code in [200, 201]:
                findings.append({
                    'type': 'Missing Input Validation',
                    'severity': 'MEDIUM',
                    'endpoint': endpoint,
                    'method': method,
                    'payload': payload,
                    'evidence': f"Invalid input accepted",
                    'description': f'Endpoint accepts invalid input format: {list(payload.keys())[0]}. '
                                 f'Missing validation can lead to data integrity issues.',
                    'remediation': 'Implement comprehensive input validation. Use validation libraries.'
                })
                logger.warning(f"🚨 Missing input validation found for {list(payload.keys())[0]}")
                break
        except Exception as e:
            logger.debug(f"Error testing input validation: {e}")
    
    return findings


def test_null_byte_injection(endpoint: str, token: str) -> List[Dict[str, Any]]:
    """
    Test for null byte injection
    """
    findings = []
    headers = {"Authorization": f"Bearer {token}"}
    
    logger.info(f"Testing Null Byte Injection on {endpoint}")
    
    null_payloads = [
        {"file": "../../etc/passwd%00.jpg"},
        {"name": "admin\x00"},
        {"path": "safe/path\x00../../secret"},
    ]
    
    for params in null_payloads:
        try:
            resp = send_request("GET", endpoint, headers=headers, params=params)
            
            # Check if null byte bypassed validation
            if resp.status_code in [200, 201]:
                if "root:" in resp.text or "admin" in resp.text:
                    findings.append({
                        'type': 'Null Byte Injection',
                        'severity': 'HIGH',
                        'endpoint': endpoint,
                        'payload': params,
                        'evidence': f"Null byte bypassed validation",
                        'description': 'Null byte injection bypasses input validation. '
                                     'This can lead to path traversal or other attacks.',
                        'remediation': 'Strip null bytes from input. Use modern programming languages '
                                     'that handle null bytes securely.'
                    })
                    logger.warning(f"🚨 Null byte injection found")
                    break
        except Exception as e:
            logger.debug(f"Error testing null byte injection: {e}")
    
    return findings


def comprehensive_input_validation_tests(endpoints: List[str], token: str) -> List[Dict[str, Any]]:
    """
    Run comprehensive input validation tests
    """
    all_findings = []
    
    logger.info(f"Starting comprehensive input validation tests on {len(endpoints)} endpoints")
    
    for endpoint in endpoints:
        # Skip auth endpoints
        if any(x in endpoint.lower() for x in ['/login', '/register', '/auth', '/token']):
            continue
        
        # Test Parameter Tampering
        tampering_findings = test_parameter_tampering(endpoint, token, "GET")
        all_findings.extend(tampering_findings)
        
        # Test Type Confusion
        type_findings = test_type_confusion(endpoint, token, "GET")
        all_findings.extend(type_findings)
        
        # Test Boundary Validation
        boundary_findings = test_boundary_validation(endpoint, token, "GET")
        all_findings.extend(boundary_findings)
        
        # Test Missing Input Validation (on POST endpoints)
        if "POST" in endpoint or "/create" in endpoint or "/add" in endpoint:
            validation_findings = test_missing_input_validation(endpoint, token, "POST")
            all_findings.extend(validation_findings)
        
        # Test Null Byte Injection
        null_findings = test_null_byte_injection(endpoint, token)
        all_findings.extend(null_findings)
    
    logger.info(f"Input validation tests completed. Found {len(all_findings)} vulnerabilities")
    return all_findings
