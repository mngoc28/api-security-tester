"""
Enhanced authentication testing module
Includes tests for Account Enumeration, Default Credentials, Password Reset, etc.
"""
from typing import Dict, List, Any
import logging
import time
from .http_client import send_request

logger = logging.getLogger(__name__)

# Common default credentials
DEFAULT_CREDENTIALS = [
    ("admin", "admin"),
    ("admin", "password"),
    ("admin", "123456"),
    ("administrator", "administrator"),
    ("root", "root"),
    ("root", "password"),
    ("test", "test"),
    ("user", "user"),
    ("demo", "demo"),
]


def test_account_enumeration(base_url: str, login_endpoint: str = "/api/v1/auth/login") -> List[Dict[str, Any]]:
    """
    Test for account enumeration vulnerability
    Different error messages reveal if username exists
    """
    findings = []
    full_url = f"{base_url.rstrip('/')}{login_endpoint}"
    
    logger.info("Testing for Account Enumeration vulnerability")
    
    test_users = [
        "nonexistent_user_12345@test.com",
        "admin@gmail.com",  # Likely exists
    ]
    
    responses = []
    for username in test_users:
        payload = {"email": username, "password": "wrongpassword123"}
        try:
            resp = send_request("POST", full_url, json=payload)
            responses.append({
                "username": username,
                "status": resp.status_code,
                "body": resp.text,
                "length": len(resp.text)
            })
            time.sleep(0.3)
        except Exception as e:
            logger.debug(f"Error testing account enumeration for {username}: {e}")
    
    # Compare responses
    if len(responses) == 2:
        resp1, resp2 = responses
        
        # Check for different error messages
        if resp1["body"] != resp2["body"] or resp1["status"] != resp2["status"]:
            findings.append({
                'vulnerability': 'Username Enumeration',
                'type': 'Account Enumeration',
                'severity': 'MEDIUM',
                'endpoint': login_endpoint,
                'method': 'POST',
                'role': 'Unauthenticated attacker',
                'expected': 'Same generic error for valid and invalid usernames',
                'actual': f'Different responses: Status {resp1["status"]} vs {resp2["status"]} or different messages',
                'evidence': f"Valid user: HTTP {resp2['status']}, Invalid user: HTTP {resp1['status']}",
                'details': {
                    'nonexistent_user': {
                        'status': resp1["status"],
                        'message': resp1["body"][:200]
                    },
                    'existing_user': {
                        'status': resp2["status"],
                        'message': resp2["body"][:200]
                    }
                },
                'description': f'Username enumeration vulnerability detected. '
                             f'The application returns different responses (HTTP {resp1["status"]} vs {resp2["status"]}) '
                             f'for existing vs non-existing usernames, allowing attackers to enumerate valid accounts for targeted attacks.',
                'remediation': 'Return identical generic error messages ("Invalid credentials") for both valid and invalid usernames. '
                             'Ensure response time and HTTP status codes are consistent. Consider rate limiting.'
            })
            logger.warning("🚨 Account Enumeration vulnerability found")
    
    return findings


