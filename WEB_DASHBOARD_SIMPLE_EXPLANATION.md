# 🎨 Web Dashboard - Giải Thích Ngắn Gọn

## 📊 Cái Gì Là Web Dashboard?

Thay vì chỉ có báo cáo HTML tĩnh, ta xây dựng một **ứng dụng web giao diện đẹp** chạy trên trình duyệt, có thể:
- ✅ Cấu hình scan ngay trên giao diện (không cần edit file)
- ✅ Xem progress scan **real-time** (tiến độ, bước hiện tại)
- ✅ Lưu trữ lịch sử scans, so sánh kết quả cũ-mới
- ✅ Xem báo cáo với search, filter, sort dễ dàng

---

## 🔄 Quy Trình Hoạt Động (Ngắn Gọn)

### **Bước 1: User vào Dashboard → Điền Form**
```
Người dùng mở: http://localhost:5000/dashboard
├─ Điền API URL: http://127.0.0.1:8080/api/v1
├─ Thêm test users: admin, hr, user
├─ Chọn test phases cần chạy
├─ Cài đặt advanced options (rate limit, timeout)
└─ Click [🚀 Run Scan]
```

### **Bước 2: Scan Bắt Đầu → Xem Progress Real-time**
```
Dashboard hiển thị:
├─ ⏳ Progress bar: 36% (18/50 endpoints)
├─ 📊 Phase hiện tại: "Phase 3: IDOR Testing"
├─ 🔴 Findings tally: 3 Critical, 5 High, 2 Medium
├─ 📝 Live log: từng bước test được log ngay
└─ ⏱️ Time: Elapsed 4m 5s, Est. 7m 30s remaining
```

### **Bước 3: Scan Xong → Xem Báo Cáo**
```
Báo cáo tự động được tạo:
├─ 📊 Overview Page (thống kê, charts)
├─ 📋 Details Page (danh sách lỗ hổng, search, filter)
├─ 💾 Lưu vào Database (SQLite)
└─ 📥 Export: JSON, CSV, PDF
```

---

## 💡 INPUT/OUTPUT Cụ Thể

### **INPUT (User cung cấp):**

**Form có 6 phần:**

1. **Basic Settings**
   - Tên scan
   - API URL (bắt buộc)
   - Mô tả

2. **Authentication**
   - Kiểu auth (token, basic, oauth)
   - Login endpoint
   - Token field

3. **Test Users**
   - Admin email + password
   - HR email + password
   - User email + password
   - (Có thể add thêm user)

4. **Sample IDs** (để test IDOR)
   - User IDs: 1,2,3,4,5
   - Resume IDs: 1,2,3,4,5
   - Company IDs: 1,2,3

5. **Test Phases** (checkboxes)
   - ☑️ Auth tests
   - ☑️ IDOR tests
   - ☑️ RBAC tests
   - ☑️ Vertical escalation
   - ☑️ Token manipulation
   - ☑️ HR-specific
   - ☐ Mass assignment

6. **Advanced**
   - Rate limit (ms)
   - Timeout (s)
   - Safe mode (ON/OFF)
   - Proxy (optional)

---

### **OUTPUT (Hệ thống tạo):**

**Khi scan chạy:**
- WebSocket stream → Real-time progress data
- Live log entries → console-style output
- Findings tally → count critical/high/medium/low

**Khi scan xong:**
- Database → Lưu scan record + tất cả findings
- JSON file → Raw data format
- HTML overview → Dashboard view (thống kê)
- HTML details → Searchable vulnerabilities list
- CSV export → Excel-friendly format
- PDF → Printable report

---

## 🏗️ Kiến Trúc (Rất Đơn Giản)

