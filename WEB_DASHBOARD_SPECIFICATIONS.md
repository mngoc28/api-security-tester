# 🎯 Web Dashboard - Input/Output Specifications

**Phương Án 2: Interactive Web Dashboard**

---

## 📋 Mục Lục

1. [Kiến Trúc Tổng Quan](#kiến-trúc-tổng-quan)
2. [Input Specifications](#input-specifications)
3. [Output Specifications](#output-specifications)
4. [API Endpoints](#api-endpoints)
5. [Data Flow](#data-flow)
6. [Database Schema](#database-schema)

---

## 🏗️ Kiến Trúc Tổng Quan

```
┌─────────────────────────────────────────────────────────────────┐
│                    WEB DASHBOARD SYSTEM                         │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │              FRONTEND (React/Vue)                        │  │
│  │  ┌────────────────────────────────────────────────────┐ │  │
│  │  │ Dashboard  │ Reports │ Config │ Scan Status │ Admin│ │  │
│  │  └────────────────────────────────────────────────────┘ │  │
│  └──────────────────────────────────────────────────────────┘  │
│         ↑                                         ↓             │
│         │         REST API (HTTP/JSON)           │             │
│         ↑                                         ↓             │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │            BACKEND (Flask/FastAPI)                       │  │
│  │  ├─ API Routes                                          │  │
│  │  ├─ Business Logic                                      │  │
│  │  ├─ File Management                                     │  │
│  │  ├─ Real-time Updates (WebSocket)                       │  │
│  │  └─ Report Generation                                   │  │
│  └──────────────────────────────────────────────────────────┘  │
│         ↑                                         ↓             │
│         │         Database Queries               │             │
│         ↑                                         ↓             │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │            DATABASE (SQLite/PostgreSQL)                  │  │
│  │  ├─ Scans table                                         │  │
│  │  ├─ Findings table                                      │  │
│  │  ├─ Configurations table                                │  │
│  │  ├─ Users table (future)                                │  │
│  │  └─ Audit logs table                                    │  │
│  └──────────────────────────────────────────────────────────┘  │
│                                                                 │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │       SCANNER (Python - main.py Integration)             │  │
│  │  ├─ Auth Tests                                          │  │
│  │  ├─ IDOR Tests                                          │  │
│  │  ├─ RBAC Tests                                          │  │
│  │  ├─ HR Tests                                            │  │
│  │  └─ Report Generation                                   │  │
│  └──────────────────────────────────────────────────────────┘  │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

---

## 📥 INPUT SPECIFICATIONS

### **1. Scan Configuration Input**

#### **Source:** Dashboard Configuration Page

```javascript
// INPUT OBJECT: ScanConfig
{
  // Basic Settings
  "scan_name": "API Test - Production",
  "base_url": "http://127.0.0.1:8080/api/v1",
  "description": "Security test for HR module",
  
  // Authentication Settings
  "auth": {
    "type": "token",  // token, basic, oauth2
    "login_endpoint": "/auth/login",
    "username_field": "email",
    "password_field": "password",
    "token_field": "access_token",  // response field with token
    "token_type": "Bearer"  // Bearer, Basic, etc
  },
  
  // Test Users
  "test_users": [
    {
      "id": "admin_1",
      "email": "admin@gmail.com",
      "password": "123456",
      "role": "admin",
      "enabled": true
    },
    {
      "id": "hr_1",
      "email": "hr1@gmail.com",
      "password": "123456",
      "role": "hr",
      "enabled": true
    },
    {
      "id": "user_1",
      "email": "user1@gmail.com",
      "password": "123456",
      "role": "user",
      "enabled": true
    }
  ],
  
  // Sample IDs for IDOR Testing
  "sample_ids": {
    "user_ids": [1, 2, 3, 4, 5],
    "resume_ids": [1, 2, 3, 4, 5],
    "company_ids": [1, 2, 3],
    "job_ids": [1, 2, 3, 4, 5]
  },
  
  // Test Phases to Enable/Disable
  "test_phases": {
    "baseline_auth": true,
    "idor": true,
    "rbac": true,
    "vertical_privilege": true,
    "token_manipulation": true,
    "hr_specific": true,
    "mass_assignment": true
  },
  
  // Advanced Options
  "advanced": {
    "rate_limit_ms": 300,
    "timeout_seconds": 30,
    "safe_mode": true,  // Don't delete/modify data
    "follow_redirects": true,
    "verify_ssl": false,
    "proxy": null  // http://127.0.0.1:8080
  },
  
  // Permission Rules (optional - override defaults)
  "permission_rules": {
    "/api/v1/resumes": {
      "GET": ["admin", "hr", "user"],
      "POST": ["admin", "hr", "user"],
      "DELETE": ["admin"]
    },
    "/api/v1/users": {
      "GET": ["admin"],
      "POST": ["admin"],
      "DELETE": ["admin"]
    }
  },
  
  // HR-Specific Rules
  "hr_rules": {
    "resumes": {
      "can_view_all": true,
      "can_update_own_company_only": true,
      "can_delete": false,
      "can_create_for_other_company": false
    },
    "companies": {
      "read_only": true
    }
  }
}
```

#### **Input Format: JSON + Form UI**

```html
<!-- CONFIGURATION PAGE FORM -->
<form class="scan-config-form">
  
  <!-- SECTION 1: Basic Settings -->
  <fieldset>
    <legend>📋 Basic Settings</legend>
    
    <div class="form-group">
      <label for="scanName">Scan Name</label>
      <input id="scanName" type="text" placeholder="e.g., API Test - Production">
      <small>Friendly name for this scan configuration</small>
    </div>
    
    <div class="form-group">
      <label for="baseUrl">API Base URL *</label>
      <input id="baseUrl" type="url" placeholder="http://127.0.0.1:8080/api/v1" required>
      <button type="button" onclick="testConnection()">🔗 Test Connection</button>
    </div>
    
    <div class="form-group">
      <label for="description">Description</label>
      <textarea id="description" placeholder="What is this API? Why are you testing it?"></textarea>
    </div>
  </fieldset>
  
  <!-- SECTION 2: Authentication Settings -->
  <fieldset>
    <legend>🔐 Authentication Settings</legend>
    
    <div class="form-group">
      <label for="authType">Authentication Type *</label>
      <select id="authType">
        <option value="token">Token-based (JWT, API Key)</option>
        <option value="basic">Basic Auth</option>
        <option value="oauth2">OAuth 2.0</option>
        <option value="none">None / Public API</option>
      </select>
    </div>
    
    <div class="form-group" id="tokenAuthFields">
      <label for="loginEndpoint">Login Endpoint *</label>
      <input id="loginEndpoint" type="text" placeholder="/auth/login">
      
      <label for="tokenField">Token Field (response) *</label>
      <input id="tokenField" type="text" placeholder="access_token">
      
      <label for="tokenType">Token Type</label>
      <input id="tokenType" type="text" placeholder="Bearer" value="Bearer">
    </div>
  </fieldset>
  
  <!-- SECTION 3: Test Users -->
  <fieldset>
    <legend>👥 Test Users</legend>
    
    <div id="usersList">
      <!-- Users dynamically added here -->
      <div class="user-card">
        <input type="text" placeholder="Email" value="admin@gmail.com">
        <input type="password" placeholder="Password">
        <select>
          <option value="admin">Admin</option>
          <option value="hr">HR</option>
          <option value="user">User</option>
        </select>
        <input type="checkbox" checked> Enabled
        <button type="button" class="delete-btn">Remove</button>
      </div>
    </div>
    
    <button type="button" onclick="addUser()" class="add-btn">+ Add User</button>
    <small>At least 2 users (different roles) are recommended</small>
  </fieldset>
  
  <!-- SECTION 4: Sample IDs for IDOR -->
  <fieldset>
    <legend>🎯 Sample IDs (for IDOR Testing)</legend>
    
    <div class="form-group">
      <label for="userIds">User IDs (comma-separated) *</label>
      <input id="userIds" type="text" placeholder="1,2,3,4,5" value="1,2,3,4,5">
    </div>
    
    <div class="form-group">
      <label for="resumeIds">Resume IDs (comma-separated)</label>
      <input id="resumeIds" type="text" placeholder="1,2,3,4,5">
    </div>
    
    <div class="form-group">
      <label for="companyIds">Company IDs (comma-separated)</label>
      <input id="companyIds" type="text" placeholder="1,2,3">
    </div>
    
    <small>Tool will test if user_1 can access user_2's data (IDOR)</small>
  </fieldset>
  
  <!-- SECTION 5: Test Phases -->
  <fieldset>
    <legend>⚙️ Test Phases to Run</legend>
    
    <label>
      <input type="checkbox" name="phases" value="baseline_auth" checked> 
      Baseline Authentication Tests
    </label>
    
    <label>
      <input type="checkbox" name="phases" value="idor" checked>
      IDOR (Horizontal Privilege Escalation) Tests
    </label>
    
    <label>
      <input type="checkbox" name="phases" value="rbac" checked>
      RBAC (Role-Based Access Control) Tests
    </label>
    
    <label>
      <input type="checkbox" name="phases" value="vertical_privilege" checked>
      Vertical Privilege Escalation Tests
    </label>
    
    <label>
      <input type="checkbox" name="phases" value="token_manipulation" checked>
      Token Manipulation Tests
    </label>
    
    <label>
      <input type="checkbox" name="phases" value="hr_specific" checked>
      HR-Specific Tests (Resumes, Companies, Jobs)
    </label>
    
    <label>
      <input type="checkbox" name="phases" value="mass_assignment">
      Mass Assignment Tests
    </label>
  </fieldset>
  
  <!-- SECTION 6: Advanced Options -->
  <fieldset>
    <legend>⚡ Advanced Options</legend>
    
    <div class="form-group">
      <label for="rateLimit">Rate Limit (ms between requests)</label>
      <input id="rateLimit" type="number" value="300" min="0" max="5000" step="100">
    </div>
    
    <div class="form-group">
      <label for="timeout">Request Timeout (seconds)</label>
      <input id="timeout" type="number" value="30" min="5" max="120">
    </div>
    
    <div class="form-group">
      <label>
        <input type="checkbox" id="safeMode" checked>
        Safe Mode (Don't delete/modify data)
      </label>
      <small>Recommended: ON. When OFF, scanner can DELETE data for testing</small>
    </div>
    
    <div class="form-group">
      <label for="proxy">HTTP Proxy (optional)</label>
      <input id="proxy" type="text" placeholder="http://127.0.0.1:8080">
    </div>
  </fieldset>
  
  <!-- BUTTONS -->
  <div class="form-buttons">
    <button type="submit" class="btn-primary">💾 Save Configuration</button>
    <button type="button" onclick="runScan()" class="btn-success">🚀 Run Scan Now</button>
    <button type="reset" class="btn-secondary">↺ Reset</button>
  </div>
</form>
```

---

### **2. Command-Line Input (Legacy Support)**

Tool vẫn hỗ trợ file `config/settings.py`:

```python
# config/settings.py
BASE_URL = "http://127.0.0.1:8080/api/v1"

TEST_USERS = [
    {"email": "admin@gmail.com", "password": "123456", "role": "admin"},
    {"email": "hr1@gmail.com", "password": "123456", "role": "hr"},
    {"email": "user1@gmail.com", "password": "123456", "role": "user"},
]

SAMPLE_IDS = [1, 2, 3, 4, 5]

# Rate limiting
RATE_LIMIT_SLEEP = 0.3

# Safe mode
SAFE_MODE = True

# Additional settings
LOGIN_ENDPOINT = "/api/v1/auth/login"
```

Dashboard sẽ:
1. Load từ `config/settings.py` nếu file tồn tại
2. Allow edit via web form
3. Save changes lại vào database (SQLite)
4. Fallback to `config/settings.py` nếu database không có

---

## 📤 OUTPUT SPECIFICATIONS

### **1. Scan Execution Output**

#### **Real-time Stream (WebSocket)**

```javascript
// OUTPUT: Real-time scan progress (sent via WebSocket every 1-2 seconds)

{
  "event": "scan_progress",
  "scan_id": "scan_20251207_143022",
  "status": "running",
  "current_phase": "Phase 3: IDOR Testing",
  "phase_progress": {
    "current_phase_number": 3,
    "total_phases": 9,
    "percentage": 33.33
  },
  "overall_progress": {
    "endpoints_tested": 18,
    "total_endpoints": 50,
    "percentage": 36
  },
  "findings_summary": {
    "critical": 3,
    "high": 5,
    "medium": 2,
    "total": 10
  },
  "elapsed_time_seconds": 245,
  "estimated_remaining_seconds": 450,
  "current_endpoint": "GET /api/v1/resumes/1",
  "log_entries": [
    {
      "timestamp": "2025-12-07T14:30:45.123Z",
      "level": "INFO",
      "message": "Testing IDOR on /api/v1/resumes/{id}"
    },
    {
      "timestamp": "2025-12-07T14:30:46.456Z",
      "level": "WARNING",
      "message": "Found potential vulnerability: User can access other users' data"
    }
  ]
}
```

#### **HTML UI: Scan Status Page**

```html
<!-- SCAN STATUS PAGE (real-time updates via WebSocket) -->

<div class="scan-status">
  <h2>🔄 Scan in Progress</h2>
  
  <!-- PROGRESS OVERVIEW -->
  <div class="progress-section">
    <div class="progress-card">
      <h3>Overall Progress</h3>
      <progress value="36" max="100"></progress>
      <p>36% complete (18/50 endpoints)</p>
      <small>Elapsed: 4m 5s | Est. remaining: 7m 30s</small>
    </div>
    
    <div class="progress-card">
      <h3>Current Phase</h3>
      <progress value="33" max="100"></progress>
      <p>Phase 3: IDOR Testing</p>
      <small>Currently testing: GET /api/v1/resumes/1</small>
    </div>
  </div>
  
  <!-- FINDINGS TALLY -->
  <div class="findings-tally">
    <div class="tally-card critical">
      <h4>🔴 Critical</h4>
      <span class="count">3</span>
    </div>
    <div class="tally-card high">
      <h4>🟠 High</h4>
      <span class="count">5</span>
    </div>
    <div class="tally-card medium">
      <h4>🟡 Medium</h4>
      <span class="count">2</span>
    </div>
    <div class="tally-card total">
      <h4>📊 Total</h4>
      <span class="count">10</span>
    </div>
  </div>
  
  <!-- LIVE LOG -->
  <div class="live-log">
    <h3>Live Log</h3>
    <div class="log-entries">
      <div class="log-entry info">
        <span class="time">14:30:45</span>
        <span class="level">INFO</span>
        <span class="message">Testing IDOR on /api/v1/resumes/{id}</span>
      </div>
      <div class="log-entry warning">
        <span class="time">14:30:46</span>
        <span class="level">WARNING</span>
        <span class="message">🚨 Found potential vulnerability: User can access other users' data</span>
      </div>
    </div>
  </div>
  
  <!-- ACTIONS -->
  <div class="scan-actions">
    <button onclick="pauseScan()" class="btn-warning">⏸️ Pause</button>
    <button onclick="stopScan()" class="btn-danger">⏹️ Stop</button>
    <button onclick="viewLiveResults()" class="btn-info">📊 View Results (Live)</button>
  </div>
</div>
```

---

### **2. Scan Results Output**

#### **Database Storage**

```
DATABASE: scans.db

TABLE: scans
├─ id (primary key)
├─ scan_name
├─ base_url
├─ started_at
├─ completed_at
├─ duration_seconds
├─ status (completed, failed, stopped)
├─ total_endpoints
├─ critical_count
├─ high_count
├─ medium_count
├─ low_count
└─ config (JSON blob)

TABLE: findings
├─ id (primary key)
├─ scan_id (foreign key)
├─ type (RBAC_BYPASS, IDOR, BROKEN_AUTH, etc.)
├─ severity (CRITICAL, HIGH, MEDIUM, LOW)
├─ endpoint
├─ method (GET, POST, PUT, DELETE)
├─ description
├─ details (JSON blob)
├─ evidence (JSON blob)
└─ created_at

TABLE: configurations
├─ id
├─ config_name
├─ base_url
├─ auth_config (JSON)
├─ test_users (JSON)
├─ permission_rules (JSON)
├─ created_at
└─ updated_at
```

---

### **3. Report Output - Multiple Formats**

#### **A. JSON Report**

```json
{
  "scan_id": "scan_20251207_143022",
  "scan_name": "API Test - Production",
  "base_url": "http://127.0.0.1:8080/api/v1",
  "started_at": "2025-12-07T14:25:22.123Z",
  "completed_at": "2025-12-07T14:35:45.456Z",
  "duration_seconds": 623,
  "summary": {
    "total_endpoints": 50,
    "endpoints_tested": 50,
    "findings": {
      "critical": 3,
      "high": 5,
      "medium": 8,
      "low": 2
    },
    "test_coverage": "100%",
    "security_score": 42  // 0-100 scale
  },
  "findings": [
    {
      "id": "finding_001",
      "type": "RBAC_BYPASS",
      "severity": "CRITICAL",
      "endpoint": "DELETE /api/v1/resumes/{id}",
      "description": "HR role can delete resumes (should not be allowed)",
      "details": {
        "role": "hr",
        "http_method": "DELETE",
        "expected_status": 403,
        "actual_status": 200
      },
      "evidence": {
        "request": {
          "method": "DELETE",
          "path": "/api/v1/resumes/1",
          "headers": {"Authorization": "Bearer <token>"}
        },
        "response": {
          "status_code": 200,
          "body": {"message": "Resume deleted"}
        }
      },
      "remediation": {
        "description": "Remove DELETE permission for HR role",
        "fix": "Check user role before allowing DELETE",
        "code_example": "if role != 'admin': return 403"
      }
    },
    // ... more findings
  ],
  "endpoints_tested": [
    {
      "method": "GET",
      "path": "/api/v1/resumes",
      "findings": 2,
      "status": "tested"
    },
    // ... more endpoints
  ]
}
```

#### **B. HTML Report - Overview Page**

```html
<!DOCTYPE html>
<html>
<head>
  <title>Scan Report - API Test Production</title>
</head>
<body>
  <div class="report-container">
    
    <!-- HEADER -->
    <header>
      <h1>🔒 API Security Test Report</h1>
      <p>Scan: API Test - Production</p>
      <p>Date: 2025-12-07 | Duration: 10m 23s</p>
    </header>
    
    <!-- STATISTICS -->
    <section class="statistics">
      <h2>Summary</h2>
      <div class="stat-cards">
        <div class="card critical">
          <h3>3</h3>
          <p>Critical Vulnerabilities</p>
        </div>
        <div class="card high">
          <h3>5</h3>
          <p>High Vulnerabilities</p>
        </div>
        <div class="card medium">
          <h3>8</h3>
          <p>Medium Vulnerabilities</p>
        </div>
        <div class="card info">
          <h3>50</h3>
          <p>Endpoints Tested</p>
        </div>
      </div>
    </section>
    
    <!-- CHARTS -->
    <section class="charts">
      <div class="chart">
        <h3>Severity Distribution</h3>
        <canvas id="severityChart"></canvas>
      </div>
      <div class="chart">
        <h3>Vulnerabilities per Endpoint</h3>
        <canvas id="endpointChart"></canvas>
      </div>
    </section>
    
    <!-- QUICK STATS -->
    <section class="quick-stats">
      <h2>Quick Stats</h2>
      <ul>
        <li>Test Coverage: 100%</li>
        <li>Average Severity: HIGH</li>
        <li>Security Score: 42/100</li>
        <li>Endpoints with Issues: 8/50</li>
      </ul>
    </section>
    
    <!-- ENDPOINTS LIST -->
    <section class="endpoints-list">
      <h2>Endpoints Tested</h2>
      <table>
        <tr>
          <th>Endpoint</th>
          <th>Findings</th>
          <th>Severity</th>
        </tr>
        <tr>
          <td>DELETE /api/v1/resumes/{id}</td>
          <td>2</td>
          <td><span class="critical">CRITICAL</span></td>
        </tr>
        <!-- ... -->
      </table>
    </section>
    
    <!-- ACTIONS -->
    <div class="actions">
      <a href="report_detail.html" class="btn-primary">📋 View Detailed Report</a>
      <button onclick="downloadJSON()" class="btn-secondary">💾 Download JSON</button>
      <button onclick="downloadPDF()" class="btn-secondary">📄 Download PDF</button>
      <button onclick="window.print()" class="btn-secondary">🖨️ Print</button>
    </div>
  </div>
</body>
</html>
```

#### **C. HTML Report - Details Page**

```html
<!-- DETAILS PAGE (with search, filter, sort) -->

<div class="details-report">
  
  <!-- CONTROL BAR -->
  <div class="control-bar">
    <input type="search" id="search" placeholder="🔍 Search...">
    <div class="filters">
      <button class="filter active" data-severity="all">All</button>
      <button class="filter" data-severity="critical">Critical</button>
      <button class="filter" data-severity="high">High</button>
      <button class="filter" data-severity="medium">Medium</button>
    </div>
    <select id="sort">
      <option value="severity">By Severity</option>
      <option value="endpoint">By Endpoint</option>
      <option value="type">By Type</option>
    </select>
  </div>
  
  <!-- FINDINGS LIST -->
  <div class="findings">
    <div class="finding-card critical">
      <div class="header">
        <h3>RBAC_BYPASS</h3>
        <span class="badge critical">CRITICAL</span>
      </div>
      <p class="endpoint"><code>DELETE /api/v1/resumes/{id}</code></p>
      <p class="description">HR role can delete resumes (should not be allowed)</p>
      
      <details>
        <summary>More Details</summary>
        <div class="details">
          <h4>Role</h4>
          <p>HR</p>
          
          <h4>Expected Permission</h4>
          <p>❌ No access (403 Forbidden)</p>
          
          <h4>Actual Permission</h4>
          <p>⚠️ Has access (200 OK)</p>
          
          <h4>Evidence</h4>
          <pre>
Request:
DELETE /api/v1/resumes/1
Authorization: Bearer eyJhbGc...

Response:
200 OK
{"message": "Resume deleted"}
          </pre>
          
          <h4>How to Fix</h4>
          <pre>
Check user role before DELETE:
if user.role != 'admin':
    return 403
          </pre>
          
          <h4>References</h4>
          <ul>
            <li><a href="#">OWASP - RBAC Failures</a></li>
            <li><a href="#">CWE-639: Authorization Bypass</a></li>
          </ul>
        </div>
      </details>
      
      <button class="copy-json">📋 Copy JSON</button>
    </div>
    
    <!-- ... more findings ... -->
  </div>
</div>
```

#### **D. CSV Export**

```csv
Type,Severity,Endpoint,Method,Description,Role,Expected_Status,Actual_Status,Date
RBAC_BYPASS,CRITICAL,/api/v1/resumes/{id},DELETE,HR can delete resumes,hr,403,200,2025-12-07T14:35:45Z
IDOR,HIGH,/api/v1/users/{id},GET,User can see other users' data,user,403,200,2025-12-07T14:36:12Z
BROKEN_AUTH,HIGH,/api/v1/jobs,GET,No authentication required,none,401,200,2025-12-07T14:36:45Z
```

---

## 🔌 API ENDPOINTS

### **Base URL:** `http://localhost:5000/api`

### **1. Scan Management**

```
GET /scans
  Response: List of all scans
  {
    "scans": [
      {
        "id": "scan_20251207_143022",
        "name": "API Test - Production",
        "base_url": "http://127.0.0.1:8080/api/v1",
        "status": "completed",
        "started_at": "2025-12-07T14:25:22Z",
        "completed_at": "2025-12-07T14:35:45Z",
        "findings": {"critical": 3, "high": 5, "medium": 8},
        "endpoints_tested": 50
      }
    ]
  }

POST /scans
  Body: ScanConfig (see input specification)
  Response: {"scan_id": "scan_20251207_143022", "status": "started"}

GET /scans/{scan_id}
  Response: Detailed scan info

GET /scans/{scan_id}/status
  Response: Real-time scan progress
  {
    "scan_id": "scan_20251207_143022",
    "status": "running",
    "progress": 36,
    "current_phase": "Phase 3: IDOR Testing",
    "findings": {"critical": 3, "high": 5, "medium": 2}
  }

DELETE /scans/{scan_id}
  Response: {"status": "deleted"}

POST /scans/{scan_id}/pause
POST /scans/{scan_id}/resume
POST /scans/{scan_id}/stop
```

### **2. Findings Management**

```
GET /scans/{scan_id}/findings
  Query params: ?severity=critical&search=idor&sort=severity
  Response: List of findings with pagination

GET /scans/{scan_id}/findings/{finding_id}
  Response: Detailed finding with evidence

POST /scans/{scan_id}/findings/{finding_id}/remediate
  Body: {"status": "fixed"}
  Response: Updated finding
```

### **3. Configuration Management**

```
GET /configs
  Response: List of saved configurations

POST /configs
  Body: ScanConfig
  Response: {"config_id": "config_001", "status": "saved"}

GET /configs/{config_id}
  Response: Configuration details

PUT /configs/{config_id}
  Body: ScanConfig
  Response: Updated configuration

DELETE /configs/{config_id}
  Response: {"status": "deleted"}

POST /configs/{config_id}/test
  Response: {"status": "success", "message": "Connection OK"}
```

### **4. Reports**

```
GET /scans/{scan_id}/report/json
  Response: JSON report (downloadable)

GET /scans/{scan_id}/report/html-overview
  Response: HTML overview page

GET /scans/{scan_id}/report/html-detail
  Response: HTML detail page

POST /scans/{scan_id}/report/download-pdf
  Response: PDF file (downloadable)

GET /scans/{scan_id}/report/csv
  Response: CSV export (downloadable)
```

### **5. Dashboard Analytics**

```
GET /dashboard/summary
  Response: KPI data for dashboard
  {
    "total_scans": 10,
    "total_findings": 42,
    "critical_count": 3,
    "high_count": 12,
    "medium_count": 18,
    "low_count": 9,
    "last_scan": {...},
    "average_severity": "MEDIUM",
    "security_score": 45
  }

GET /dashboard/timeline
  Response: Findings timeline (for chart)

GET /dashboard/endpoints-summary
  Response: Vulnerabilities per endpoint (for chart)
```

---

## 🔄 DATA FLOW

### **Scan Execution Flow**

```
1. USER INPUTS CONFIGURATION (UI Form)
   ↓
2. Frontend sends POST /api/scans
   {
     "scan_name": "...",
     "base_url": "...",
     "test_users": [...],
     ...
   }
   ↓
3. Backend receives request
   ├─ Save config to database
   ├─ Start scan in background thread/process
   └─ Return scan_id to frontend
   ↓
4. Frontend starts polling GET /api/scans/{scan_id}/status (every 1-2 seconds)
   OR uses WebSocket for real-time updates
   ↓
5. Backend runs scan (using existing main.py logic)
   ├─ Run Phase 1: Auth tests
   ├─ Run Phase 2: IDOR tests
   ├─ ...
   ├─ Run Phase 9: Report generation
   └─ Store findings in database
   ↓
6. Frontend displays progress, live log, findings tally
   ↓
7. Scan completes
   ├─ Frontend stops polling
   ├─ Display "Scan Complete" message
   └─ Show [View Report] button
   ↓
8. User clicks "View Report"
   ├─ Frontend requests GET /scans/{scan_id}/findings
   ├─ Display findings with search, filter, sort
   └─ User can export (JSON, CSV, PDF)
```

---

## 🗄️ DATABASE SCHEMA

### **SQLite Tables**

```sql
-- Scans table
CREATE TABLE scans (
  id TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  base_url TEXT NOT NULL,
  description TEXT,
  status TEXT DEFAULT 'pending',  -- pending, running, completed, failed, stopped
  started_at DATETIME,
  completed_at DATETIME,
  duration_seconds INTEGER,
  total_endpoints INTEGER,
  critical_count INTEGER DEFAULT 0,
  high_count INTEGER DEFAULT 0,
  medium_count INTEGER DEFAULT 0,
  low_count INTEGER DEFAULT 0,
  config JSON NOT NULL,
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- Findings table
CREATE TABLE findings (
  id TEXT PRIMARY KEY,
  scan_id TEXT NOT NULL,
  type TEXT NOT NULL,  -- RBAC_BYPASS, IDOR, BROKEN_AUTH, etc.
  severity TEXT NOT NULL,  -- CRITICAL, HIGH, MEDIUM, LOW
  endpoint TEXT NOT NULL,
  method TEXT NOT NULL,
  description TEXT,
  details JSON,
  evidence JSON,
  remediation JSON,
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (scan_id) REFERENCES scans(id)
);

-- Configurations table
CREATE TABLE configurations (
  id TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  base_url TEXT NOT NULL,
  auth_config JSON,
  test_users JSON,
  sample_ids JSON,
  permission_rules JSON,
  hr_rules JSON,
  advanced_options JSON,
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- Indexes
CREATE INDEX idx_findings_scan_id ON findings(scan_id);
CREATE INDEX idx_findings_severity ON findings(severity);
CREATE INDEX idx_scans_created_at ON scans(created_at);
```

---

## 📊 Summary: Input/Output Flow

```
┌─────────────────────────────────────────────────────────────┐
│                  WEB DASHBOARD FLOW                         │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  INPUT (User provides via UI):                              │
│  ├─ API Base URL                                           │
│  ├─ Test Users (email, password, role)                     │
│  ├─ Sample IDs (for IDOR testing)                          │
│  ├─ Test Phases (which tests to run)                       │
│  ├─ Advanced Options (rate limit, timeout, etc.)           │
│  └─ [Run Scan button]                                      │
│                                                             │
│  PROCESSING (Backend):                                      │
│  ├─ Save config to database                                │
│  ├─ Start scan in background                               │
│  ├─ Run all 9 testing phases                               │
│  ├─ Store findings in database                             │
│  ├─ Send real-time updates via WebSocket                   │
│  └─ Generate reports                                       │
│                                                             │
│  OUTPUT (User receives):                                    │
│  ├─ Real-time progress (live status page)                  │
│  │  ├─ Progress bar (%)                                    │
│  │  ├─ Current phase                                       │
│  │  ├─ Live log entries                                    │
│  │  └─ Findings tally (critical, high, medium)             │
│  │                                                         │
│  ├─ Reports (after scan completes)                         │
│  │  ├─ HTML Overview (dashboard)                           │
│  │  ├─ HTML Details (searchable, filterable)               │
│  │  ├─ JSON data (downloadable)                            │
│  │  ├─ CSV export (for Excel)                              │
│  │  └─ PDF export (for printing)                           │
│  │                                                         │
│  └─ Database storage                                        │
│     ├─ Scan history (all past scans)                        │
│     ├─ Findings database (searchable)                       │
│     ├─ Configuration library (reusable configs)             │
│     └─ Scan comparisons (track improvements)                │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

---

## 🎯 Next Steps

1. **Backend Implementation** (Flask/FastAPI)
   - Set up API endpoints
   - Create database schema
   - Implement scan management
   - Add WebSocket for real-time updates

2. **Frontend Implementation** (React/Vue)
   - Build configuration form
   - Build scan status page
   - Build reports viewer
   - Add search/filter/sort

3. **Integration**
   - Connect frontend to backend API
   - Test scan workflow
   - Test report generation
   - Deploy locally

4. **Optional Enhancements**
   - User authentication
   - Multi-user support
   - Scheduled scans
   - Email notifications
   - Slack integration

---

**File:** `WEB_DASHBOARD_SPECIFICATIONS.md`

Bạn muốn tôi chi tiết thêm:
- Database implementation details?
- API endpoint code examples?
- Frontend form validation?
- Real-time WebSocket implementation?
