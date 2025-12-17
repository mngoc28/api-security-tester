#!/usr/bin/env python3
"""
Demo script - Run a quick security test via Web Interface
"""

import requests
import sys
import os
import time

# Configuration
WEB_SERVER = "http://127.0.0.1:5000"
SPEC_FILE = "specs/openapi.yaml"  # Change to your spec file
TARGET_API = "http://127.0.0.1:8080/api/v1"  # Change to your API

# Test credentials
CREDENTIALS = [
    {"username": "admin@gmail.com", "password": "123456", "role": "admin"},
    {"username": "user1@gmail.com", "password": "123456", "role": "user"},
]


def print_banner():
    print("=" * 70)
    print("  🔒 API SECURITY TESTER - DEMO")
    print("=" * 70)
    print()


def check_server():
    """Check if web server is running"""
    try:
        response = requests.get(f"{WEB_SERVER}/health", timeout=5)
        if response.status_code == 200:
            print("✅ Web server is running")
            return True
        else:
            print(f"❌ Web server returned status: {response.status_code}")
            return False
    except requests.exceptions.ConnectionError:
        print(f"❌ Cannot connect to web server at {WEB_SERVER}")
        print(f"   Please start the server first: python web_app.py")
        return False
    except Exception as e:
        print(f"❌ Error checking server: {e}")
        return False


def upload_spec():
    """Upload OpenAPI specification"""
    print(f"\n📤 Uploading specification: {SPEC_FILE}")
    
    if not os.path.exists(SPEC_FILE):
        print(f"❌ Spec file not found: {SPEC_FILE}")
        print(f"   Please update SPEC_FILE in the script")
        return None
    
    try:
        with open(SPEC_FILE, 'rb') as f:
            files = {'spec_file': f}
            response = requests.post(f"{WEB_SERVER}/api/upload", files=files)
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Upload successful!")
            print(f"   Session ID: {data['session_id']}")
            print(f"   Endpoints found: {data['endpoint_count']}")
            return data['session_id']
        else:
            error = response.json().get('error', 'Unknown error')
            print(f"❌ Upload failed: {error}")
            return None
    
    except Exception as e:
        print(f"❌ Error uploading: {e}")
        return None


def run_tests(session_id):
    """Run security tests"""
    print(f"\n🚀 Starting security tests...")
    print(f"   Target API: {TARGET_API}")
    print(f"   Test accounts: {len(CREDENTIALS)}")
    
    for cred in CREDENTIALS:
        print(f"      - {cred['username']} ({cred['role']})")
    
    payload = {
        "session_id": session_id,
        "base_url": TARGET_API,
        "credentials": CREDENTIALS,
        "test_types": ["auth", "authz", "idor"]
    }
    
    try:
        print(f"\n⏳ Running tests (this may take a while)...")
        response = requests.post(
            f"{WEB_SERVER}/api/test",
            json=payload,
            headers={"Content-Type": "application/json"},
            timeout=300  # 5 minutes timeout
        )
        
        if response.status_code == 200:
            data = response.json()
            print(f"\n✅ Tests completed!")
            return data
        else:
            error = response.json().get('error', 'Unknown error')
            print(f"❌ Tests failed: {error}")
            return None
    
    except requests.exceptions.Timeout:
        print(f"❌ Test timeout! Tests took too long.")
        return None
    except Exception as e:
        print(f"❌ Error running tests: {e}")
        return None


def display_results(results):
    """Display test results"""
    print("\n" + "=" * 70)
    print("  📊 TEST RESULTS")
    print("=" * 70)
    
    total = results.get('total_findings', 0)
    severity = results.get('severity_counts', {})
    
    print(f"\n🔍 Total Findings: {total}")
    
    if total > 0:
        print(f"\n📈 Severity Breakdown:")
        print(f"   🔴 CRITICAL: {severity.get('CRITICAL', 0)}")
        print(f"   🟠 HIGH:     {severity.get('HIGH', 0)}")
        print(f"   🟡 MEDIUM:   {severity.get('MEDIUM', 0)}")
        print(f"   🔵 LOW:      {severity.get('LOW', 0)}")
        print(f"   ⚪ INFO:     {severity.get('INFO', 0)}")
    
    # Display report files
    reports = results.get('report_files', {})
    if reports:
        print(f"\n📄 Reports Generated:")
        for report_type, path in reports.items():
            print(f"   - {report_type.capitalize()}: {path}")
        
        # Display download URLs
        session_id = results.get('session_id')
        if session_id:
            print(f"\n🔗 Download Links:")
            print(f"   Overview: {WEB_SERVER}/api/download/{session_id}/overview")
            print(f"   Detail:   {WEB_SERVER}/api/download/{session_id}/detail")
            print(f"   JSON:     {WEB_SERVER}/api/download/{session_id}/json")
    
    print("\n" + "=" * 70)


def main():
    print_banner()
    
    # Step 1: Check server
    if not check_server():
        sys.exit(1)
    
    # Step 2: Upload spec
    session_id = upload_spec()
    if not session_id:
        sys.exit(1)
    
    # Wait a bit
    time.sleep(1)
    
    # Step 3: Run tests
    results = run_tests(session_id)
    if not results:
        sys.exit(1)
    
    # Step 4: Display results
    display_results(results)
    
    # Success message
    print("\n✅ Demo completed successfully!")
    print(f"\n💡 Tip: Open {WEB_SERVER} in your browser for the web interface")
    print()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n⚠️  Demo interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n\n❌ Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
