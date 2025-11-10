# 📊 Hướng Dẫn Báo Cáo 2 Trang

## 🎯 Tổng quan

Tool bây giờ tạo **2 báo cáo HTML riêng biệt** với giao diện đẹp và thông tin chi tiết:

### 📄 Trang 1: Tổng Quan (`report_overview.html`)
- Thống kê tổng quát
- Số lượng lỗ hổng theo mức độ (Critical, High, Medium)
- Phân loại theo loại lỗ hổng
- Danh sách tất cả API endpoints đã test
- Badge hiển thị số lỗ hổng cho mỗi endpoint

### 📋 Trang 2: Chi Tiết (`report_detail.html`)
- Chi tiết từng lỗ hổng
- Thông tin vai trò (role)
- Quyền hợp lệ vs quyền thực tế
- HTTP method và endpoint
- Bằng chứng (request, response)
- Có thể lọc theo mức độ (Critical/High/Medium/All)

## 🚀 Cách sử dụng

### 1. Chạy tool

```cmd
python main.py
```

### 2. Xem báo cáo

Tool sẽ tạo 3 file HTML trong thư mục `reports/html/`:

```
reports/html/
├── report_overview.html     ← Trang tổng quan (MỞ TRANG NÀY TRƯỚC)
├── report_detail.html       ← Trang chi tiết
└── report_YYYYMMDD.html     ← Báo cáo cũ (backward compatibility)
```

**Khuyến nghị:** Mở `report_overview.html` trước, sau đó click vào nút "Xem chi tiết lỗ hổng" để chuyển sang trang chi tiết.

## 📊 Nội dung Trang Tổng Quan

### Statistics Cards

```
┌─────────────┬─────────────┬─────────────┬─────────────┐
│  CRITICAL   │    HIGH     │   MEDIUM    │  TOTAL API  │
│      5      │      12     │      8      │     46      │
└─────────────┴─────────────┴─────────────┴─────────────┘
```

### Phân loại lỗ hổng

```
📊 Phân loại lỗ hổng
┌────────────────────────────────────────────┐
│ HORIZONTAL_PRIVILEGE_ESCALATION: 12        │
│ RBAC_BYPASS: 6                             │
│ BROKEN_AUTH: 8                             │
│ IDOR: 5                                    │
└────────────────────────────────────────────┘
```

### Danh sách API

```
🔍 Danh sách API đã kiểm tra (46 endpoints)
┌──────────────────────────────────────────────────────────┐
│ GET  /api/v1/users          [5 Critical] [2 High]        │
│ POST /api/v1/users          [✓ An toàn]                  │
│ GET  /api/v1/jobs           [3 Critical]                 │
│ ...                                                       │
└──────────────────────────────────────────────────────────┘
```

## 📋 Nội dung Trang Chi Tiết

### Lỗ hổng Card

```
┌─────────────────────────────────────────────────────────────┐
│ HORIZONTAL_PRIVILEGE_ESCALATION             [CRITICAL]     │
│ GET /api/v1/users/3                                         │
├─────────────────────────────────────────────────────────────┤
│ User 7 (user) có thể truy cập tài nguyên của user 3        │
│                                                             │
│ 🎭 Vai trò kẻ tấn công: user                               │
│ 🔧 HTTP Method: GET                                         │
│ ✓ Quyền hợp lệ: ❌ Không có quyền                          │
│ 🚨 Quyền thực tế: ⚠️ Có thể truy cập (Vượt quyền!)        │
│ 📊 Status mong đợi: 403 Forbidden                          │
│ 📊 Status thực tế: 200                                     │
│ 👤 User ID kẻ tấn công: 7                                  │
│ 🎯 Resource ID nạn nhân: 3                                 │
│                                                             │
│ 🔍 Bằng chứng                                              │
│ Request: GET /api/v1/users/3                               │
│ Response Status: 200                                        │
│ Response Body: {"id":3,"email":"user3@example.com"...}     │
└─────────────────────────────────────────────────────────────┘
```