```
┌─────────────────────────────────────┐
│   Frontend (React hoặc Vue)         │
│   ├─ Config form                    │
│   ├─ Scan status page (real-time)   │
│   ├─ Reports viewer                 │
│   └─ Dashboard (statistics)         │
└──────────┬──────────────────────────┘
           │ HTTP API calls
┌──────────▼──────────────────────────┐
│   Backend (Flask hoặc FastAPI)      │
│   ├─ Save config                    │
│   ├─ Start scan (background)        │
│   ├─ Stream progress (WebSocket)    │
│   ├─ Store findings                 │
│   └─ Generate reports               │
└──────────┬──────────────────────────┘
           │ Read/Write
┌──────────▼──────────────────────────┐
│   Database (SQLite)                 │
│   ├─ scans table                    │
│   ├─ findings table                 │
│   └─ configurations table           │
└─────────────────────────────────────┘
```

---

## 🚀 API Endpoints (Chủ Yếu)

```
POST   /api/scans              ← User nhấn [Run Scan]
GET    /api/scans/{id}/status  ← Frontend poll tiến độ
GET    /api/scans/{id}         ← Xem chi tiết scan
GET    /api/scans/{id}/findings ← Get tất cả findings
GET    /api/configs            ← Load saved configs
POST   /api/configs            ← Save config
```

---

## 📱 Giao Diện Trông Như Thế Nào?

### **Trang 1: Configuration**
```
┌─────────────────────────────────────┐
│  API Security Tester - Config       │
├─────────────────────────────────────┤
│                                     │
│  API Base URL: [_________________] │
│  Auth Type: [Token ▼]              │
│  Login Endpoint: [___________]     │
│                                     │
│  Test Users:                        │
│  [Admin] admin@gmail.com  [x]      │
│  [HR]    hr1@gmail.com    [x]      │
│  [User]  user1@gmail.com  [x]      │
│  [+ Add User]                       │
│                                     │
│  Sample IDs: 1,2,3,4,5              │
│                                     │
│  Test Phases: ☑️Auth ☑️IDOR ☑️RBAC │
│               ☑️Vertical ☑️Token    │
│               ☑️HR ☐Mass            │
│                                     │
│  [💾 Save] [🚀 Run Scan] [↺ Reset] │
│                                     │
└─────────────────────────────────────┘
```

### **Trang 2: Scan Progress (Real-time)**
```
┌─────────────────────────────────────┐
│  🔄 Scan in Progress                │
├─────────────────────────────────────┤
│                                     │
│  Progress: [████████░░░░░] 36%      │
│  Phase: Phase 3: IDOR Testing       │
│  Endpoint: GET /api/v1/resumes/1   │
│  Time: 4m 5s elapsed, ~7m 30s left  │
│                                     │
│  Findings:                          │
│  🔴 Critical: 3   🟠 High: 5       │
│  🟡 Medium: 2     📊 Total: 10     │
│                                     │
│  Live Log:                          │
│  [14:30:45] Testing IDOR on...     │
│  [14:30:46] Found vulnerability    │
│  [14:30:47] Testing RBAC on...     │
│                                     │
│  [⏸️ Pause] [⏹️ Stop]              │
│                                     │
└─────────────────────────────────────┘
```

### **Trang 3: Reports Overview**
```
┌─────────────────────────────────────┐
│  📊 Scan Report - Production API    │
├─────────────────────────────────────┤
│                                     │
│  ┌────┬────┬────┬────┐             │
│  │🔴3 │🟠5 │🟡8 │50  │             │
│  │Crit│High│Med │Test│             │
│  └────┴────┴────┴────┘             │
│                                     │
│  ┌──────────┬──────────┐            │
│  │Severity  │Endpoints │            │
│  │Chart     │Chart     │            │
│  └──────────┴──────────┘            │
│                                     │
│  Scan History:                      │
│  • 2025-12-07: 18 findings          │
│  • 2025-12-06: 21 findings          │
│  • 2025-12-05: 19 findings          │
│                                     │
│  [📋 Details] [💾 JSON] [📄 PDF]   │
│                                     │
└─────────────────────────────────────┘
```

