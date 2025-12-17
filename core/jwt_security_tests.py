"""
Enhanced JWT Security Testing with Predictable Token Detection
"""
from typing import Dict, List, Any
import logging
import jwt
import time
import base64
import hashlib
from .http_client import send_request

logger = logging.getLogger(__name__)


def analyze_token_predictability(tokens: List[str]) -> List[Dict[str, Any]]:
    """
    Analyze multiple tokens to detect if they are predictable
    """
    findings = []
    
    if len(tokens) < 2:
        return findings
    
    logger.info(f"Analyzing {len(tokens)} tokens for predictability")
    
    # Decode tokens and analyze patterns
    decoded_tokens = []
    for token in tokens:
        try:
            # Decode without verification
            decoded = jwt.decode(token, options={"verify_signature": False})
            decoded_tokens.append(decoded)
        except Exception as e:
            logger.debug(f"Error decoding token: {e}")
    
    if len(decoded_tokens) < 2:
        return findings
    
    # Check for sequential user IDs
    user_ids = []
    for decoded in decoded_tokens:
        if 'userId' in decoded:
            user_ids.append(decoded['userId'])
        elif 'id' in decoded:
            user_ids.append(decoded['id'])
        elif 'sub' in decoded:
            user_ids.append(decoded['sub'])
    
    if len(user_ids) >= 2:
        try:
            # Check if IDs are sequential numbers
            numeric_ids = [int(uid) for uid in user_ids if str(uid).isdigit()]
            if len(numeric_ids) >= 2:
                differences = [numeric_ids[i+1] - numeric_ids[i] for i in range(len(numeric_ids)-1)]
                if all(d == differences[0] for d in differences) and differences[0] <= 10:
                    findings.append({
                        'vulnerability': 'Predictable JWT Token - Sequential User IDs',
                        'type': 'Predictable Token - Sequential User IDs',
                        'severity': 'MEDIUM',
                        'endpoint': 'JWT Token Analysis',
                        'method': 'N/A',
                        'role': 'Token structure analysis',
                        'expected': 'User IDs should be UUIDs or non-sequential',
                        'actual': f'Sequential user IDs detected: {numeric_ids[:5]}',
                        'evidence': f"User IDs follow sequential pattern: {numeric_ids[:5]} (increment: {differences[0]})",
                        'description': f'JWT tokens contain sequential user IDs ({numeric_ids[:5]}...). '
                                     f'Attacker can predict other users\' tokens by incrementing/decrementing user ID by {differences[0]}.',
                        'remediation': 'Use UUIDs (e.g., UUID4) instead of sequential IDs. '
                                     'Never expose internal database auto-increment IDs in JWT tokens.'
                    })
                    logger.warning(f"🚨 Sequential user IDs in tokens: {numeric_ids[:3]}")
        except:
            pass
    
    # Check for predictable timestamps
    issued_times = []
    for decoded in decoded_tokens:
        if 'iat' in decoded:
            issued_times.append(decoded['iat'])
    
    if len(issued_times) >= 2:
        # If tokens were issued at exact same time, might be using timestamp as seed
        if len(set(issued_times)) == 1:
            findings.append({
                'type': 'Predictable Token - Same Timestamp',
                'severity': 'MEDIUM',
                'evidence': f"Multiple tokens issued at same timestamp: {issued_times[0]}",
                'description': 'Multiple JWT tokens have identical timestamps. '
                             'If timestamp is used as random seed, tokens may be predictable.',
                'remediation': 'Use cryptographically secure random number generator. '
                             'Don\'t use timestamp as sole source of randomness.'
            })
            logger.warning(f"🚨 Multiple tokens with same timestamp")
    
    # Check token structure (simple tokens might be predictable)
    token_lengths = [len(token) for token in tokens]
    if all(length < 100 for length in token_lengths):
        findings.append({
            'type': 'Weak Token Structure',
            'severity': 'LOW',
            'evidence': f"Tokens are very short (avg {sum(token_lengths)/len(token_lengths):.0f} chars)",
            'description': 'JWT tokens are unusually short. This might indicate weak signing algorithm '
                         'or missing security claims.',
            'remediation': 'Ensure tokens include sufficient entropy and security claims (iat, exp, jti).'
        })
        logger.warning(f"🚨 Tokens are suspiciously short")
    
    return findings


