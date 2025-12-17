# 🎥 Tutorial Script - API Security Tester Web Interface

## Video Tutorial Outline (10-15 minutes)

### Part 1: Introduction (1 min)

**Script:**
```
Xin chào! Hôm nay mình sẽ hướng dẫn sử dụng API Security Tester - 
một công cụ kiểm tra bảo mật API tự động với giao diện web hiện đại.

Tool này giúp bạn:
- Phát hiện lỗ hổng authentication và authorization
- Test IDOR (Insecure Direct Object Reference)
- Kiểm tra privilege escalation
- Tạo báo cáo chi tiết

Và tất cả chỉ với vài click chuột!
```

**Screen:** Show DEMO_INTERFACE.html

---

### Part 2: Installation (2 min)

**Script:**
```
Đầu tiên, cài đặt tool rất đơn giản:

Bước 1: Đảm bảo máy đã cài Python 3.8+
```

**Screen:** Show terminal
```bash
python --version
```

**Script:**
```
Bước 2: Cài đặt dependencies
```

**Screen:**
```bash
pip install -r requirements.txt
```

**Script:**
```
Bước 3: Khởi động web server

Trên Windows, bạn chỉ cần double-click file start_web.bat
Hoặc chạy lệnh:
```

**Screen:**
```bash
python web_app.py
```

**Script:**
```
Server sẽ chạy tại http://127.0.0.1:5000
```

---

### Part 3: Prepare OpenAPI Spec (2 min)

**Script:**
```
Trước khi test, bạn cần chuẩn bị OpenAPI specification file.

Nếu API của bạn đã có sẵn OpenAPI spec, tuyệt vời!
Nếu chưa, bạn có thể:

1. Sử dụng Swagger Editor để tạo
2. Export từ Postman
3. Hoặc generate từ code (Laravel: l5-swagger, FastAPI: built-in)

Tool hỗ trợ cả JSON và YAML format.
```

**Screen:** Show example openapi.yaml file

---

### Part 4: Using Web Interface (6 min)

#### 4.1 Upload Specification (1 min)

**Script:**
```
Bước 1: Upload OpenAPI Spec

Mở browser và truy cập http://127.0.0.1:5000

Bạn sẽ thấy giao diện upload file.
Có thể drag & drop file hoặc click để chọn.
```

**Screen:** 
- Open browser
- Navigate to http://127.0.0.1:5000
- Drag openapi.yaml file to upload area
- Click "Tải lên Specification"

**Script:**
```
Tool sẽ tự động parse file và hiển thị số lượng endpoints tìm được.
```

#### 4.2 Configure Test (2 min)

**Script:**
```
Bước 2: Cấu hình Test

Nhập Base URL của API cần test.
Ví dụ: http://127.0.0.1:8080/api/v1
```

**Screen:** Type Base URL

**Script:**
```
Tiếp theo, thêm thông tin đăng nhập.

Bạn nên thêm ít nhất 2 tài khoản với role khác nhau
để test authorization:

- Một tài khoản admin
- Một tài khoản user thông thường
```

**Screen:**
- Enter admin@gmail.com / 123456 / admin
- Click "Thêm tài khoản"
- Enter user1@gmail.com / 123456 / user

**Script:**
```
Chọn loại test muốn chạy:

- Authentication Tests: Kiểm tra các vấn đề về authentication
- Authorization Tests: Test phân quyền giữa các user
- IDOR Tests: Tìm lỗ hổng truy cập object không được phép
- HR Tests: Test chuyên biệt cho HR module
```

**Screen:** Check all test types

#### 4.3 Run Test (1 min)

**Script:**
```
Bước 3: Chạy Test

Click nút "Chạy kiểm tra bảo mật"

Tool sẽ:
1. Đăng nhập với các tài khoản đã cung cấp
2. Chạy các test đã chọn
3. Thu thập findings
4. Tạo báo cáo

Progress bar sẽ hiển thị tiến độ real-time.
```

**Screen:**
- Click "Chạy kiểm tra bảo mật"
- Show progress bar animation

#### 4.4 View Results (2 min)

**Script:**
```
Bước 4: Xem Kết quả

Sau khi hoàn tất, bạn sẽ thấy dashboard với:

- Tổng số findings
- Phân loại theo mức độ nghiêm trọng:
  * Critical: Lỗ hổng nguy hiểm
  * High: Lỗ hổng cao
  * Medium: Trung bình
  * Low: Thấp
  * Info: Thông tin
```

**Screen:** Show results dashboard

**Script:**
```
Bạn có thể download 3 loại báo cáo:

1. Overview Report: Tổng quan, thống kê
2. Detail Report: Chi tiết từng lỗ hổng
3. JSON Report: Dữ liệu raw để xử lý tự động
```

**Screen:**
- Click each download button
- Open overview report in browser

---

### Part 5: Understanding Reports (2 min)

**Script:**
```
Phần 5: Hiểu Reports

Overview Report bao gồm:
- Executive summary
- Severity distribution
- Top vulnerabilities
- Risk assessment
```

**Screen:** Scroll through overview report

**Script:**
```
Detail Report cung cấp:
- Mỗi vulnerability với:
  * Endpoint bị ảnh hưởng
  * HTTP method
  * Severity level
  * Description chi tiết
  * Evidence (request/response)
  * Remediation advice
```

**Screen:** Scroll through detail report

**Script:**
```
JSON Report dùng để:
- Tích hợp với CI/CD
- Automated processing
- Custom reporting
```

**Screen:** Show JSON in editor

---

### Part 6: API Usage (2 min)

