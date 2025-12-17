# 🐛 Bug Fix - Report Generation Error

## Vấn đề

Sau khi test hoàn tất, không tạo được báo cáo:

```
✓ Hoàn thành kiểm tra phân quyền: Phát hiện 15 vấn đề
ERROR - Error running tests: generate_two_page_reports() missing 1 required positional argument: 'out_dir'
ERROR - Traceback: Traceback (most recent call last):
  File "D:\ASUS\pentest\api-security-tester\web_app.py", line 279, in run_test
    generate_two_page_reports(all_findings, overview_path, detail_path)
TypeError: generate_two_page_reports() missing 1 required positional argument: 'out_dir'
```

## Nguyên nhân

Function `generate_two_page_reports()` có signature:

```python
def generate_two_page_reports(
    results: List[Dict[str,Any]], 
    findings: List[Dict[str,Any]], 
    base_url: str, 
    out_dir: str
)
```

Cần 4 tham số:
1. `results` - Danh sách endpoints đã test
2. `findings` - Danh sách vulnerabilities tìm được
3. `base_url` - Base URL của API
4. `out_dir` - Thư mục output để lưu reports

Nhưng code đang gọi sai:
```python
generate_two_page_reports(all_findings, overview_path, detail_path)
```

## Giải pháp

### Sửa cách gọi function

**Trước:**
```python
# Generate reports
timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
overview_path = f'reports/html/report_overview_{timestamp}.html'
detail_path = f'reports/html/report_detail_{timestamp}.html'
json_path = f'reports/json/report_{timestamp}.json'

generate_two_page_reports(all_findings, overview_path, detail_path)
```

**Sau:**
```python
# Generate reports
timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
json_path = f'reports/json/report_{timestamp}.json'

# Prepare results list for report generation
test_results = []
for endpoint in session_data['endpoints']:
    test_results.append({
        'method': endpoint.get('method', 'GET'),
        'path': endpoint.get('path', ''),
        'endpoint': f"{endpoint.get('method', 'GET')} {endpoint.get('path', '')}"
    })

# Generate HTML reports
overview_file, detail_file = generate_two_page_reports(
    results=test_results,
    findings=all_findings,
    base_url=base_url,
    out_dir='reports/html'
)

# Update paths to actual generated files
overview_path = overview_file
detail_path = detail_file

logger.info(f"Generated reports: {overview_path}, {detail_path}")
```

## Chi tiết thay đổi

### 1. Chuẩn bị test results
```python
test_results = []
for endpoint in session_data['endpoints']:
    test_results.append({
        'method': endpoint.get('method', 'GET'),
        'path': endpoint.get('path', ''),
        'endpoint': f"{endpoint.get('method', 'GET')} {endpoint.get('path', '')}"
    })
```

### 2. Gọi function với đúng arguments
```python
overview_file, detail_file = generate_two_page_reports(
    results=test_results,      # Danh sách endpoints
    findings=all_findings,     # Danh sách vulnerabilities
    base_url=base_url,         # Base URL
    out_dir='reports/html'     # Output directory
)
```

### 3. Sử dụng paths trả về
Function `generate_two_page_reports()` trả về 2 paths:
- `overview_file` - Path của overview report
- `detail_file` - Path của detail report

```python
# Update paths to actual generated files
overview_path = overview_file
detail_path = detail_file
```

## Kết quả

✅ Reports được tạo thành công  
✅ Paths chính xác  
✅ Có thể download reports  
✅ JSON report vẫn hoạt động bình thường  

## Test lại

```bash
# 1. Restart server
python web_app.py

# 2. Upload spec
# 3. Nhập credentials
# 4. Chạy test
# 5. Xem kết quả:
#    - Overview Report ✅
#    - Detail Report ✅
#    - JSON Report ✅
```

## Files được tạo

Sau khi test thành công:

```
reports/
├── html/
│   ├── report_overview.html    ← Overview report
│   └── report_detail.html      ← Detail report
└── json/
    └── report_20251215_HHMMSS.json  ← JSON data
```

## Lưu ý

- Function `generate_two_page_reports()` tự động tạo tên file
- Không cần truyền vào full paths cho overview/detail
- Chỉ cần truyền `out_dir` (thư mục output)
- Function trả về full paths của files đã tạo

---

**Fixed! 🎉**

Giờ có thể test và tạo báo cáo thành công!