### **Trang 4: Reports Details (Searchable)**
```
┌─────────────────────────────────────┐
│  🔍 [Search...] [All][Crit][High]  │
├─────────────────────────────────────┤
│                                     │
│  ╔═════════════════════════════════╗│
│  ║ 🔴 CRITICAL - RBAC_BYPASS      ║│
│  ║ DELETE /api/v1/resumes/{id}     ║│
│  ║ HR can delete (shouldn't!)      ║│
│  ║                                 ║│
│  ║ Expected: 403 Forbidden         ║│
│  ║ Actual: 200 OK ⚠️               ║│
│  ║                                 ║│
│  ║ Fix: Check role before DELETE   ║│
│  ║ [📋 Copy] [More ▼]              ║│
│  ╚═════════════════════════════════╝│
│                                     │
│  ╔═════════════════════════════════╗│
│  ║ 🟠 HIGH - IDOR                  ║│
│  ║ GET /api/v1/users/{id}          ║│
│  ║ User see other users' data      ║│
│  ║ ...                             ║│
│  ╚═════════════════════════════════╝│
│                                     │
└─────────────────────────────────────┘
```

---

## 💾 Dữ Liệu Được Lưu Ở Đâu?

**Database (SQLite file: `scans.db`)**

```
Scans Table:
├─ Scan ID
├─ Name
├─ Base URL
├─ Status (running/completed/failed)
├─ Started time, Completed time
├─ Finding counts (critical, high, medium)
└─ Configuration (JSON)

Findings Table:
├─ Finding ID
├─ Scan ID
├─ Type (RBAC_BYPASS, IDOR, etc.)
├─ Severity (CRITICAL, HIGH, MEDIUM)
├─ Endpoint
├─ Description
├─ Evidence (request/response)
└─ How to fix

Configurations Table:
├─ Config ID
├─ Name
├─ Base URL
├─ Auth config (JSON)
├─ Test users (JSON)
└─ Permission rules (JSON)
```

---

## ⚡ So Sánh: Cũ vs Mới

### **HIỆN TẠI (Static HTML)**
```
❌ Chỉ là báo cáo tĩnh
❌ Không thể cấu hình trên giao diện
❌ Không xem được progress real-time
❌ Không có lịch sử scans
❌ Phải copy file HTML để share
```

### **WEB DASHBOARD (Mới)**
```
✅ Ứng dụng web động
✅ Config trên giao diện (user-friendly)
✅ Xem progress live (%)
✅ Lưu lịch sử, so sánh scans
✅ Dùng đường link (http://localhost:5000)
✅ Multiple users có thể dùng cùng lúc
✅ Export nhiều format (JSON, CSV, PDF)
```

---

## 📈 Lợi Ích Cụ Thể

| Tính Năng | Lợi Ích |
|-----------|---------|
| **Real-time Progress** | Người dùng biết scan còn bao lâu |
| **Config GUI** | Không cần edit file code |
| **Search/Filter** | Dễ tìm vulnerabilities cụ thể |
| **Database** | So sánh scans cũ vs mới, track progress |
| **Multi-format Export** | Share với team, in report |
| **Live Log** | Debug nếu scan bị lỗi |

---

## 🎯 Tóm Tắt 1 Câu

**Web Dashboard = Từ báo cáo HTML tĩnh → Ứng dụng web tương tác, cấu hình dễ, xem progress real-time, lưu trữ lịch sử, export nhiều format.**

---

## 🚀 Để Bắt Đầu

**Backend cần:**
- Flask hoặc FastAPI (Python web framework)
- SQLite database
- Integrate với existing main.py scanner

**Frontend cần:**
- React hoặc Vue.js
- Giao diện form, progress bar, charts
- Connect tới backend API

**Timeline:** 2-4 tuần (nếu 2-3 người)

---

**File:** `WEB_DASHBOARD_SIMPLE_EXPLANATION.md`

Đó là giải thích ngắn gọn. Bạn muốn biết:
1. **Những file cần tạo/sửa** để implement?
2. **Technology stack cụ thể** (React vs Vue)?
3. **Architecture diagram chi tiết**?
4. **Deployment strategy** (local dev, production)?
