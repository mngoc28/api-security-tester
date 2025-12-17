"""
Rate Limiting and Account Lockout detection module
Tests for missing rate limiting, brute force protection, account lockout
"""
from typing import Dict, List, Any
import logging
import time
from .http_client import send_request

logger = logging.getLogger(__name__)


def test_login_rate_limiting(base_url: str, login_endpoint: str = "/api/v1/auth/login") -> List[Dict[str, Any]]:
    """
    Test for missing rate limiting on login endpoint
    """
    findings = []
    full_url = f"{base_url.rstrip('/')}{login_endpoint}"
    
    logger.info("Testing Rate Limiting on login endpoint")
    
    # Attempt multiple rapid login requests
    num_attempts = 20
    successful_attempts = 0
    start_time = time.time()
    
    for i in range(num_attempts):
        payload = {"email": "test@test.com", "password": f"wrongpass{i}"}
        try:
            resp = send_request("POST", full_url, json=payload)
            
            # Count non-429 responses as successful (not rate limited)
            if resp.status_code != 429:
                successful_attempts += 1
        except Exception as e:
            logger.debug(f"Error during rate limit test: {e}")
    
    elapsed = time.time() - start_time
    
    # If more than 10 attempts succeeded without rate limiting, it's vulnerable
    if successful_attempts > 10:
        findings.append({
            'type': 'No Rate Limiting',
            'severity': 'HIGH',
            'endpoint': login_endpoint,
            'method': 'POST',
            'evidence': f"{successful_attempts}/{num_attempts} login attempts succeeded without rate limiting",
            'details': {
                'total_attempts': num_attempts,
                'successful_attempts': successful_attempts,
                'time_elapsed': f"{elapsed:.2f}s",
                'requests_per_second': f"{num_attempts/elapsed:.2f}"
            },
            'description': f'Login endpoint allows {successful_attempts} rapid authentication attempts '
                         f'without rate limiting. This enables brute force attacks.',
            'remediation': 'Implement rate limiting (e.g., 5 attempts per minute). '
                         'Use progressive delays. Consider CAPTCHA after failed attempts.'
        })
        logger.warning(f"🚨 No rate limiting found - {successful_attempts} attempts succeeded")
    
    return findings


def test_account_lockout(base_url: str, login_endpoint: str = "/api/v1/auth/login") -> List[Dict[str, Any]]:
    """
    Test for missing account lockout mechanism
    """
    findings = []
    full_url = f"{base_url.rstrip('/')}{login_endpoint}"
    
    logger.info("Testing Account Lockout mechanism")
    
    # Try multiple failed logins with same username
    test_user = "lockout_test@test.com"
    num_attempts = 15
    responses = []
    
    for i in range(num_attempts):
        payload = {"email": test_user, "password": f"wrongpassword{i}"}
        try:
            resp = send_request("POST", full_url, json=payload)
            responses.append(resp.status_code)
            time.sleep(0.1)  # Small delay
        except Exception as e:
            logger.debug(f"Error during account lockout test: {e}")
    
    # Check if account was locked (should see 423 or different error after several attempts)
    unique_statuses = set(responses)
    
    # If all responses are 401 (or same error), account is NOT locked
    if len(unique_statuses) == 1 and 401 in unique_statuses:
        findings.append({
            'vulnerability': 'No Account Lockout Mechanism',
            'type': 'No Account Lockout',
            'severity': 'MEDIUM',
            'endpoint': login_endpoint,
            'method': 'POST',
            'role': 'Unauthenticated attacker',
            'expected': 'Account should be locked after 5-10 failed attempts',
            'actual': f'{num_attempts} failed login attempts, no lockout triggered',
            'evidence': f"{num_attempts} consecutive failed login attempts did not trigger account lockout (all returned HTTP {responses[0]})",
            'details': {
                'attempts': num_attempts,
                'responses': f"All returned {responses[0]}",
                'test_account': test_user
            },
            'description': f'No account lockout mechanism detected. Account remains accessible after {num_attempts} consecutive failed login attempts. '
                         f'This enables unlimited brute force attacks to guess passwords.',
            'remediation': 'Implement account lockout after N failed attempts (recommended: 5 attempts). '
                         'Lock duration: 15-30 minutes or require CAPTCHA. Send email notification to account owner. '
                         'Consider progressive delays (1s, 5s, 30s, etc.).'
        })
        logger.warning(f"🚨 No account lockout mechanism found")
    
    return findings


