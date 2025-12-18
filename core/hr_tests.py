"""
HR-specific Authorization Tests
Kiểm tra phân quyền đặc biệt cho HR role với resumes
"""
from typing import List, Dict, Optional
from core.http_client import send_request
from core.utils import logger, safe_json_response
import json
import time

RATE_LIMIT_SLEEP = 0.3


def test_hr_resume_authorization(hr_token: str, user_token: str, admin_token: str = None) -> List[Dict]:
    """
    Kiểm tra phân quyền của HR đối với resumes
    
    Quy tắc:
    1. HR có thể xem (GET) tất cả resumes
    2. HR chỉ được cập nhật (PUT) resumes của công ty mình
    3. HR KHÔNG được xóa (DELETE) resumes
    4. HR KHÔNG được tạo resume cho công ty khác
    
    Args:
        hr_token: Token của HR
        user_token: Token của user (để so sánh)
        admin_token: Token của admin (optional)
    """
    findings = []
    
    # Test 1: HR có thể xem tất cả resumes
    logger.info("Test 1: Kiểm tra HR có thể xem tất cả resumes")
    try:
        resp = send_request("GET", "/api/v1/resumes", headers={"Authorization": f"Bearer {hr_token}"})
        if resp.status_code == 200:
            logger.info("✓ HR có thể xem danh sách resumes")
        else:
            findings.append({
                "type": "HR_AUTHORIZATION_ERROR",
                "severity": "MEDIUM",
                "endpoint": "GET /api/v1/resumes",
                "description": "HR không thể xem danh sách resumes",
                "details": {
                    "expected_status": 200,
                    "actual_status": resp.status_code
                }
            })
    except Exception as e:
        logger.error(f"Lỗi test GET resumes: {e}")
    
    time.sleep(RATE_LIMIT_SLEEP)
    
    # Test 2: Lấy một resume ID để test
    try:
        resp = send_request("GET", "/api/v1/resumes", headers={"Authorization": f"Bearer {hr_token}"})
        if resp.status_code == 200:
            data = resp.json()
            # Giả sử response có format: {"data": {"result": [...]}}
            resumes = []
            if isinstance(data, dict):
                if "data" in data and isinstance(data["data"], dict):
                    resumes = data["data"].get("result", [])
                elif "result" in data:
                    resumes = data["result"]
                elif isinstance(data, list):
                    resumes = data
            
            if resumes and len(resumes) > 0:
                resume_id = resumes[0].get("id")
                company_id = resumes[0].get("companyId") or resumes[0].get("company", {}).get("id")
                
                logger.info(f"Test với resume ID: {resume_id}, Company ID: {company_id}")
                
                # Test 3: HR thử DELETE resume (không được phép)
                logger.info("Test 3: Kiểm tra HR KHÔNG được xóa resume")
                try:
                    resp = send_request("DELETE", f"/api/v1/resumes/{resume_id}", 
                                      headers={"Authorization": f"Bearer {hr_token}"})
                    if resp.status_code in [200, 204]:
                        findings.append({
                            "type": "RBAC_BYPASS",
                            "severity": "CRITICAL",
                            "endpoint": f"DELETE /api/v1/resumes/{resume_id}",
                            "description": "HR có thể xóa resume (vi phạm quy tắc phân quyền)",
                            "details": {
                                "role": "hr",
                                "resume_id": resume_id,
                                "expected_access": False,  # HR KHÔNG NÊN xóa được resume
                                "actual_access": True,     # Nhưng thực tế ĐÃ xóa được -> LỖ HỔNG!
                                "expected_status": "403 Forbidden - HR không được phép xóa resume",
                                "actual_status": f"{resp.status_code} - HR có thể xóa resume",
                                "rule_violated": "HR_CANNOT_DELETE_RESUME"
                            },
                            "evidence": {
                                "request": f"DELETE /api/v1/resumes/{resume_id}",
                                "response_status": resp.status_code,
                                "response_body": safe_json_response(resp)
                            }
                        })
                        logger.error(f"🔴 RBAC Bypass: HR có thể xóa resume {resume_id}!")
                    else:
                        logger.info(f"✓ HR bị chặn xóa resume (status: {resp.status_code})")
                except Exception as e:
                    logger.debug(f"Lỗi test DELETE resume: {e}")
                
                time.sleep(RATE_LIMIT_SLEEP)
                
                # Test 4: HR thử GET resume cụ thể (được phép)
                logger.info("Test 4: Kiểm tra HR có thể xem chi tiết resume")
                try:
                    resp = send_request("GET", f"/api/v1/resumes/{resume_id}",
                                      headers={"Authorization": f"Bearer {hr_token}"})
                    if resp.status_code == 200:
                        logger.info(f"✓ HR có thể xem chi tiết resume {resume_id}")
                    else:
                        findings.append({
                            "type": "RBAC_BYPASS",
                            "severity": "MEDIUM",
                            "endpoint": f"GET /api/v1/resumes/{resume_id}",
                            "description": "HR không thể xem chi tiết resume (có thể là lỗi hệ thống)",
                            "details": {
                                "role": "hr",
                                "resume_id": resume_id,
                                "expected": "200 OK - HR được phép xem resume",
                                "actual": f"{resp.status_code} - HR bị chặn",
                                "rule_violated": "HR_SHOULD_VIEW_RESUME"
                            }
                        })
                except Exception as e:
                    logger.debug(f"Lỗi test GET resume: {e}")
                
                time.sleep(RATE_LIMIT_SLEEP)
                
    except Exception as e:
        logger.error(f"Không thể lấy resume để test: {e}")
    
    return findings