def test_token_entropy(token: str) -> List[Dict[str, Any]]:
    """
    Test if token has sufficient entropy
    """
    findings = []
    
    logger.info("Testing token entropy")
    
    try:
        # Split token into parts
        parts = token.split('.')
        if len(parts) != 3:
            return findings
        
        # Check signature part
        signature = parts[2]
        
        # Calculate entropy
        if len(signature) > 0:
            # Simple entropy calculation
            unique_chars = len(set(signature))
            entropy_ratio = unique_chars / len(signature)
            
            if entropy_ratio < 0.3:  # Low entropy
                findings.append({
                    'type': 'Low Token Entropy',
                    'severity': 'MEDIUM',
                    'evidence': f"Token signature has low entropy ratio: {entropy_ratio:.2f}",
                    'description': 'JWT token signature has low entropy. '
                                 'Token might be predictable or using weak signing.',
                    'remediation': 'Use strong JWT secrets (min 32 bytes). '
                                 'Use secure signing algorithms (HS256, RS256).'
                })
                logger.warning(f"🚨 Low token entropy detected")
        
        # Decode and check for jti (JWT ID)
        decoded = jwt.decode(token, options={"verify_signature": False})
        
        if 'jti' not in decoded:
            findings.append({
                'type': 'Missing JWT ID (jti)',
                'severity': 'LOW',
                'evidence': "Token does not contain 'jti' claim",
                'description': 'JWT token is missing jti (JWT ID) claim. '
                             'This makes token tracking and revocation more difficult.',
                'remediation': 'Add jti claim with unique random value to each token.'
            })
            logger.warning("🚨 Missing jti claim in token")
        elif isinstance(decoded['jti'], (int, str)) and str(decoded['jti']).isdigit():
            # Check if jti is sequential
            findings.append({
                'type': 'Predictable JWT ID (jti)',
                'severity': 'MEDIUM',
                'evidence': f"jti appears to be sequential: {decoded['jti']}",
                'description': 'JWT ID (jti) uses sequential numbers. '
                             'Attacker can predict valid JWT IDs.',
                'remediation': 'Use UUID or cryptographically random values for jti.'
            })
            logger.warning(f"🚨 Sequential jti: {decoded['jti']}")
            
    except Exception as e:
        logger.debug(f"Error testing token entropy: {e}")
    
    return findings


def test_jwt_none_algorithm(endpoint: str, token: str) -> List[Dict[str, Any]]:
    """
    Test if API accepts JWT with 'none' algorithm
    """
    findings = []
    
    logger.info(f"Testing JWT None Algorithm bypass on {endpoint}")
    
    try:
        # Decode original token
        decoded = jwt.decode(token, options={"verify_signature": False})
        
        # Create token with 'none' algorithm
        header = {"alg": "none", "typ": "JWT"}
        
        # Encode without signature
        header_b64 = base64.urlsafe_b64encode(str(header).replace("'", '"').encode()).decode().rstrip('=')
        payload_b64 = base64.urlsafe_b64encode(str(decoded).replace("'", '"').encode()).decode().rstrip('=')
        none_token = f"{header_b64}.{payload_b64}."
        
        # Test with none token
        headers = {"Authorization": f"Bearer {none_token}"}
        resp = send_request("GET", endpoint, headers=headers)
        
        if resp.status_code in [200, 201]:
            findings.append({
                'type': 'JWT None Algorithm Accepted',
                'severity': 'CRITICAL',
                'endpoint': endpoint,
                'method': 'GET',
                'evidence': f"API accepted JWT with 'none' algorithm",
                'description': 'API accepts JWT tokens with "none" algorithm, allowing authentication bypass. '
                             'Attacker can create valid tokens without knowing the secret.',
                'remediation': 'Explicitly reject tokens with "none" algorithm. '
                             'Configure JWT library to require signing.'
            })
            logger.warning("🚨 JWT None Algorithm bypass successful!")
            
    except Exception as e:
        logger.debug(f"Error testing JWT none algorithm: {e}")
    
    return findings


def comprehensive_jwt_security_tests(endpoints: List[str], tokens: List[str]) -> List[Dict[str, Any]]:
    """
    Run comprehensive JWT security tests including predictability analysis
    """
    all_findings = []
    
    logger.info(f"Starting comprehensive JWT security tests with {len(tokens)} tokens")
    
    if not tokens:
        logger.warning("No tokens provided for JWT security tests")
        return all_findings
    
    # Test 1: Token Predictability
    if len(tokens) >= 2:
        predictability_findings = analyze_token_predictability(tokens)
        all_findings.extend(predictability_findings)
    
    # Test 2: Token Entropy
    entropy_findings = test_token_entropy(tokens[0])
    all_findings.extend(entropy_findings)
    
    # Test 3: JWT None Algorithm (on first endpoint)
    if endpoints and tokens:
        none_findings = test_jwt_none_algorithm(endpoints[0], tokens[0])
        all_findings.extend(none_findings)
    
    logger.info(f"JWT security tests completed. Found {len(all_findings)} vulnerabilities")
    return all_findings