def test_api_rate_limiting(endpoint: str, token: str, method: str = "GET") -> List[Dict[str, Any]]:
    """
    Test for missing rate limiting on API endpoints
    """
    findings = []
    headers = {"Authorization": f"Bearer {token}"}
    
    logger.info(f"Testing Rate Limiting on {endpoint}")
    
    # Make rapid requests
    num_requests = 50
    successful_requests = 0
    start_time = time.time()
    
    for i in range(num_requests):
        try:
            resp = send_request(method, endpoint, headers=headers)
            
            if resp.status_code != 429:  # 429 = Too Many Requests
                successful_requests += 1
        except Exception as e:
            logger.debug(f"Error during API rate limit test: {e}")
    
    elapsed = time.time() - start_time
    
    # If more than 30 requests succeeded, likely no rate limiting
    if successful_requests > 30:
        findings.append({
            'vulnerability': 'No Rate Limiting',
            'type': 'No API Rate Limiting',
            'severity': 'MEDIUM',
            'endpoint': endpoint,
            'method': method,
            'role': 'Any authenticated user',
            'expected': 'API should limit requests to prevent abuse (e.g., 100 requests/minute)',
            'actual': f'{successful_requests} rapid requests accepted in {elapsed:.1f}s ({num_requests/elapsed:.1f} req/s)',
            'evidence': f"{successful_requests}/{num_requests} requests succeeded without rate limiting (Speed: {num_requests/elapsed:.1f} req/s)",
            'details': {
                'total_requests': num_requests,
                'successful_requests': successful_requests,
                'time_elapsed': f"{elapsed:.2f}s",
                'requests_per_second': f"{num_requests/elapsed:.2f}"
            },
            'description': f'API endpoint allows {successful_requests} rapid requests without rate limiting '
                         f'({num_requests/elapsed:.1f} requests/second). '
                         f'This can lead to DoS attacks, brute force, or resource exhaustion.',
            'remediation': 'Implement rate limiting per user/IP (e.g., 100 requests/minute). '
                         'Use token bucket or sliding window algorithm. Return 429 status code when limit exceeded.'
        })
        logger.warning(f"🚨 No API rate limiting found on {endpoint}")
    
    return findings


def test_password_reset_rate_limiting(base_url: str, reset_endpoint: str = "/api/v1/auth/reset-password") -> List[Dict[str, Any]]:
    """
    Test for missing rate limiting on password reset
    """
    findings = []
    full_url = f"{base_url.rstrip('/')}{reset_endpoint}"
    
    logger.info("Testing Rate Limiting on password reset endpoint")
    
    # Try multiple rapid password reset requests
    num_attempts = 15
    successful_attempts = 0
    
    for i in range(num_attempts):
        payload = {"email": "victim@test.com"}
        try:
            resp = send_request("POST", full_url, json=payload)
            
            if resp.status_code in [200, 201, 202] or resp.status_code != 429:
                successful_attempts += 1
            
            time.sleep(0.1)
        except Exception as e:
            logger.debug(f"Error during reset rate limit test: {e}")
    
    if successful_attempts > 10:
        findings.append({
            'type': 'No Rate Limiting on Password Reset',
            'severity': 'MEDIUM',
            'endpoint': reset_endpoint,
            'method': 'POST',
            'evidence': f"{successful_attempts}/{num_attempts} password reset requests succeeded",
            'description': f'Password reset endpoint allows {successful_attempts} rapid requests. '
                         f'Attacker can spam users with reset emails (email bombing).',
            'remediation': 'Implement strict rate limiting on password reset (e.g., 1 request per 5 minutes per email). '
                         'Add CAPTCHA.'
        })
        logger.warning(f"🚨 No rate limiting on password reset")
    
    return findings


def comprehensive_rate_limiting_tests(base_url: str, endpoints: List[str], token: str = None) -> List[Dict[str, Any]]:
    """
    Run comprehensive rate limiting tests
    """
    all_findings = []
    
    logger.info("Starting comprehensive rate limiting tests")
    
    # Test 1: Login Rate Limiting
    login_findings = test_login_rate_limiting(base_url)
    all_findings.extend(login_findings)
    
    # Test 2: Account Lockout
    lockout_findings = test_account_lockout(base_url)
    all_findings.extend(lockout_findings)
    
    # Test 3: Password Reset Rate Limiting
    reset_findings = test_password_reset_rate_limiting(base_url)
    all_findings.extend(reset_findings)
    
    # Test 4: API Endpoints Rate Limiting (if token provided)
    if token and endpoints:
        # Test a few critical endpoints
        critical_endpoints = [ep for ep in endpoints if any(x in ep for x in ['/users', '/profile', '/data'])][:3]
        
        for endpoint in critical_endpoints:
            api_findings = test_api_rate_limiting(endpoint, token, "GET")
            all_findings.extend(api_findings)
    
    logger.info(f"Rate limiting tests completed. Found {len(all_findings)} vulnerabilities")
    return all_findings