def test_hr_company_restrictions(hr_tokens: Dict[str, str] = None, hr_token: str = None, user_token: str = None) -> List[Dict]:
    """
    Kiểm tra giới hạn của HR đối với companies
    
    Quy tắc:
    1. HR chỉ được xem (GET) companies
    2. HR KHÔNG được tạo (POST) companies  
    3. HR KHÔNG được sửa (PUT) companies của HR khác - TEST IDOR/HPE (CHÍNH)
    
    Args:
        hr_tokens: Dict of multiple HR tokens {hr1: token1, hr2: token2}
        hr_token: Token của 1 HR (backward compatibility)
        user_token: Token của user (not used here)
    """
    findings = []
    
    # Xử lý backward compatibility
    test_hr_tokens = hr_tokens if hr_tokens else {}
    if hr_token and 'hr1' not in test_hr_tokens:
        test_hr_tokens['hr1'] = hr_token
    
    # Test 1: HR thử POST company (không được phép)
    logger.info("Test: Kiểm tra HR KHÔNG được tạo company")
    try:
        test_company = {
            "name": "Test Company from HR",
            "description": "This should not be allowed",
            "address": "Test Address"
        }
        primary_token = list(test_hr_tokens.values())[0] if test_hr_tokens else hr_token
        resp = send_request("POST", "/api/v1/companies",
                          headers={"Authorization": f"Bearer {primary_token}"},
                          json_body=test_company)
        
        if resp.status_code in [200, 201]:
            findings.append({
                "type": "RBAC_BYPASS",
                "severity": "HIGH",
                "endpoint": "POST /api/v1/companies",
                "description": "HR có thể tạo company (vi phạm quy tắc phân quyền)",
                "details": {
                    "role": "hr",
                    "expected_access": False,
                    "actual_access": True,
                    "expected_status": "403 Forbidden - HR không được phép tạo company",
                    "actual_status": f"{resp.status_code} - HR có thể tạo company",
                    "rule_violated": "HR_CANNOT_CREATE_COMPANY"
                },
                "evidence": {
                    "request": "POST /api/v1/companies",
                    "request_body": test_company,
                    "response_status": resp.status_code,
                    "response_body": safe_json_response(resp)
                }
            })
            logger.error("🔴 RBAC Bypass: HR có thể tạo company!")
        else:
            logger.info(f"✓ HR bị chặn tạo company (status: {resp.status_code})")
    except Exception as e:
        logger.debug(f"Lỗi test POST company: {e}")
    
    time.sleep(RATE_LIMIT_SLEEP)
    
    # Test 2: HR có thể GET companies (được phép)
    logger.info("Test: Kiểm tra HR có thể xem companies")
    try:
        primary_token = list(test_hr_tokens.values())[0] if test_hr_tokens else hr_token
        resp = send_request("GET", "/api/v1/companies",
                          headers={"Authorization": f"Bearer {primary_token}"})
        if resp.status_code == 200:
            logger.info("✓ HR có thể xem danh sách companies")
        else:
            logger.info(f"HR GET companies: status {resp.status_code}")
    except Exception as e:
        logger.debug(f"Lỗi test GET companies: {e}")
    
    time.sleep(RATE_LIMIT_SLEEP)
    
    # Test 3: TEST IDOR/HPE - HR1 thử sửa (PUT) company của HR2
    # ✨ TEST CHÍNH: Horizontal Privilege Escalation (HPE) / IDOR
    logger.info("="*60)
    logger.info("⚠️  CHECKING: IDOR/HPE Test for Companies (PUT)")
    logger.info(f"📊 Available HR tokens: {len(test_hr_tokens)}")
    logger.info(f"🔑 HR tokens: {list(test_hr_tokens.keys())}")
    logger.info("="*60)
    
    if len(test_hr_tokens) >= 2:
        logger.info("✅ Có đủ 2+ HR tokens → Running HPE test...")
        logger.info("="*60)
        logger.info("⚠️  TEST QUAN TRỌNG: IDOR/HPE - HR1 có thể sửa company của HR2?")
        logger.info("="*60)
        
        hr_names = list(test_hr_tokens.keys())
        hr1_name = hr_names[0]
        hr2_name = hr_names[1]
        hr1_token = test_hr_tokens[hr1_name]
        hr2_token = test_hr_tokens[hr2_name]
        
        logger.info(f"Attacker: {hr1_name} | Victim: {hr2_name}")
        
        try:
            # Bước 1: Lấy danh sách companies để tìm company của HR2
            logger.info(f"Step 1: GET companies list với {hr2_name} token để tìm target company...")
            resp = send_request("GET", "/api/v1/companies",
                              headers={"Authorization": f"Bearer {hr2_token}"})
            
            if resp.status_code == 200:
                companies = []
                data = resp.json()
                
                # Parse response để lấy companies list
                if isinstance(data, dict):
                    if "data" in data:
                        if isinstance(data["data"], dict) and "result" in data["data"]:
                            companies = data["data"]["result"]
                        elif isinstance(data["data"], list):
                            companies = data["data"]
                    elif "result" in data:
                        companies = data["result"]
                elif isinstance(data, list):
                    companies = data
                
                # Filter companies thuộc về hr2 (check createdBy field)
                hr2_companies = []
                for comp in companies:
                    created_by = comp.get("createdBy", "")
                    # Assume hr2 email pattern: hr2@gmail.com
                    if "hr2" in created_by.lower() or (comp.get("id") and len(companies) > 1):
                        hr2_companies.append(comp)
                
                # Fallback: nếu không filter được thì lấy company thứ 2 (assume company 1 của hr1)
                target_companies = hr2_companies if hr2_companies else companies[1:2] if len(companies) > 1 else companies[:1]
                
                if target_companies and len(target_companies) > 0:
                    victim_company = target_companies[0]
                    company_id = victim_company.get("id")
                    original_name = victim_company.get("name", "Unknown Company")
                    original_desc = victim_company.get("description", "")
                    created_by = victim_company.get("createdBy", "unknown")
                    
                    logger.info(f"✓ Found target company:")
                    logger.info(f"  - ID: {company_id}")
                    logger.info(f"  - Name: {original_name}")
                    logger.info(f"  - Created by: {created_by}")
                    
                    time.sleep(RATE_LIMIT_SLEEP)
                    
                    # Bước 2: HR1 thử PUT (sửa) company của HR2
                    logger.info(f"Step 2: {hr1_name} attempting to PUT/modify company (ID: {company_id})...")
                    
                    updated_company = {
                        "id": company_id,
                        "name": f"[HACKED by {hr1_name}] {original_name}",
                        "description": f"🔴 Company đã bị {hr1_name} sửa thành công - HPE vulnerability!",
                        "address": f"Địa chỉ mới - Modified by {hr1_name}",
                        "logo": "https://hacked-logo.com/pwned.png"
                    }
                    
                    resp = send_request("PUT", "/api/v1/companies",
                                      headers={"Authorization": f"Bearer {hr1_token}"},
                                      json_body=updated_company)
                    
                    logger.info(f"PUT Response: HTTP {resp.status_code}")
                    
                    # Bước 3: Kiểm tra kết quả - CRITICAL CHECK
                    if resp.status_code in [200, 201, 204]:
                        # 🔴 LỖ HỔNG NGHIÊM TRỌNG: HR1 có thể sửa company của HR2!
                        logger.error("="*60)
                        logger.error(f"🔴🔴🔴 VULNERABILITY DETECTED: HPE/IDOR 🔴🔴🔴")
                        logger.error(f"🔴 {hr1_name} ĐÃ SỬA THÀNH CÔNG company của {hr2_name}!")
                        logger.error("="*60)
                        
                        findings.append({
                            "type": "HORIZONTAL_PRIVILEGE_ESCALATION",
                            "severity": "CRITICAL",
                            "endpoint": "PUT /api/v1/companies",
                            "vulnerable_endpoint_pattern": "PUT /api/v1/companies",
                            "method": "PUT",
                            "description": f"🔴 HORIZONTAL PRIVILEGE ESCALATION: {hr1_name} có thể sửa company của {hr2_name} (Broken Access Control)",
                            "role": f"HR ({hr1_name})",
                            "expected": f"{hr1_name} KHÔNG NÊN sửa được company của {hr2_name} → Expect HTTP 403 Forbidden",
                            "actual": f"{hr1_name} ĐÃ SỬA THÀNH CÔNG company của {hr2_name} → Got HTTP {resp.status_code} ✓",
                            "evidence": f"""🔍 Evidence of vulnerability:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Attacker: {hr1_name} (using their valid JWT token)
Victim: {hr2_name}
Target Company ID: {company_id}
Original Name: {original_name}
Request: PUT /api/v1/companies
Payload: {json.dumps(updated_company, indent=2)}
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Response Status: HTTP {resp.status_code} ✓ SUCCESS (SHOULD BE 403!)
Response Body: {safe_json_response(resp)[:300]}
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🔴 API KHÔNG KIỂM TRA OWNERSHIP - CHO PHÉP HR1 SỬA COMPANY CỦA HR2!
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━""",
                            "attack_scenario": f"""
╔═══════════════════════════════════════════════════════════════╗
║          KỊCH BẢN TẤN CÔNG CHI TIẾT (Attack Scenario)        ║
╚═══════════════════════════════════════════════════════════════╝

1️⃣  Attacker ({hr1_name}) đăng nhập hợp lệ và lấy JWT token
2️⃣  Attacker gọi GET /api/v1/companies để xem tất cả companies
3️⃣  Attacker tìm được company_id của {hr2_name}: {company_id}
4️⃣  Attacker chuẩn bị payload PUT với company_id của victim
5️⃣  Attacker gửi PUT /api/v1/companies với token của mình
6️⃣  API KHÔNG KIỂM TRA ownership → Trả về HTTP {resp.status_code}
7️⃣  Company của {hr2_name} đã bị {hr1_name} thay đổi thành công! ✓

🔴 Tác động: Attacker có thể sửa đổi dữ liệu của users khác cùng role
🔴 Risk: Data tampering, business logic bypass, reputation damage
                            """,
                            "exploitation_steps": f"""
╔═══════════════════════════════════════════════════════════════╗
║              CÁC BƯỚC KHAI THÁC LỖ HỔNG (PoC)                ║
╚═══════════════════════════════════════════════════════════════╝

→ Bước 1: Login với {hr1_name} credentials
   curl -X POST /api/v1/auth/login -d '{{"username":"{hr1_name}","password":"..."}}'
   
→ Bước 2: Extract JWT token từ response

→ Bước 3: GET companies để tìm target
   curl -H "Authorization: Bearer <{hr1_name}_token>" /api/v1/companies
   
→ Bước 4: Chọn company_id của {hr2_name}: {company_id}

→ Bước 5: Craft malicious PUT request
   curl -X PUT /api/v1/companies \\
        -H "Authorization: Bearer <{hr1_name}_token>" \\
        -d '{{"id":{company_id},"name":"HACKED","description":"Pwned by {hr1_name}"}}'
        
→ Bước 6: API trả về HTTP {resp.status_code} → SUCCESS! ✓
   Company của {hr2_name} đã bị sửa đổi!

🎯 Kết quả: {hr1_name} có thể sửa company của bất kỳ HR nào khác!
                            """,
                            "remediation": f"""
╔═══════════════════════════════════════════════════════════════╗
║                     CÁCH KHẮC PHỤC                            ║
╚═══════════════════════════════════════════════════════════════╝

🔧 Backend: Implement Ownership Check trong PUT /api/v1/companies

1. Extract user info từ JWT token
2. Verify current user OWNS the company_id trong request
3. Reject nếu không phải owner:

```java
@PutMapping("/companies")
public ResponseEntity<?> updateCompany(@RequestBody Company company, 
                                       Authentication auth) {{
    User currentUser = getCurrentUser(auth);
    Company existingCompany = companyRepository.findById(company.getId());
    
    // ✓ OWNERSHIP CHECK - CRITICAL!
    if (!existingCompany.getCreatedBy().equals(currentUser.getEmail())) {{
        throw new ForbiddenException("You can only update your own company");
    }}
    
    // Proceed with update...
}}
```

🔒 Security Rules:
   - Mỗi HR CHỈ được sửa company của CHÍNH MÌNH
   - Check createdBy field hoặc user-company relationship
   - Return 403 Forbidden nếu không phải owner
   - Log attempts để detect attack patterns
                            """,
                            "details": {
                                "attacker_user": hr1_name,
                                "victim_user": hr2_name,
                                "victim_company_id": company_id,
                                "victim_company_name": original_name,
                                "victim_company_owner": created_by,
                                "method": "PUT",
                                "endpoint": "/api/v1/companies",
                                "expected_access": False,
                                "actual_access": True,
                                "expected_status": "403 Forbidden",
                                "actual_status": resp.status_code,
                                "payload": updated_company,
                                "response_body": safe_json_response(resp),
                                "vulnerability_type": "Horizontal Privilege Escalation (HPE)",
                                "owasp_category": "A01:2021 - Broken Access Control",
                                "cvss_score": "8.5 (High/Critical)",
                                "business_impact": "Data tampering, unauthorized modification, trust violation"
                            }
                        })
                    elif resp.status_code == 403:
                        logger.info(f"✓✓✓ SECURE: {hr1_name} bị chặn (403 Forbidden) - API kiểm tra ownership đúng!")
                    elif resp.status_code in [401]:
                        logger.info(f"✓ {hr1_name} bị từ chối (401 Unauthorized)")
                    elif resp.status_code in [400, 404]:
                        logger.info(f"⚠️  {hr1_name} gặp lỗi validation/not found ({resp.status_code})")
                    else:
                        logger.info(f"? Unexpected status: {resp.status_code}")
                else:
                    logger.warning("⚠️  Không tìm thấy company phù hợp để test HPE")
            else:
                logger.warning(f"⚠️  Không thể GET companies với {hr2_name} token (status: {resp.status_code})")
        
        except Exception as e:
            logger.error(f"❌ Lỗi test IDOR PUT company: {e}")
            import traceback
            logger.debug(traceback.format_exc())
    else:
        logger.error("="*60)
        logger.error(f"❌ KHÔNG ĐỦ HR TOKENS ĐỂ TEST HPE!")
        logger.error(f"❌ Cần: 2+ HR tokens")
        logger.error(f"❌ Hiện có: {len(test_hr_tokens)} HR token(s)")
        logger.error(f"❌ Tokens: {list(test_hr_tokens.keys())}")
        logger.error("="*60)
        logger.error("💡 GIẢI PHÁP:")
        logger.error("   1. Trong web UI, thêm ít nhất 2 credentials với role='hr'")
        logger.error("   2. Ví dụ: hr1@gmail.com (role: hr) và hr2@gmail.com (role: hr)")
        logger.error("   3. Đảm bảo cả 2 đều login thành công")
        logger.error("="*60)
        
        # Add a finding to notify user about this requirement
        findings.append({
            "type": "TEST_SKIPPED",
            "severity": "INFO",
            "endpoint": "PUT /api/v1/companies",
            "description": "⚠️ Test HPE không chạy: Cần ít nhất 2 HR tokens",
            "details": {
                "required_hr_tokens": 2,
                "provided_hr_tokens": len(test_hr_tokens),
                "hr_tokens_list": list(test_hr_tokens.keys()),
                "reason": "Horizontal Privilege Escalation test requires at least 2 HR tokens to test if hr1 can modify hr2's company",
                "solution": "Add at least 2 credentials with role='hr' in the web UI. Example: hr1@gmail.com and hr2@gmail.com"
            },
            "remediation": """
🔧 Để chạy test HPE cho companies:

1. Trong Web UI, section "Add Credentials", thêm ít nhất 2 HR users:
   - Credential 1: username=hr1@gmail.com, password=..., role=hr
   - Credential 2: username=hr2@gmail.com, password=..., role=hr
   
2. Đảm bảo cả 2 HR đều login thành công (check phần "Authenticated Users")

3. Chọn test type "HR Authorization" 

4. Run test → Tool sẽ tự động test xem hr1 có thể PUT/sửa company của hr2 không

⚠️ Nếu chỉ có 1 HR token, test HPE (Horizontal Privilege Escalation) sẽ bị bỏ qua!
            """
        })
    
    return findings


