ENDPOINTS = [
    # AuthController
    {"method": "POST", "path": "/api/v1/auth/login"},
    {"method": "GET", "path": "/api/v1/auth/account"},
    {"method": "GET", "path": "/api/v1/auth/refresh"},
    {"method": "POST", "path": "/api/v1/auth/logout"},
    {"method": "POST", "path": "/api/v1/auth/register"},
    # UserController
    {"method": "POST", "path": "/api/v1/users"},
    {"method": "DELETE", "path": "/api/v1/users/{id}"},
    {"method": "GET", "path": "/api/v1/users/{id}"},
    {"method": "GET", "path": "/api/v1/users"},
    {"method": "PUT", "path": "/api/v1/users"},
    # RoleController
    {"method": "POST", "path": "/api/v1/roles"},
    {"method": "PUT", "path": "/api/v1/roles"},
    {"method": "DELETE", "path": "/api/v1/roles/{id}"},
    {"method": "GET", "path": "/api/v1/roles"},
    {"method": "GET", "path": "/api/v1/roles/{id}"},
    # PermissionController
    {"method": "POST", "path": "/api/v1/permissions"},
    {"method": "PUT", "path": "/api/v1/permissions"},
    {"method": "DELETE", "path": "/api/v1/permissions/{id}"},
    {"method": "GET", "path": "/api/v1/permissions"},
    # JobController
    {"method": "POST", "path": "/api/v1/jobs"},
    {"method": "PUT", "path": "/api/v1/jobs"},
    {"method": "DELETE", "path": "/api/v1/jobs/{id}"},
    {"method": "GET", "path": "/api/v1/jobs/{id}"},
    {"method": "GET", "path": "/api/v1/jobs"},
    # ResumeController
    {"method": "POST", "path": "/api/v1/resumes"},
    {"method": "PUT", "path": "/api/v1/resumes"},
    {"method": "DELETE", "path": "/api/v1/resumes/{id}"},
    {"method": "GET", "path": "/api/v1/resumes/{id}"},
    {"method": "GET", "path": "/api/v1/resumes"},
    {"method": "POST", "path": "/api/v1/resumes/by-user"},
    # SkillController
    {"method": "POST", "path": "/api/v1/skills"},
    {"method": "PUT", "path": "/api/v1/skills"},
    {"method": "DELETE", "path": "/api/v1/skills/{id}"},
    {"method": "GET", "path": "/api/v1/skills"},
    # SubscriberController
    {"method": "POST", "path": "/api/v1/subscribers"},
    {"method": "PUT", "path": "/api/v1/subscribers"},
    {"method": "POST", "path": "/api/v1/subscribers/skills"},
    # FileController
    {"method": "POST", "path": "/api/v1/files"},
    {"method": "GET", "path": "/api/v1/files"},
    # EmailController
    {"method": "GET", "path": "/api/v1/email"},
    # CompanyController
    {"method": "POST", "path": "/api/v1/companies"},
    {"method": "GET", "path": "/api/v1/companies"},
    {"method": "PUT", "path": "/api/v1/companies"},
    {"method": "DELETE", "path": "/api/v1/companies/{id}"},
    {"method": "GET", "path": "/api/v1/companies/{id}"},
    # HelloController
    {"method": "GET", "path": "/"}
]
