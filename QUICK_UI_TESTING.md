# 🎨 Quick UI Testing Guide

## Vấn đề:
- Mỗi lần sửa giao diện phải chạy lại `python main.py` (mất 2-5 phút)
- Không hiệu quả khi chỉ muốn sửa CSS/HTML

## Giải pháp: 3 cách test giao diện NHANH!

---

## ⚡ Cách 1: Manual Update (NHANH NHẤT - 5 giây)

### Workflow:
1. Sửa file trong `templates/` (report_detail.html hoặc report_overview.html)
2. Chạy: `update_templates.bat`
3. Refresh browser (F5)
4. Lặp lại bước 1-3

### Lệnh:
```bash
# Copy templates to reports
update_templates.bat
```

---

## 🚀 Cách 2: Update + Open (10 giây)

### Workflow:
1. Sửa file trong `templates/`
2. Chạy: `update_and_open.bat`
3. Browser tự động mở với thay đổi mới

### Lệnh:
```bash
# Update và mở browser
update_and_open.bat
```

---

## 🔥 Cách 3: Live Reload (TỰ ĐỘNG - 0.5 giây)

### Workflow:
1. Chạy script: `python live_reload.py`
2. Mở browser: `reports/html/report_detail.html`
3. Sửa `templates/report_detail.html`
4. **TỰ ĐỘNG** copy sang `reports/html/`
5. Refresh browser (F5) để xem
6. Lặp lại bước 3-5

### Lệnh:
```bash
# Start live reload watcher
python live_reload.py

# Output:
# ============================================================
#   🔥 Live Reload - Template Watcher
# ============================================================
# 
# Watching for changes in templates/
# Press Ctrl+C to stop
# 
# 🔄 Detected change in report_detail.html
# ✓ Updated report_detail.html
# ✅ Reports updated! Refresh browser (F5)
```

---

## 📝 Example: Sửa màu background

### Before:
```html
<!-- templates/report_detail.html -->
<style>
  body {
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  }
</style>
```

### Steps:
1. Chạy: `python live_reload.py` (Terminal 1)
2. Mở: `reports/html/report_detail.html` (Browser)
3. Sửa thành màu khác:
   ```html
   <style>
     body {
       background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
     }
   </style>
   ```
4. Save file (Ctrl+S)
5. Live reload script tự động copy
6. Refresh browser (F5)
7. Thấy màu mới ngay lập tức! ✨

---

## 🎯 Use Cases:

### Chỉ cần sửa CSS/HTML:
✅ Dùng **Live Reload** (Cách 3)
- Không cần chạy lại tool
- Thấy kết quả ngay lập tức

### Cần data mới từ tool:
❌ Phải chạy lại `python main.py`
- Khi thêm field mới vào findings
- Khi thay đổi logic test
- Khi cần data mới từ API

### Sửa nhiều files cùng lúc:
✅ Dùng **Manual Update** (Cách 1)
- Sửa overview + detail
- Chạy 1 lần `update_templates.bat`
- Refresh cả 2 tabs

---

## 📂 File Structure:

```
api-security-tester/
├── templates/              # ← EDIT HERE
│   ├── report_overview.html
│   └── report_detail.html
├── reports/
│   └── html/              # ← AUTO UPDATED
│       ├── report_overview.html
│       └── report_detail.html
├── update_templates.bat   # Manual update script
├── update_and_open.bat    # Update + open browser
└── live_reload.py         # Live reload watcher
```

---

## 💡 Pro Tips:

1. **Keep browser tab open**
   - Không đóng tab reports/html/report_detail.html
   - Chỉ cần F5 để refresh

2. **Use VS Code split view**
   - Left: Edit templates/report_detail.html
   - Right: Browser preview
   - Save + F5 → See changes instantly

3. **Git workflow**
   - Chỉ commit files trong `templates/`
   - Không commit `reports/html/` (generated files)

4. **CSS debugging**
   - Dùng browser DevTools (F12)
   - Sửa trực tiếp trong DevTools để test
   - Copy CSS về templates/ khi OK
   - Chạy update script

---

## ⚠️ Lưu ý:

- Live reload **CHỈ copy files**, không chạy lại tool
- Data trong report vẫn là data cũ từ lần chạy trước
- Nếu cần data mới → Phải chạy `python main.py`

---

## 🎊 Kết luận:

**Trước:**
```
Sửa CSS → Chạy main.py (3 phút) → Mở report → Xem kết quả
Không thích → Sửa lại → Chạy main.py (3 phút) → ...
= 10 lần sửa = 30 phút 😫
```

**Sau:**
```
Sửa CSS → Save (Ctrl+S) → Refresh (F5) → Xem kết quả
Không thích → Sửa lại → Save → F5 → ...
= 10 lần sửa = 2 phút 🚀
```

**Tiết kiệm 28 phút! 🎉**