### Filter theo mức độ

```
Lọc theo mức độ: [Tất cả] [Critical] [High] [Medium]
```

Click vào các button để lọc chỉ hiển thị lỗ hổng cần xem.

## 🎨 Giao diện

### Màu sắc theo mức độ

- **Critical**: 🔴 Đỏ (#ff6b6b)
- **High**: 🟠 Cam (#ffa000)
- **Medium**: 🟡 Vàng (#ffd54f)
- **Info**: 🔵 Xanh dương (#4fc3f7)

### Responsive Design

Báo cáo tự động điều chỉnh trên:
- 💻 Desktop
- 📱 Mobile
- 🖨️ Print (khi in, hide các nút không cần thiết)

## 📝 Ví dụ Output

### Console Output

```
INFO - ============================================================
INFO - Phase 7: Generating Reports
INFO - ============================================================
[+] Đã lưu báo cáo JSON -> reports/json/report_20251109_130520.json
[+] Đã lưu báo cáo tổng quan -> reports/html/report_overview.html
[+] Đã lưu báo cáo chi tiết -> reports/html/report_detail.html
INFO - ============================================================
INFO - ✓ Scan Complete!
INFO -   JSON Report: reports/json/report_20251109_130520.json
INFO -   HTML Overview: reports/html/report_overview.html
INFO -   HTML Detail: reports/html/report_detail.html
INFO -   HTML Classic: reports/html/report_20251109_130520.html
INFO -   Total Findings: 25
INFO - ============================================================
```

## 🔧 Tùy chỉnh

### Thay đổi màu sắc

Chỉnh sửa file `templates/report_overview.html` hoặc `templates/report_detail.html`:

```css
.stat-card.critical {
  background: linear-gradient(135deg, #ff6b6b 0%, #ee5a6f 100%);
}
```

### Thêm thông tin

Chỉnh sửa file `core/report_generator.py`:

```python
def generate_two_page_reports(...):
    # Thêm data mới vào đây
    custom_data = {...}
    
    overview_html = overview_template.render(
        ...,
        custom_data=custom_data  # Thêm vào template
    )
```

## 📊 So sánh với Báo cáo cũ

| Feature | Báo cáo cũ | Báo cáo mới |
|---------|-----------|-------------|
| Design | Đơn giản | Modern, gradient |
| Thống kê | Cơ bản | Dashboard đẹp |
| Lọc | Không | Có (filter by severity) |
| Chi tiết | Ít | Đầy đủ (role, quyền, bằng chứng) |
| Navigation | 1 page | 2 pages với navigation |
| Mobile | Không tối ưu | Responsive |
| Print | Cơ bản | Tối ưu cho in |

## 🎯 Best Practices

1. **Luôn mở trang Overview trước** để có cái nhìn tổng quan
2. **Sử dụng filter** trên trang Detail để tập trung vào Critical/High
3. **In báo cáo** nếu cần trình bày cho team
4. **Lưu trữ báo cáo** theo từng lần scan để so sánh tiến độ
5. **Share báo cáo** bằng cách copy 2 file HTML (overview + detail)

## ⚠️ Lưu ý

- Cả 2 file HTML phải **cùng thư mục** để navigation hoạt động
- Báo cáo cũ vẫn được tạo để **backward compatibility**
- JSON report vẫn được tạo để **automation/parsing**

## 🚀 Roadmap

- [ ] Export to PDF
- [ ] Compare reports (diff between scans)
- [ ] Email notification
- [ ] Dashboard tương tác (JavaScript charts)
- [ ] API để query findings

## 📞 Support

Nếu có vấn đề với báo cáo:
1. Check console output cho errors
2. Verify files được tạo trong `reports/html/`
3. Mở file HTML trong browser hiện đại (Chrome, Firefox, Edge)
4. Check templates trong `templates/` folder
