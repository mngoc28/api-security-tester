"""
User Authorization Tests
Kiểm tra các lỗ hổng phân quyền liên quan đến User role
"""

import json
import time
from typing import Dict, List
from .http_client import send_request
from .utils import safe_json_response
import logging

logger = logging.getLogger(__name__)

RATE_LIMIT_SLEEP = 0.3


def test_user_resume_restrictions(user_tokens: Dict[str, str] = None, user_token: str = None) -> List[Dict]:
    """
    Kiểm tra giới hạn của User đối với resumes
    
    Quy tắc:
    1. User chỉ được xem (GET) resumes của mình
    2. User chỉ được sửa (PUT) resumes của mình
    3. User KHÔNG được sửa (PUT) resumes của User khác - TEST IDOR/HPE (CHÍNH)
    
    Args:
        user_tokens: Dict of multiple User tokens {user1: token1, user2: token2}
        user_token: Token của 1 User (backward compatibility)
    """
    findings = []
    
    # Xử lý backward compatibility
    test_user_tokens = user_tokens if user_tokens else {}
    if user_token and 'user1' not in test_user_tokens:
        test_user_tokens['user1'] = user_token
    
    # Test IDOR/HPE - User1 thử sửa (PUT) resume của User2
    logger.info("="*60)
    logger.info("⚠️  CHECKING: IDOR/HPE Test for Resumes (PUT)")
    logger.info(f"📊 Available User tokens: {len(test_user_tokens)}")
    logger.info(f"🔑 User tokens: {list(test_user_tokens.keys())}")
    logger.info("="*60)
    
    if len(test_user_tokens) >= 2:
        logger.info("✅ Có đủ 2+ User tokens → Running HPE test...")
        logger.info("="*60)
        logger.info("⚠️  TEST QUAN TRỌNG: IDOR/HPE - User1 có thể sửa resume của User2?")
        logger.info("="*60)
        
        user_names = list(test_user_tokens.keys())
        user1_name = user_names[0]
        user2_name = user_names[1]
        user1_token = test_user_tokens[user1_name]
        user2_token = test_user_tokens[user2_name]
        
        logger.info(f"Attacker: {user1_name} | Victim: {user2_name}")
        
        try:
            # Bước 1: Tìm resume của User2 bằng cách brute-force ID
            logger.info(f"Step 1: Tìm resume của {user2_name} bằng brute-force ID...")
            victim_resume = None
            resume_id = None
            
            # Thử GET từng ID từ 1-20 để tìm resume thuộc về user2
            for test_id in range(1, 21):
                try:
                    resp = send_request("GET", f"/api/v1/resumes/{test_id}",
                                      headers={"Authorization": f"Bearer {user1_token}"})
                    
                    if resp.status_code == 200:
                        data = resp.json()
                        
                        # Parse response
                        resume_data = None
                        if isinstance(data, dict):
                            if "data" in data:
                                resume_data = data["data"]
                            else:
                                resume_data = data
                        
                        if resume_data and isinstance(resume_data, dict):
                            # Check if this resume belongs to user2 (check email or user.id)
                            email = resume_data.get("email", "")
                            user_obj = resume_data.get("user", {})
                            
                            # Assume user2 has email pattern user2@
                            if "user2" in email.lower():
                                victim_resume = resume_data
                                resume_id = test_id
                                logger.info(f"✓ Found user2's resume at ID {test_id}")
                                break
                    
                    time.sleep(0.1)  # Avoid rate limiting
                except Exception as e:
                    logger.debug(f"Error checking resume ID {test_id}: {e}")
                    continue
            
            # Fallback: Try GET /api/v1/resumes with user2 token
            if not victim_resume:
                logger.info(f"Step 1b: GET resumes list với {user2_name} token...")
                resp = send_request("GET", "/api/v1/resumes",
                                  headers={"Authorization": f"Bearer {user2_token}"})
                
                if resp.status_code == 200:
                    resumes = []
                    data = resp.json()
                    
                    # Parse response để lấy resumes list
                    if isinstance(data, dict):
                        if "data" in data:
                            if isinstance(data["data"], dict) and "result" in data["data"]:
                                resumes = data["data"]["result"]
                            elif isinstance(data["data"], list):
                                resumes = data["data"]
                        elif "result" in data:
                            resumes = data["result"]
                    elif isinstance(data, list):
                        resumes = data
                    
                    if resumes and len(resumes) > 0:
                        victim_resume = resumes[0]
                        resume_id = victim_resume.get("id")
            
            if victim_resume and resume_id:
                # Đã tìm được resume của user2
                original_status = victim_resume.get("status", "PENDING")
                created_by = victim_resume.get("createdBy", "unknown")
                email = victim_resume.get("email", "unknown")
                
                logger.info(f"✓ Found target resume:")
                logger.info(f"  - ID: {resume_id}")
                logger.info(f"  - Email: {email}")
                logger.info(f"  - Status: {original_status}")
                logger.info(f"  - Created by: {created_by}")
                
                time.sleep(RATE_LIMIT_SLEEP)
                
                # Bước 2: User1 thử PUT (sửa) resume của User2
                logger.info(f"Step 2: {user1_name} attempting to PUT/modify resume (ID: {resume_id})...")
                
                # Thử thay đổi status (như trong ảnh của user)
                updated_resume = {
                    "id": resume_id,
                    "status": "APPROVED"  # Hoặc REJECTED
                }
                
                resp = send_request("PUT", "/api/v1/resumes",
                                  headers={"Authorization": f"Bearer {user1_token}"},
                                  json_body=updated_resume)
                
                logger.info(f"PUT Response: HTTP {resp.status_code}")
                
                # Bước 3: Kiểm tra kết quả - CRITICAL CHECK
                if resp.status_code in [200, 201, 204]:
                    # 🔴 LỖ HỔNG NGHIÊM TRỌNG: User1 có thể sửa resume của User2!
                    logger.error("="*60)
                    logger.error(f"🔴🔴🔴 VULNERABILITY DETECTED: HPE/IDOR 🔴🔴🔴")
                    logger.error(f"🔴 {user1_name} ĐÃ SỬA THÀNH CÔNG resume của {user2_name}!")
                    logger.error("="*60)
                    
                    findings.append({
                        "type": "HORIZONTAL_PRIVILEGE_ESCALATION",
                        "severity": "CRITICAL",
                        "endpoint": "PUT /api/v1/resumes",
                        "vulnerable_endpoint_pattern": "PUT /api/v1/resumes",
                        "method": "PUT",
                        "path": "/api/v1/resumes",
                        "description": f"🔴 HORIZONTAL PRIVILEGE ESCALATION: {user1_name} có thể sửa resume của {user2_name} (Broken Access Control)",
                        "role": f"User ({user1_name})",
                        "expected": f"{user1_name} KHÔNG NÊN sửa được resume của {user2_name} → Expect HTTP 403 Forbidden",
                        "actual": f"{user1_name} ĐÃ SỬA THÀNH CÔNG resume của {user2_name} → Got HTTP {resp.status_code} ✓",
                        "details": {
                            "role": f"User ({user1_name})",
                            "expected_status": "403 Forbidden",
                            "actual_status": f"{resp.status_code} OK",
                            "victim_resume_id": resume_id
                        },
                        "evidence": f"""🔍 Evidence of vulnerability:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Attacker: {user1_name} (using their valid JWT token)
Victim: {user2_name}
Target Resume ID: {resume_id}
Original Status: {original_status}
Request: PUT /api/v1/resumes
Payload: {json.dumps(updated_resume, indent=2)}
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Response Status: HTTP {resp.status_code} ✓ SUCCESS (SHOULD BE 403!)
Response Body: {safe_json_response(resp)[:300]}
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🔴 API KHÔNG KIỂM TRA OWNERSHIP - CHO PHÉP USER1 SỬA RESUME CỦA USER2!
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━""",
                            "attack_scenario": f"""
╔═══════════════════════════════════════════════════════════════╗
║          KỊCH BẢN TẤN CÔNG CHI TIẾT (Attack Scenario)        ║
╚═══════════════════════════════════════════════════════════════╝

1️⃣  Attacker ({user1_name}) đăng nhập hợp lệ và lấy JWT token
2️⃣  Attacker gọi GET /api/v1/resumes hoặc brute-force ID để tìm resume_id của victim
3️⃣  Attacker tìm được resume_id của {user2_name}: {resume_id}
4️⃣  Attacker chuẩn bị payload PUT với resume_id của victim
5️⃣  Attacker gửi PUT /api/v1/resumes với token của mình
6️⃣  API KHÔNG KIỂM TRA ownership → Trả về HTTP {resp.status_code}
7️⃣  Resume của {user2_name} đã bị {user1_name} thay đổi thành công! ✓

🔴 Tác động: Attacker có thể sửa đổi resume của users khác
🔴 Risk: Data tampering, unauthorized status changes, privacy breach
""",
                    })
                    
                else:
                    logger.info(f"✓ Hệ thống chặn thành công {user1_name} sửa resume của {user2_name} (HTTP {resp.status_code})")
                    
            else:
                logger.warning(f"⚠️  Không tìm thấy resume của {user2_name}")
                findings.append({
                    "type": "TEST_SKIPPED",
                    "severity": "INFO",
                    "endpoint": "PUT /api/v1/resumes",
                    "description": f"⚠️ Không thể test HPE cho resumes: {user2_name} chưa có resume nào",
                    "recommendation": f"Tạo resume cho {user2_name} trước khi chạy test này"
                })
                
        except Exception as e:
            logger.error(f"❌ Lỗi khi test HPE cho resumes: {e}")
            
    else:
        # Không đủ 2 user tokens
        logger.warning("="*60)
        logger.warning(f"⚠️  INSUFFICIENT TOKENS: Cần ít nhất 2 User tokens")
        logger.warning(f"📊 Hiện tại chỉ có: {len(test_user_tokens)} User token(s)")
        logger.warning(f"🔑 Tokens: {list(test_user_tokens.keys())}")
        logger.warning("="*60)
        
        findings.append({
            "type": "TEST_SKIPPED",
            "severity": "INFO",
            "endpoint": "PUT /api/v1/resumes",
            "description": f"⚠️ Bỏ qua test HPE cho resumes: Cần ít nhất 2 User tokens để test (hiện tại có {len(test_user_tokens)})",
            "recommendation": "Thêm ít nhất 2 User tokens trong phần Token Configuration với role='user'"
        })
    
    return findings


def comprehensive_user_authorization_test(user_tokens: Dict[str, str] = None, user_token: str = None) -> List[Dict]:
    """
    Tổng hợp tất cả test authorization cho User role
    """
    all_findings = []
    
    # Test Resume Restrictions (HPE/IDOR)
    logger.info("Starting User Resume Authorization Tests...")
    resume_findings = test_user_resume_restrictions(user_tokens=user_tokens, user_token=user_token)
    all_findings.extend(resume_findings)
    
    return all_findings