def test_default_credentials(base_url: str, login_endpoint: str = "/api/v1/auth/login") -> List[Dict[str, Any]]:
    """
    Test for default credentials
    """
    findings = []
    full_url = f"{base_url.rstrip('/')}{login_endpoint}"
    
    logger.info("Testing for Default Credentials")
    
    for username, password in DEFAULT_CREDENTIALS:
        payload_variants = [
            {"username": username, "password": password},
            {"email": username, "password": password},
        ]
        
        for payload in payload_variants:
            try:
                resp = send_request("POST", full_url, json=payload)
                
                if resp.status_code in [200, 201]:
                    # Check if response contains token
                    if "token" in resp.text.lower() or "jwt" in resp.text.lower():
                        findings.append({
                            'vulnerability': 'Default Credentials Accepted',
                            'type': 'Default Credentials',
                            'severity': 'CRITICAL',
                            'endpoint': login_endpoint,
                            'method': 'POST',
                            'role': 'Unauthenticated attacker',
                            'expected': 'Default credentials should be rejected or changed',
                            'actual': f'Login successful with {username}:{password}',
                            'credentials': f"{username}:{password}",
                            'evidence': f"Authentication succeeded with default credentials: {username}/{password}",
                            'description': f"CRITICAL: Application accepts default credentials: {username}/{password}. "
                                         f"Anyone can login with these widely-known credentials. System is completely compromised.",
                            'remediation': 'IMMEDIATE ACTION: Change all default passwords. Force password change on first login. '
                                         'Implement account lockout. Never ship with default credentials (admin/admin, admin/password, etc.).'
                        })
                        logger.warning(f"🚨 Default credentials found: {username}/{password}")
                        return findings  # Stop after finding one
                
                time.sleep(0.3)
            except Exception as e:
                logger.debug(f"Error testing default credentials {username}/{password}: {e}")
    
    return findings


def test_password_reset_bypass(base_url: str, reset_endpoint: str = "/api/v1/auth/reset-password") -> List[Dict[str, Any]]:
    """
    Test for password reset vulnerabilities
    """
    findings = []
    full_url = f"{base_url.rstrip('/')}{reset_endpoint}"
    
    logger.info("Testing Password Reset functionality")
    
    # Test 1: Reset without verification
    try:
        payload = {
            "email": "victim@test.com",
            "newPassword": "hacked123"
        }
        resp = send_request("POST", full_url, json=payload)
        
        if resp.status_code in [200, 201]:
            findings.append({
                'type': 'Password Reset Without Verification',
                'severity': 'CRITICAL',
                'endpoint': reset_endpoint,
                'method': 'POST',
                'evidence': f"Password reset successful without verification token",
                'description': 'Password reset endpoint allows changing password without verification token or OTP. '
                             'Attacker can reset any user\'s password.',
                'remediation': 'Require verification token sent to email. '
                             'Implement rate limiting. Add CAPTCHA.'
            })
            logger.warning("🚨 Password Reset without verification found")
    except Exception as e:
        logger.debug(f"Error testing password reset: {e}")
    
    # Test 2: Predictable reset token
    try:
        payload = {"email": "test@test.com"}
        resp = send_request("POST", full_url, json=payload)
        
        if resp.status_code in [200, 201]:
            # Check response for token
            if "token" in resp.text.lower():
                try:
                    import json
                    data = json.loads(resp.text)
                    token = data.get("token", "")
                    
                    # Check if token is simple/predictable
                    if len(token) < 20 or token.isdigit():
                        findings.append({
                            'type': 'Predictable Reset Token',
                            'severity': 'HIGH',
                            'endpoint': reset_endpoint,
                            'method': 'POST',
                            'evidence': f"Reset token is short or predictable: {token}",
                            'description': 'Password reset token is weak and potentially predictable.',
                            'remediation': 'Use cryptographically secure random tokens (at least 32 bytes). '
                                         'Set short expiration time.'
                        })
                        logger.warning("🚨 Predictable reset token found")
                except:
                    pass
    except Exception as e:
        logger.debug(f"Error testing reset token: {e}")
    
    return findings


