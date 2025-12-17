"""
Test script để xem báo cáo chi tiết với tiếng Việt
"""
from core.report_generator import generate_two_page_reports

# Test findings with new Vietnamese format
test_findings = [
    {
        'vulnerability': 'SQL Injection (Error-based)',
        'type': 'SQL Injection',
        'severity': 'CRITICAL',
        'endpoint': '/api/v1/users',
        'method': 'GET',
        'parameter': 'id',
        'payload': "' OR '1'='1",
        'role': 'Bất kỳ user đã đăng nhập',
        'expected': 'Input phải được sanitize, lỗi SQL không được hiển thị',
        'actual': "SQL error exposed với payload: ' OR '1'='1",
        'evidence': "SQL error detected: 'syntax error near OR'",
        'description': 'Lỗ hổng SQL Injection nghiêm trọng trong parameter "id". Payload độc hại đã trigger lỗi database. Attacker có thể trích xuất/sửa đổi dữ liệu hoặc chiếm toàn bộ database.',
        'remediation': 'KHẨN CẤP: Sử dụng Parameterized Queries/Prepared Statements (ví dụ: JDBC PreparedStatement). Không bao giờ concat input của user vào SQL query. Implement input validation.'
    },
    {
        'vulnerability': 'Cross-Site Scripting (XSS) - Reflected',
        'type': 'Cross-Site Scripting (XSS)',
        'severity': 'HIGH',
        'endpoint': '/api/v1/search',
        'method': 'GET',
        'parameter': 'query',
        'payload': "<script>alert('XSS')</script>",
        'role': 'Bất kỳ user đã đăng nhập',
        'expected': 'User input phải được HTML-encode trong output',
        'actual': "Malicious script reflected unescaped",
        'evidence': "XSS payload reflected without encoding: <script>alert('XSS')</script>",
        'description': 'Lỗ hổng Reflected XSS mức độ cao trong parameter "query". Script độc hại được phản hồi trong response mà không có HTML encoding. Attacker có thể đánh cắp cookies, session tokens, hoặc thực hiện hành động thay nạn nhân.',
        'remediation': 'Encode tất cả user input trước khi hiển thị (HTML encode < > " \' &). Sử dụng Content-Security-Policy header. Cân nhắc dùng framework auto-escaping (ví dụ: Thymeleaf, JSP với JSTL).'
    },
    {
        'vulnerability': 'Username Enumeration',
        'type': 'Account Enumeration',
        'severity': 'MEDIUM',
        'endpoint': '/api/v1/auth/login',
        'method': 'POST',
        'role': 'Attacker chưa đăng nhập',
        'expected': 'Error message giống nhau cho username valid và invalid',
        'actual': 'Response khác nhau: Status 401 vs 404 hoặc message khác nhau',
        'evidence': 'Valid user: HTTP 401, Invalid user: HTTP 404',
        'description': 'Phát hiện lỗ hổng username enumeration. Application trả về response khác nhau (HTTP 401 vs 404) cho existing vs non-existing usernames, cho phép attacker enumerate các account hợp lệ để tấn công có chọn lọc.',
        'remediation': 'Trả về error message generic giống hệt nhau ("Invalid credentials") cho cả valid và invalid usernames. Đảm bảo response time và HTTP status codes nhất quán. Cân nhắc rate limiting.'
    },
    {
        'vulnerability': 'Default Credentials Accepted',
        'type': 'Default Credentials',
        'severity': 'CRITICAL',
        'endpoint': '/api/v1/auth/login',
        'method': 'POST',
        'role': 'Attacker chưa đăng nhập',
        'expected': 'Default credentials phải bị reject hoặc đã được thay đổi',
        'actual': 'Login thành công với admin:admin',
        'credentials': 'admin:admin',
        'evidence': 'Authentication succeeded with default credentials: admin/admin',
        'description': 'NGHIÊM TRỌNG: Application chấp nhận default credentials: admin/admin. Bất kỳ ai cũng có thể login với credentials ai cũng biết này. Hệ thống bị compromise hoàn toàn.',
        'remediation': 'HÀNH ĐỘNG NGAY: Đổi tất cả default passwords. Force password change ở lần login đầu. Implement account lockout. Không bao giờ ship với default credentials (admin/admin, admin/password, etc.).'
    },
    {
        'vulnerability': 'Parameter Tampering / Mass Assignment',
        'type': 'Parameter Tampering',
        'severity': 'HIGH',
        'endpoint': '/api/v1/users',
        'method': 'POST',
        'role': 'Bất kỳ user đã đăng nhập',
        'expected': 'Chỉ các parameters được phép mới được xử lý',
        'actual': 'Extra security-critical parameters accepted: isAdmin, role, status',
        'evidence': 'Extra parameters accepted: isAdmin, role, status',
        'description': 'Endpoint chấp nhận và xử lý các parameters security-critical bổ sung: isAdmin, role, status. Điều này có thể dẫn đến privilege escalation (isAdmin=true) hoặc data manipulation.',
        'remediation': 'Implement strict parameter allowlists sử dụng DTOs. Reject unexpected parameters. Không bao giờ bind user input trực tiếp vào model objects.'
    },
    {
        'vulnerability': 'Missing Boundary Validation',
        'type': 'Missing Boundary Validation',
        'severity': 'MEDIUM',
        'endpoint': '/api/v1/products',
        'method': 'GET',
        'role': 'Bất kỳ user đã đăng nhập',
        'expected': 'id phải là positive integer',
        'actual': 'id=-1 was accepted (negative value)',
        'evidence': 'Endpoint accepts negative value: id=-1',
        'description': 'Endpoint không validate boundary values cho parameter "id". Negative value (-1) được chấp nhận, có thể gây unexpected behavior hoặc security issues.',
        'remediation': 'Implement min/max value validation cho "id". Đảm bảo id >= 0. Reject invalid ranges.'
    },
    {
        'vulnerability': 'No Rate Limiting',
        'type': 'No API Rate Limiting',
        'severity': 'MEDIUM',
        'endpoint': '/api/v1/users',
        'method': 'GET',
        'role': 'Bất kỳ user đã đăng nhập',
        'expected': 'API phải limit requests để prevent abuse (ví dụ: 100 requests/phút)',
        'actual': '45 rapid requests accepted in 2.3s (19.6 req/s)',
        'evidence': '45/50 requests succeeded without rate limiting (Speed: 19.6 req/s)',
        'description': 'API endpoint cho phép 45 rapid requests không có rate limiting (19.6 requests/giây). Điều này có thể dẫn đến DoS attacks, brute force, hoặc resource exhaustion.',
        'remediation': 'Implement rate limiting per user/IP (ví dụ: 100 requests/phút). Sử dụng token bucket hoặc sliding window algorithm. Return 429 status code khi vượt limit.'
    },
    {
        'vulnerability': 'No Account Lockout Mechanism',
        'type': 'No Account Lockout',
        'severity': 'MEDIUM',
        'endpoint': '/api/v1/auth/login',
        'method': 'POST',
        'role': 'Attacker chưa đăng nhập',
        'expected': 'Account phải bị lock sau 5-10 failed attempts',
        'actual': '15 failed login attempts, không có lockout triggered',
        'evidence': '15 consecutive failed login attempts did not trigger account lockout (all returned HTTP 401)',
        'description': 'Không phát hiện account lockout mechanism. Account vẫn accessible sau 15 consecutive failed login attempts. Điều này cho phép unlimited brute force attacks để đoán passwords.',
        'remediation': 'Implement account lockout sau N failed attempts (khuyến nghị: 5 attempts). Lock duration: 15-30 phút hoặc require CAPTCHA. Gửi email notification cho account owner. Cân nhắc progressive delays (1s, 5s, 30s, etc.).'
    },
    {
        'vulnerability': 'Sensitive Data Exposure',
        'type': 'Sensitive Data Exposure',
        'severity': 'CRITICAL',
        'endpoint': '/api/v1/users',
        'method': 'GET',
        'role': 'Bất kỳ user đã đăng nhập',
        'expected': 'Sensitive data phải được filtered hoặc encrypted',
        'actual': 'Response exposes: email, api_key, password',
        'evidence': 'Exposed data types: email: 15 occurrences; api_key: 3 occurrences; password: 2 occurrences',
        'description': 'Response chứa sensitive data: email, api_key, password. Đây là critical security issue. Tìm thấy 20 total exposures.',
        'remediation': 'Remove sensitive data từ API responses. Filter output để chỉ include necessary fields. Sử dụng field-level encryption cho sensitive data.'
    },
    {
        'vulnerability': 'Missing Security Headers',
        'type': 'Missing Security Headers',
        'severity': 'MEDIUM',
        'endpoint': '/api/v1/users',
        'method': 'GET',
        'role': 'N/A - Server Configuration',
        'expected': 'Tất cả security headers phải có mặt (X-Frame-Options, CSP, HSTS, etc.)',
        'actual': 'Missing 3 critical headers',
        'evidence': 'Missing headers: Strict-Transport-Security, Content-Security-Policy, X-Permitted-Cross-Domain-Policies',
        'description': 'Application thiếu 3 important security headers: Strict-Transport-Security, Content-Security-Policy, X-Permitted-Cross-Domain-Policies. Các headers này bảo vệ chống lại common attacks như XSS, clickjacking, và content sniffing.',
        'remediation': 'Add tất cả recommended security headers: X-Frame-Options, X-Content-Type-Options, Content-Security-Policy, Strict-Transport-Security, X-XSS-Protection.'
    }
]

test_results = [
    {'method': 'GET', 'path': '/api/v1/users', 'endpoint': 'GET /api/v1/users'},
    {'method': 'GET', 'path': '/api/v1/search', 'endpoint': 'GET /api/v1/search'},
    {'method': 'POST', 'path': '/api/v1/auth/login', 'endpoint': 'POST /api/v1/auth/login'},
]

# Generate reports
overview_file, detail_file = generate_two_page_reports(
    results=test_results,
    findings=test_findings,
    base_url='http://127.0.0.1:8080/api/v1',
    out_dir='reports/html'
)

print(f"✅ Generated Vietnamese reports:")
print(f"   Overview: {overview_file}")
print(f"   Detail: {detail_file}")
print(f"\n🌐 Open in browser:")
print(f"   file:///{detail_file.replace(chr(92), '/')}")
