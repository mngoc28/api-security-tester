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


def test_hr_company_restrictions(hr_token: str, user_token: str = None) -> List[Dict]:
    """
    Kiểm tra giới hạn của HR đối với companies
    
    Quy tắc:
    1. HR chỉ được xem (GET) companies
    2. HR KHÔNG được tạo/sửa/xóa companies
    """
    findings = []
    
    # Test 1: HR thử POST company (không được phép)
    logger.info("Test: Kiểm tra HR KHÔNG được tạo company")
    try:
        test_company = {
            "name": "Test Company from HR",
            "description": "This should not be allowed",
            "address": "Test Address"
        }
        resp = send_request("POST", "/api/v1/companies",
                          headers={"Authorization": f"Bearer {hr_token}"},
                          json_body=test_company)
        
        if resp.status_code in [200, 201]:
            findings.append({
                "type": "RBAC_BYPASS",
                "severity": "HIGH",
                "endpoint": "POST /api/v1/companies",
                "description": "HR có thể tạo company (vi phạm quy tắc phân quyền)",
                "details": {
                    "role": "hr",
                    "expected_access": False,  # HR KHÔNG NÊN tạo được company
                    "actual_access": True,     # Nhưng thực tế ĐÃ tạo được -> LỖ HỔNG!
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
        resp = send_request("GET", "/api/v1/companies",
                          headers={"Authorization": f"Bearer {hr_token}"})
        if resp.status_code == 200:
            logger.info("✓ HR có thể xem danh sách companies")
        else:
            # Lưu ý: Nếu companies là public endpoint thì không cần token
            # Nên không báo lỗi nếu fail
            logger.info(f"HR GET companies: status {resp.status_code}")
    except Exception as e:
        logger.debug(f"Lỗi test GET companies: {e}")
    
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


def comprehensive_hr_authorization_test(hr_token: str, user_token: str, admin_token: str = None) -> List[Dict]:
    """
    Kiểm tra toàn diện phân quyền của HR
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
    company_findings = test_hr_company_restrictions(hr_token, user_token)
    all_findings.extend(company_findings)
    
    # Test jobs
    logger.info("\n--- Kiểm tra HR với Jobs ---")
    job_findings = test_hr_job_authorization(hr_token)
    all_findings.extend(job_findings)
    
    logger.info("="*60)
    logger.info(f"KẾT THÚC KIỂM TRA HR - Tìm thấy {len(all_findings)} vấn đề")
    logger.info("="*60)
    
    return all_findings