**Script:**
```
Phần 6: Sử dụng API

Ngoài web interface, bạn có thể dùng API để automation.

Ví dụ tích hợp vào CI/CD pipeline:
```

**Screen:** Show code editor with script

```python
import requests

# 1. Upload spec
files = {'spec_file': open('openapi.yaml', 'rb')}
r = requests.post('http://127.0.0.1:5000/api/upload', files=files)
session_id = r.json()['session_id']

# 2. Run tests
payload = {
    'session_id': session_id,
    'base_url': 'http://api.example.com',
    'credentials': [
        {'username': 'admin', 'password': 'pass', 'role': 'admin'}
    ],
    'test_types': ['auth', 'authz', 'idor']
}
r = requests.post('http://127.0.0.1:5000/api/test', json=payload)

# 3. Check results
results = r.json()
if results['severity_counts']['CRITICAL'] > 0:
    print("❌ Critical vulnerabilities found!")
    exit(1)
```

**Script:**
```
Tool cũng đi kèm script demo để test:
```

**Screen:** Run demo.py
```bash
python demo.py
```

---

### Part 7: Best Practices (1 min)

**Script:**
```
Một số best practices:

1. Luôn test trên môi trường dev/staging, KHÔNG test production
2. Có authorization trước khi chạy test
3. Backup dữ liệu trước khi test
4. Review findings cẩn thận để tránh false positives
5. Document và track remediation
6. Re-test sau khi fix
```

**Screen:** Show checklist

---

### Part 8: Troubleshooting (1 min)

**Script:**
```
Một số vấn đề thường gặp:

1. "Failed to authenticate"
   → Kiểm tra credentials và Base URL

2. "Invalid OpenAPI specification"
   → Validate spec tại editor.swagger.io

3. "Connection refused"
   → Đảm bảo API server đang chạy

4. Test quá chậm
   → Giảm số lượng test types hoặc endpoints

Xem thêm trong INSTALLATION.md
```

---

### Part 9: Conclusion (30 sec)

**Script:**
```
Tóm lại:

API Security Tester giúp bạn:
✅ Phát hiện lỗ hổng tự động
✅ Tiết kiệm thời gian testing
✅ Tạo báo cáo chuyên nghiệp
✅ Tích hợp CI/CD dễ dàng

Đơn giản, nhanh chóng, hiệu quả!

Source code và documentation tại GitHub.
Nếu có câu hỏi, comment bên dưới hoặc tạo issue.

Cảm ơn đã xem! Happy testing! 🔒
```

---

## Live Demo Checklist

### Preparation
- [ ] Clean installation
- [ ] Prepare sample OpenAPI spec
- [ ] Setup target API with test data
- [ ] Test credentials working
- [ ] Clear browser cache
- [ ] Close unnecessary apps

### Demo Environment
- [ ] Python 3.8+ installed
- [ ] Dependencies installed
- [ ] Web server running
- [ ] Browser ready (Chrome/Firefox)
- [ ] Terminal for commands
- [ ] Code editor for showing code

### Demo Flow
1. [ ] Show web interface
2. [ ] Upload spec file
3. [ ] Enter Base URL
4. [ ] Add credentials (2+)
5. [ ] Select test types
6. [ ] Run tests
7. [ ] Wait for completion
8. [ ] Show results dashboard
9. [ ] Download reports
10. [ ] Open and review reports
11. [ ] Show API usage code
12. [ ] Run demo.py script

### Backup Plan
If live demo fails:
- Use pre-recorded video
- Show static screenshots
- Walk through code
- Use DEMO_INTERFACE.html

---

## Recording Tips

### Technical Setup
- **Screen Resolution**: 1920x1080
- **Recording Software**: OBS Studio / Camtasia
- **Audio**: Clear microphone, no background noise
- **Cursor**: Highlight on click
- **Zoom**: Zoom in on important parts

### Editing
- Add timestamps for chapters
- Include text overlays for key points
- Speed up waiting parts (installing, processing)
- Add background music (subtle)
- Include captions/subtitles

### Publishing
- **Title**: "API Security Tester - Complete Tutorial"
- **Description**: Include links to:
  - GitHub repo
  - Documentation
  - Installation guide
  - Support channels
- **Tags**: API security, pentesting, automation, Python, Flask
- **Thumbnail**: Eye-catching design with tool logo

---

## Quick Demo Script (2 min)

For quick presentations:

```
1. "Đây là API Security Tester"
2. Upload file spec → "Upload xong"
3. Nhập URL và credentials → "Cấu hình xong"
4. Chạy test → "Đang test..."
5. Kết quả → "Phát hiện X lỗ hổng"
6. Download báo cáo → "Done!"
7. "Nhanh, đơn giản, hiệu quả!"
```

---

## Presentation Slides Outline

### Slide 1: Title
- API Security Tester
- Automated API Security Testing Tool

### Slide 2: Problem
- APIs có nhiều lỗ hổng bảo mật
- Manual testing mất thời gian
- Thiếu automation tools

### Slide 3: Solution
- Web interface thân thiện
- Automated testing
- Professional reports

### Slide 4: Features
- Upload OpenAPI spec
- Multi-credential testing
- Multiple test types
- Real-time progress
- Detailed reports

### Slide 5: Demo
- Live demo hoặc video

### Slide 6: Results
- Dashboard screenshot
- Sample report

### Slide 7: Use Cases
- Security testing
- CI/CD integration
- Training

### Slide 8: Get Started
- GitHub link
- Installation steps
- Documentation

---

**Ready to record! 🎬**
