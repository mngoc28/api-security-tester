# API Security Tester - Architecture & Flow

## 📐 Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                         main.py                                 │
│                    (Orchestrator)                               │
└────────────────┬────────────────────────────────────────────────┘
                 │
    ┌────────────┼────────────┬──────────────┬─────────────┐
    │            │            │              │             │
    ▼            ▼            ▼              ▼             ▼
┌─────────┐ ┌─────────┐ ┌──────────┐ ┌────────────┐ ┌──────────┐
│ Auth    │ │  IDOR   │ │  RBAC    │ │ HR Tests   │ │ Token    │
│ Tests   │ │ Tests   │ │ Tests    │ │ (NEW) ⭐   │ │ Tests    │
└────┬────┘ └────┬────┘ └─────┬────┘ └──────┬─────┘ └────┬─────┘
     │           │            │              │            │
     └───────────┴────────────┴──────────────┴────────────┘
                              │
                              ▼
                    ┌──────────────────┐
                    │  permissions.py  │
                    │   (NEW) ⭐       │
                    │                  │
                    │ • PUBLIC_ENDPOINTS
                    │ • ROLE_PERMISSIONS
                    │ • HR_SPECIFIC_RULES
                    └──────────────────┘
```

## 🔄 Testing Flow

```
START
  │
  ├─► Phase 1: Baseline Authentication Tests
  │   └─► Skip public endpoints ⭐
  │   └─► Test protected endpoints only
  │
  ├─► Phase 2: Multi-Payload Testing
  │   └─► Test POST/PUT/DELETE with various payloads
  │
  ├─► Phase 3: IDOR Testing
  │   └─► Skip public endpoints ⭐
  │   └─► Test cross-user access on private resources
  │
  ├─► Phase 4: Vertical Privilege Escalation
  │   └─► Test user token on admin endpoints
  │
  ├─► Phase 5: Token Manipulation
  │   └─► Test JWT tampering attacks
  │
  ├─► Phase 6: Advanced Authorization Testing
  │   └─► Use permissions.py for RBAC checks ⭐
  │
  ├─► Phase 7: HR-Specific Testing ⭐⭐⭐ (FOCUS)
  │   ├─► Test HR with resumes
  │   │   ├─► Can view all? ✓
  │   │   ├─► Can delete? ✗ (should fail)
  │   │   └─► Can update own company only? ⚠️
  │   │
  │   ├─► Test HR with companies
  │   │   ├─► Can view? ✓
  │   │   └─► Can create/update/delete? ✗ (should fail)
  │   │
  │   └─► Test HR with jobs
  │       └─► Can view? ✓
  │
  ├─► Phase 8: Mass Assignment Testing
  │
  └─► Phase 9: Generate Reports
      ├─► JSON report
      ├─► HTML overview
      └─► HTML detail
END
```

## 🎯 Permission Decision Tree

```
Request: METHOD /endpoint
         │
         ▼
    Is public endpoint?
    (check PUBLIC_ENDPOINTS)
         │
    ┌────┴────┐
    │         │
   YES       NO
    │         │
    ▼         ▼
  ALLOW   Check role permissions
            (ROLE_PERMISSIONS)
                 │
            ┌────┴────┐
            │         │
          ALLOW    DENY
            │         │
            ▼         ▼
         Return     Return
         200 OK     403 Forbidden
```

## 🧪 HR Testing Decision Flow

```
HR Request to /api/v1/resumes
         │
         ├─► GET /resumes (list)
         │   └─► ALLOW ✓
         │
         ├─► GET /resumes/{id}
         │   └─► ALLOW ✓
         │
         ├─► POST /resumes
         │   └─► Check company
         │       ├─► Own company? → ALLOW ✓
         │       └─► Other company? → DENY ✗
         │
         ├─► PUT /resumes/{id}
         │   └─► Check company
         │       ├─► Own company? → ALLOW ✓
         │       └─► Other company? → DENY ✗
         │                           │
         │                           ▼
         │                    🔴 HR_PRIVILEGE_ESCALATION
         │
         └─► DELETE /resumes/{id}
             └─► DENY ✗ (HR cannot delete)
                 │
                 ▼
          🔴 HR_PRIVILEGE_ESCALATION