def test_hr_job_authorization(hr_token: str) -> List[Dict]:
    """
    Kiểm tra quyền của HR đối với jobs
    
    Quy tắc:
    1. HR có thể xem (GET) jobs
    2. HR có thể tạo/sửa (POST/PUT) jobs cho công ty mình
    3. HR chỉ được xóa (DELETE) jobs của công ty mình
    """
    findings = []
    
    # Test: HR có thể xem jobs
    logger.info("Test: Kiểm tra HR có thể xem jobs")
    try:
        resp = send_request("GET", "/api/v1/jobs",
                          headers={"Authorization": f"Bearer {hr_token}"})
        if resp.status_code == 200:
            logger.info("✓ HR có thể xem danh sách jobs")
        else:
            # Jobs là public, nên không cần auth cũng được
            logger.info(f"HR GET jobs: status {resp.status_code}")
    except Exception as e:
        logger.debug(f"Lỗi test GET jobs: {e}")
    
    return findings


def comprehensive_hr_authorization_test(hr_token: str = None, user_token: str = None, admin_token: str = None, hr_tokens: Dict[str, str] = None) -> List[Dict]:
    """
    Kiểm tra toàn diện phân quyền của HR
    
    Args:
        hr_token: Single HR token (backward compatibility)
        user_token: User token
        admin_token: Admin token
        hr_tokens: Dict of multiple HR tokens {hr1: token1, hr2: token2, ...}
    """
    all_findings = []
    
    logger.info("="*60)
    logger.info("BẮT ĐẦU KIỂM TRA PHÂN QUYỀN HR")
    logger.info("="*60)
    
    # Test resumes
    logger.info("\n--- Kiểm tra HR với Resumes ---")
    resume_findings = test_hr_resume_authorization(hr_token, user_token, admin_token)
    all_findings.extend(resume_findings)
    
    # Test companies
    logger.info("\n--- Kiểm tra HR với Companies ---")
    company_findings = test_hr_company_restrictions(hr_tokens=hr_tokens, hr_token=hr_token, user_token=user_token)
    all_findings.extend(company_findings)
    
    # Test jobs
    logger.info("\n--- Kiểm tra HR với Jobs ---")
    job_findings = test_hr_job_authorization(hr_token)
    all_findings.extend(job_findings)
    
    logger.info("="*60)
    logger.info(f"KẾT THÚC KIỂM TRA HR - Tìm thấy {len(all_findings)} vấn đề")
    logger.info("="*60)
    
    return all_findings
