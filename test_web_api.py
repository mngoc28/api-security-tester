#!/usr/bin/env python3
"""
Quick test script for Web Interface API
"""

import requests
import json
import time

BASE_URL = "http://127.0.0.1:5000"

def test_upload_spec(spec_file_path):
    """Test uploading OpenAPI spec"""
    print("=" * 60)
    print("Testing: Upload OpenAPI Spec")
    print("=" * 60)
    
    with open(spec_file_path, 'rb') as f:
        files = {'spec_file': f}
        response = requests.post(f"{BASE_URL}/api/upload", files=files)
    
    if response.status_code == 200:
        data = response.json()
        print(f"✅ Upload successful!")
        print(f"   Session ID: {data['session_id']}")
        print(f"   Filename: {data['filename']}")
        print(f"   Endpoint count: {data['endpoint_count']}")
        return data['session_id']
    else:
        print(f"❌ Upload failed: {response.json()}")
        return None


def test_run_security_test(session_id, base_url, credentials):
    """Test running security tests"""
    print("\n" + "=" * 60)
    print("Testing: Run Security Tests")
    print("=" * 60)
    
    payload = {
        "session_id": session_id,
        "base_url": base_url,
        "credentials": credentials,
        "test_types": ["auth", "authz", "idor"]
    }
    
    print(f"Starting tests on: {base_url}")
    print(f"Using {len(credentials)} credential(s)")
    
    response = requests.post(
        f"{BASE_URL}/api/test",
        json=payload,
        headers={"Content-Type": "application/json"}
    )
    
    if response.status_code == 200:
        data = response.json()
        print(f"\n✅ Tests completed!")
        print(f"   Total findings: {data['total_findings']}")
        print(f"   Severity breakdown:")
        for severity, count in data['severity_counts'].items():
            print(f"      {severity}: {count}")
        
        print(f"\n📄 Reports generated:")
        for report_type, path in data['report_files'].items():
            print(f"      {report_type}: {path}")
        
        return data
    else:
        print(f"❌ Test failed: {response.json()}")
        return None


def test_get_results(session_id):
    """Test getting results"""
    print("\n" + "=" * 60)
    print("Testing: Get Results")
    print("=" * 60)
    
    response = requests.get(f"{BASE_URL}/api/results/{session_id}")
    
    if response.status_code == 200:
        data = response.json()
        print(f"✅ Results retrieved successfully!")
        return data
    else:
        print(f"❌ Failed to get results: {response.json()}")
        return None


def test_download_report(session_id, report_type):
    """Test downloading report"""
    print(f"\nTesting: Download {report_type} report")
    
    response = requests.get(f"{BASE_URL}/api/download/{session_id}/{report_type}")
    
    if response.status_code == 200:
        filename = f"test_download_{report_type}.{'html' if report_type != 'json' else 'json'}"
        with open(filename, 'wb') as f:
            f.write(response.content)
        print(f"✅ Report downloaded: {filename}")
        return True
    else:
        print(f"❌ Download failed")
        return False


def test_health_check():
    """Test health check endpoint"""
    print("=" * 60)
    print("Testing: Health Check")
    print("=" * 60)
    
    response = requests.get(f"{BASE_URL}/health")
    
    if response.status_code == 200:
        data = response.json()
        print(f"✅ Server is healthy!")
        print(f"   Status: {data['status']}")
        print(f"   Version: {data.get('version', 'N/A')}")
        return True
    else:
        print(f"❌ Health check failed")
        return False


def main():
    print("\n🔒 API Security Tester - Web Interface API Test")
    print("=" * 60)
    
    # Test 1: Health check
    if not test_health_check():
        print("\n❌ Server is not running!")
        print("Please start the server first: python web_app.py")
        return
    
    print("\n" + "=" * 60)
    print("Full Flow Test")
    print("=" * 60)
    
    # Configuration
    SPEC_FILE = "specs/openapi.yaml"  # Change this to your spec file
    API_BASE_URL = "http://127.0.0.1:8080/api/v1"
    CREDENTIALS = [
        {
            "username": "admin@gmail.com",
            "password": "123456",
            "role": "admin"
        },
        {
            "username": "user1@gmail.com",
            "password": "123456",
            "role": "user"
        }
    ]
    
    # Test 2: Upload spec
    session_id = test_upload_spec(SPEC_FILE)
    if not session_id:
        print("\n❌ Cannot proceed without valid session")
        return
    
    # Wait a bit
    time.sleep(1)
    
    # Test 3: Run security tests
    results = test_run_security_test(session_id, API_BASE_URL, CREDENTIALS)
    if not results:
        print("\n❌ Tests failed")
        return
    
    # Wait a bit
    time.sleep(1)
    
    # Test 4: Get results
    test_get_results(session_id)
    
    # Test 5: Download reports
    test_download_report(session_id, "overview")
    test_download_report(session_id, "detail")
    test_download_report(session_id, "json")
    
    print("\n" + "=" * 60)
    print("✅ All tests completed successfully!")
    print("=" * 60)


if __name__ == "__main__":
    try:
        main()
    except requests.exceptions.ConnectionError:
        print("\n❌ Connection Error!")
        print("Please make sure the web server is running:")
        print("   python web_app.py")
    except FileNotFoundError as e:
        print(f"\n❌ File not found: {e}")
        print("Please update the SPEC_FILE path in the script")
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