```

## 📊 Module Responsibilities

### config/permissions.py ⭐
```
┌──────────────────────────────────────┐
│ Centralized Permission Configuration │
├──────────────────────────────────────┤
│ • Define public endpoints            │
│ • Define role permissions            │
│ • Define HR-specific rules           │
│ • Helper functions:                  │
│   - is_public_endpoint()             │
│   - should_have_access()             │
│   - is_resume_endpoint()             │
└──────────────────────────────────────┘
```

### core/auth_tests.py
```
┌──────────────────────────────────────┐
│ Authentication Testing               │
├──────────────────────────────────────┤
│ • Test no auth                       │
│ • Test invalid token                 │
│ • Test empty token                   │
│ • Skip public endpoints ⭐           │
└──────────────────────────────────────┘
```

### core/idor.py
```
┌──────────────────────────────────────┐
│ IDOR Testing                         │
├──────────────────────────────────────┤
│ • Test cross-user access             │
│ • Check user-specific fields         │
│ • Skip public endpoints ⭐           │
│ • Only report private data leaks     │
└──────────────────────────────────────┘
```

### core/advanced_authz.py
```
┌──────────────────────────────────────┐
│ RBAC Testing                         │
├──────────────────────────────────────┤
│ • Use permissions.py config ⭐       │
│ • Test each role with each endpoint  │
│ • Skip public endpoints ⭐           │
│ • Detect RBAC bypass                 │
└──────────────────────────────────────┘
```

### core/hr_tests.py ⭐ (NEW)
```
┌──────────────────────────────────────┐
│ HR-Specific Authorization Testing    │
├──────────────────────────────────────┤
│ Functions:                           │
│ • test_hr_resume_authorization()     │
│   - Test view all resumes            │
│   - Test cannot delete               │
│   - Test view detail                 │
│                                      │
│ • test_hr_company_restrictions()     │
│   - Test view companies              │
│   - Test cannot create/update/delete │
│                                      │
│ • test_hr_job_authorization()        │
│   - Test view jobs                   │
│                                      │
│ • comprehensive_hr_authorization_test()
│   - Run all HR tests                 │
└──────────────────────────────────────┘
```

## 🚦 Test Result Classification

```
                    Test Result
                        │
        ┌───────────────┼───────────────┐
        │               │               │
   Public API      Protected API   Protected API
   + Success       + Success        + Failure
        │               │               │
        ▼               ▼               ▼
     SKIP ⭐        Expected        Expected
   (Not a bug)     (Has permission) (No permission)
                        
                    BUT if:
                    │
        ┌───────────┼───────────┐
        │                       │
   Has permission          No permission
   + Failure               + Success
        │                       │
        ▼                       ▼
   🔴 ERROR              🔴 VULNERABILITY
   (Auth issue)          (Authorization bypass)
```

## 📈 Reporting Flow

```
Test Findings
     │
     ├─► Filter out skipped (public endpoints)
     │
     ├─► Categorize by severity
     │   ├─► CRITICAL (e.g., token tampering)
     │   ├─► HIGH (e.g., HR privilege escalation)
     │   ├─► MEDIUM (e.g., authorization errors)
     │   └─► LOW (e.g., information disclosure)
     │
     ├─► Generate JSON report
     │   └─► reports/json/report_TIMESTAMP.json
     │
     └─► Generate HTML reports
         ├─► reports/html/report_overview.html
         └─► reports/html/report_detail.html
```

## 🔐 Security Test Matrix

```
╔══════════════╦═══════╦═══════╦═══════╦═══════╗
║ Endpoint     ║ Admin ║  HR   ║ User  ║ Anon  ║
╠══════════════╬═══════╬═══════╬═══════╬═══════╣
║ GET /companies    ║  ✓   ║  ✓   ║  ✓   ║  ✓   ║ Public
║ POST /companies   ║  ✓   ║  ✗   ║  ✗   ║  ✗   ║
║ GET /jobs         ║  ✓   ║  ✓   ║  ✓   ║  ✓   ║ Public
║ POST /jobs        ║  ✓   ║  ✓*  ║  ✗   ║  ✗   ║ *own company
║ GET /resumes      ║  ✓   ║  ✓   ║  ✓   ║  ✗   ║
║ POST /resumes     ║  ✓   ║  ✓*  ║  ✓   ║  ✗   ║ *own company
║ PUT /resumes/{id} ║  ✓   ║  ✓*  ║  ✓** ║  ✗   ║ *own, **own resume
║ DELETE /resumes   ║  ✓   ║  ✗   ║  ✓** ║  ✗   ║ **own resume
║ GET /users        ║  ✓   ║  ✗   ║  ✗   ║  ✗   ║
║ POST /users       ║  ✓   ║  ✗   ║  ✗   ║  ✗   ║
╚══════════════╩═══════╩═══════╩═══════╩═══════╝

Legend:
  ✓  = Allowed
  ✗  = Denied
  *  = Conditional (own company only)
  ** = Conditional (own resource only)
```

## 🎬 Execution Timeline

```
Time ─────────────────────────────────────────►

  Login Phase
  │
  ├─ admin@gmail.com  ──────► admin_token
  ├─ hr1@gmail.com    ──────► hr_token
  ├─ hr2@gmail.com    ──────► hr2_token
  └─ user1@gmail.com  ──────► user_token
  
  Testing Phase (Phases 1-9)
  │
  ├─ Phase 1-6: General Security Tests
  │  │
  │  └─ Each phase uses tokens to test different aspects
  │
  └─ Phase 7: HR-Specific Tests ⭐⭐⭐
     │
     ├─ Test hr_token with resumes
     ├─ Test hr_token with companies
     ├─ Test hr_token with jobs
     └─ Compare with user_token and admin_token
     
  Reporting Phase
  │
  └─ Generate JSON + HTML reports
```

---

**Note:** All flows marked with ⭐ are NEW or SIGNIFICANTLY CHANGED in this version.