def test_missing_logout(base_url: str, token: str, logout_endpoint: str = "/api/v1/auth/logout") -> List[Dict[str, Any]]:
    """
    Test for missing logout mechanism
    """
    findings = []
    
    logger.info("Testing Logout mechanism")
    
    # Test if logout endpoint exists
    full_url = f"{base_url.rstrip('/')}{logout_endpoint}"
    headers = {"Authorization": f"Bearer {token}"}
    
    try:
        resp = send_request("POST", full_url, headers=headers)
        
        if resp.status_code == 404:
            findings.append({
                'type': 'Missing Logout Mechanism',
                'severity': 'MEDIUM',
                'endpoint': logout_endpoint,
                'method': 'POST',
                'evidence': f"Logout endpoint returns 404",
                'description': 'Application does not provide logout functionality. '
                             'JWT tokens cannot be revoked before expiration.',
                'remediation': 'Implement token blacklist or use short-lived tokens with refresh tokens.'
            })
            logger.warning("🚨 Missing logout mechanism")
    except Exception as e:
        logger.debug(f"Error testing logout: {e}")
    
    # Test if token still works after logout
    try:
        # Try logout
        resp = send_request("POST", full_url, headers=headers)
        
        if resp.status_code in [200, 201, 204]:
            # Try using token again
            test_endpoint = f"{base_url.rstrip('/')}/api/v1/users"
            resp2 = send_request("GET", test_endpoint, headers=headers)
            
            if resp2.status_code in [200]:
                findings.append({
                    'type': 'Token Not Invalidated After Logout',
                    'severity': 'HIGH',
                    'endpoint': logout_endpoint,
                    'method': 'POST',
                    'evidence': f"Token still valid after logout",
                    'description': 'JWT token remains valid even after logout. '
                                 'Tokens cannot be revoked.',
                    'remediation': 'Implement token blacklist or revocation mechanism.'
                })
                logger.warning("🚨 Token not invalidated after logout")
    except Exception as e:
        logger.debug(f"Error testing token after logout: {e}")
    
    return findings


def test_timing_attack(base_url: str, login_endpoint: str = "/api/v1/auth/login") -> List[Dict[str, Any]]:
    """
    Test for timing attack vulnerability in password verification
    """
    findings = []
    full_url = f"{base_url.rstrip('/')}{login_endpoint}"
    
    logger.info("Testing for Timing Attack vulnerability")
    
    # Test with correct username, wrong password
    payloads = [
        {"email": "admin@gmail.com", "password": "wrongpassword"},  # Correct user
        {"email": "nonexistent@test.com", "password": "wrongpassword"},  # Wrong user
    ]
    
    timings = []
    for payload in payloads:
        try:
            start = time.time()
            resp = send_request("POST", full_url, json=payload)
            elapsed = time.time() - start
            timings.append(elapsed)
        except:
            pass
    
    # If timing difference > 100ms, might be vulnerable
    if len(timings) == 2 and abs(timings[0] - timings[1]) > 0.1:
        findings.append({
            'type': 'Timing Attack Vulnerability',
            'severity': 'LOW',
            'endpoint': login_endpoint,
            'method': 'POST',
            'evidence': f"Response time difference: {abs(timings[0] - timings[1]):.3f}s",
            'description': 'Login endpoint shows timing differences that could reveal valid usernames.',
            'remediation': 'Use constant-time password comparison. Add random delays.'
        })
        logger.warning("🚨 Timing attack vulnerability detected")
    
    return findings


def comprehensive_advanced_auth_tests(base_url: str, token: str = None) -> List[Dict[str, Any]]:
    """
    Run all advanced authentication tests
    """
    all_findings = []
    
    logger.info("Starting comprehensive advanced authentication tests")
    
    # Test 1: Account Enumeration
    enum_findings = test_account_enumeration(base_url)
    all_findings.extend(enum_findings)
    
    # Test 2: Default Credentials
    default_findings = test_default_credentials(base_url)
    all_findings.extend(default_findings)
    
    # Test 3: Password Reset Bypass
    reset_findings = test_password_reset_bypass(base_url)
    all_findings.extend(reset_findings)
    
    # Test 4: Missing Logout (requires token)
    if token:
        logout_findings = test_missing_logout(base_url, token)
        all_findings.extend(logout_findings)
    
    # Test 5: Timing Attack
    timing_findings = test_timing_attack(base_url)
    all_findings.extend(timing_findings)
    
    logger.info(f"Advanced auth tests completed. Found {len(all_findings)} vulnerabilities")
    return all_findings
