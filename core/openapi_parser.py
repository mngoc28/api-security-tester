"""
OpenAPI/Swagger spec parser for automatic endpoint discovery
"""
import yaml
import json
from typing import List, Dict, Any, Optional
from pathlib import Path
from core.utils import logger

def load_openapi_spec(spec_path: str) -> Optional[dict]:
    """Load OpenAPI spec from YAML or JSON file"""
    try:
        path = Path(spec_path)
        if not path.exists():
            logger.error(f"Không tìm thấy file OpenAPI spec: {spec_path}")
            return None
        
        content = path.read_text(encoding='utf-8')
        
        # Try JSON first
        try:
            return json.loads(content)
        except json.JSONDecodeError:
            pass
        
        # Try YAML
        try:
            return yaml.safe_load(content)
        except yaml.YAMLError as e:
            logger.error(f"Không thể phân tích cú pháp OpenAPI spec: {e}")
            return None
            
    except Exception as e:
        logger.error(f"Lỗi khi tải OpenAPI spec: {e}")
        return None

def extract_endpoints_from_openapi(spec: dict) -> List[Dict[str, Any]]:
    """
    Extract endpoints from OpenAPI spec
    Returns list of endpoint dicts with: path, method, requires_auth, parameters, etc.
    """
    endpoints = []
    
    if not spec or "paths" not in spec:
        logger.warning("Không tìm thấy paths trong OpenAPI spec")
        return endpoints
    
    # Get global security requirements
    global_security = spec.get("security", [])
    
    paths = spec.get("paths", {})
    
    for path, path_item in paths.items():
        # Skip parameters and other non-method keys
        methods = ["get", "post", "put", "delete", "patch", "options", "head"]
        
        for method in methods:
            if method not in path_item:
                continue
            
            operation = path_item[method]
            
            # Determine if authentication is required
            # Check operation-level security first, then path-level, then global
            operation_security = operation.get("security", None)
            if operation_security is not None:
                requires_auth = len(operation_security) > 0
            elif global_security:
                requires_auth = True
            else:
                requires_auth = False
            
            # Extract parameters
            parameters = []
            path_params = []
            query_params = []
            
            # Get parameters from operation and path item
            all_params = operation.get("parameters", []) + path_item.get("parameters", [])
            
            for param in all_params:
                param_info = {
                    "name": param.get("name"),
                    "in": param.get("in"),  # path, query, header, cookie
                    "required": param.get("required", False),
                    "schema": param.get("schema", {})
                }
                parameters.append(param_info)
                
                if param.get("in") == "path":
                    path_params.append(param.get("name"))
                elif param.get("in") == "query":
                    query_params.append(param.get("name"))
            
            # Extract request body schema
            request_body = None
            if "requestBody" in operation:
                content = operation["requestBody"].get("content", {})
                if "application/json" in content:
                    request_body = content["application/json"].get("schema", {})
            
            # Extract response schemas
            responses = {}
            for status_code, response in operation.get("responses", {}).items():
                content = response.get("content", {})
                if "application/json" in content or "*/*" in content:
                    schema_key = "application/json" if "application/json" in content else "*/*"
                    responses[status_code] = content[schema_key].get("schema", {})
            
            endpoint = {
                "path": path,
                "method": method.upper(),
                "operation_id": operation.get("operationId", ""),
                "summary": operation.get("summary", ""),
                "description": operation.get("description", ""),
                "tags": operation.get("tags", []),
                "requires_auth": requires_auth,
                "parameters": parameters,
                "path_params": path_params,
                "query_params": query_params,
                "request_body": request_body,
                "responses": responses,
                "deprecated": operation.get("deprecated", False)
            }
            
            endpoints.append(endpoint)
    
    logger.info(f"Đã trích xuất {len(endpoints)} endpoints từ OpenAPI spec")
    return endpoints

def generate_sample_request_body(schema: dict) -> dict:
    """Generate sample request body from OpenAPI schema"""
    if not schema:
        return {}
    
    # Handle $ref
    if "$ref" in schema:
        # Would need to resolve reference from components
        return {"test": "value"}
    
    schema_type = schema.get("type", "object")
    
    if schema_type == "object":
        properties = schema.get("properties", {})
        required = schema.get("required", [])
        sample = {}
        
        for prop_name, prop_schema in properties.items():
            prop_type = prop_schema.get("type", "string")
            
            # Generate sample value based on type
            if prop_type == "string":
                if "email" in prop_name.lower():
                    sample[prop_name] = "test@example.com"
                elif "password" in prop_name.lower():
                    sample[prop_name] = "password123"
                elif "phone" in prop_name.lower():
                    sample[prop_name] = "1234567890"
                elif prop_schema.get("format") == "date-time":
                    sample[prop_name] = "2023-01-01T00:00:00Z"
                elif prop_schema.get("enum"):
                    sample[prop_name] = prop_schema["enum"][0]
                else:
                    sample[prop_name] = "test_value"
            elif prop_type == "integer":
                sample[prop_name] = 1
            elif prop_type == "number":
                sample[prop_name] = 1.0
            elif prop_type == "boolean":
                sample[prop_name] = True
            elif prop_type == "array":
                sample[prop_name] = []
            elif prop_type == "object":
                sample[prop_name] = {}
        
        return sample
    
    elif schema_type == "array":
        return []
    
    return {}

def get_path_variants(path: str, sample_ids: List[str] = None) -> List[str]:
    """
    Generate path variants by replacing path parameters with sample IDs
    e.g., /api/users/{id} -> [/api/users/1, /api/users/2, /api/users/3]
    """
    if sample_ids is None:
        sample_ids = ["1", "2", "999"]
    
    # Check if path has parameters
    if "{" not in path:
        return [path]
    
    variants = []
    for sample_id in sample_ids:
        # Replace all path parameters with the sample ID
        # Simple approach: replace {anything} with sample_id
        import re
        variant = re.sub(r'\{[^}]+\}', sample_id, path)
        variants.append(variant)
    
    return variants

def analyze_endpoint_auth_requirements(spec: dict, endpoint_path: str, method: str) -> dict:
    """
    Analyze detailed authentication/authorization requirements for an endpoint
    """
    paths = spec.get("paths", {})
    path_item = paths.get(endpoint_path, {})
    operation = path_item.get(method.lower(), {})
    
    analysis = {
        "requires_auth": False,
        "security_schemes": [],
        "scopes": [],
        "roles": [],
        "description": ""
    }
    
    # Check security requirements
    security = operation.get("security", path_item.get("security", spec.get("security", [])))
    
    if security:
        analysis["requires_auth"] = True
        
        # Extract security schemes
        components = spec.get("components", {})
        security_schemes = components.get("securitySchemes", {})
        
        for sec_req in security:
            for scheme_name, scopes in sec_req.items():
                scheme_info = security_schemes.get(scheme_name, {})
                analysis["security_schemes"].append({
                    "name": scheme_name,
                    "type": scheme_info.get("type", ""),
                    "scheme": scheme_info.get("scheme", ""),
                    "bearer_format": scheme_info.get("bearerFormat", "")
                })
                analysis["scopes"].extend(scopes)
    
    return analysis
