"""
Security Test Suite for Smart Travel Planner
Tests for:
1. Input validation (SQL injection, XSS, etc.)
2. API endpoint security
3. Rate limiting
4. Error handling
5. Data validation
"""

import requests
import json
import time
import sys

# Base URL for the API
BASE_URL = "http://localhost:8000"

# Test results tracker
test_results = {
    "passed": 0,
    "failed": 0,
    "tests": []
}


def log_test(name: str, passed: bool, details: str = ""):
    """Log test result"""
    status = "✅ PASS" if passed else "❌ FAIL"
    print(f"{status} | {name}")
    if details:
        print(f"       Details: {details}")
    
    test_results["tests"].append({
        "name": name,
        "passed": passed,
        "details": details
    })
    
    if passed:
        test_results["passed"] += 1
    else:
        test_results["failed"] += 1


def test_health_endpoint():
    """Test 1: Health check endpoint"""
    print("\n--- Test 1: Health Check ---")
    try:
        response = requests.get(f"{BASE_URL}/health", timeout=5)
        passed = response.status_code == 200
        log_test("Health endpoint returns 200", passed, f"Status: {response.status_code}")
        
        data = response.json()
        log_test("Health response has 'status' field", "status" in data)
        log_test("Health status is 'healthy'", data.get("status") == "healthy")
    except requests.exceptions.ConnectionError:
        log_test("Health endpoint accessible", False, "Server not running!")


def test_valid_request():
    """Test 2: Valid travel request"""
    print("\n--- Test 2: Valid Request ---")
    try:
        payload = {"source": "Chennai", "destination": "Madurai"}
        response = requests.post(
            f"{BASE_URL}/plan",
            json=payload,
            timeout=60
        )
        passed = response.status_code == 200
        log_test("Valid request returns 200", passed, f"Status: {response.status_code}")
        
        if passed:
            data = response.json()
            log_test("Response has 'success' field", "success" in data)
            log_test("Response has 'travel_plan' field", "travel_plan" in data)
            log_test("Response has 'weather' field", "weather" in data)
    except requests.exceptions.ConnectionError:
        log_test("Valid request test", False, "Server not running!")


def test_invalid_location():
    """Test 3: Invalid location injection attempt"""
    print("\n--- Test 3: Invalid Location (Security) ---")
    try:
        # Test SQL injection attempt
        payload = {"source": "'; DROP TABLE users; --", "destination": "Madurai"}
        response = requests.post(f"{BASE_URL}/plan", json=payload, timeout=10)
        passed = response.status_code == 422  # Validation error expected
        log_test("SQL injection blocked (422 response)", passed,
                 f"Status: {response.status_code}")

        # Test XSS attempt
        payload = {"source": "<script>alert('xss')</script>", "destination": "Madurai"}
        response = requests.post(f"{BASE_URL}/plan", json=payload, timeout=10)
        passed = response.status_code == 422
        log_test("XSS attempt blocked (422 response)", passed,
                 f"Status: {response.status_code}")

        # Test empty string
        payload = {"source": "", "destination": "Madurai"}
        response = requests.post(f"{BASE_URL}/plan", json=payload, timeout=10)
        passed = response.status_code == 422
        log_test("Empty source blocked (422 response)", passed,
                 f"Status: {response.status_code}")

        # Test very long string
        payload = {"source": "A" * 1000, "destination": "Madurai"}
        response = requests.post(f"{BASE_URL}/plan", json=payload, timeout=10)
        passed = response.status_code == 422
        log_test("Long string injection blocked (422 response)", passed,
                 f"Status: {response.status_code}")

    except requests.exceptions.ConnectionError:
        log_test("Invalid location tests", False, "Server not running!")


def test_same_source_destination():
    """Test 4: Same source and destination"""
    print("\n--- Test 4: Same Source & Destination ---")
    try:
        payload = {"source": "Chennai", "destination": "Chennai"}
        response = requests.post(f"{BASE_URL}/plan", json=payload, timeout=10)
        passed = response.status_code == 422
        log_test("Same source/destination blocked (422 response)", passed,
                 f"Status: {response.status_code}")
    except requests.exceptions.ConnectionError:
        log_test("Same location test", False, "Server not running!")


def test_missing_fields():
    """Test 5: Missing required fields"""
    print("\n--- Test 5: Missing Fields ---")
    try:
        # Missing destination
        payload = {"source": "Chennai"}
        response = requests.post(f"{BASE_URL}/plan", json=payload, timeout=10)
        passed = response.status_code == 422
        log_test("Missing destination blocked (422 response)", passed,
                 f"Status: {response.status_code}")

        # Missing source
        payload = {"destination": "Madurai"}
        response = requests.post(f"{BASE_URL}/plan", json=payload, timeout=10)
        passed = response.status_code == 422
        log_test("Missing source blocked (422 response)", passed,
                 f"Status: {response.status_code}")

        # Empty body
        response = requests.post(f"{BASE_URL}/plan", json={}, timeout=10)
        passed = response.status_code == 422
        log_test("Empty body blocked (422 response)", passed,
                 f"Status: {response.status_code}")

    except requests.exceptions.ConnectionError:
        log_test("Missing fields tests", False, "Server not running!")


def test_security_headers():
    """Test 6: Security headers in response"""
    print("\n--- Test 6: Security Headers ---")
    try:
        response = requests.get(f"{BASE_URL}/health", timeout=5)
        headers = response.headers

        log_test("X-Content-Type-Options header present",
                 "X-Content-Type-Options" in headers,
                 f"Value: {headers.get('X-Content-Type-Options', 'MISSING')}")

        log_test("X-Frame-Options header present",
                 "X-Frame-Options" in headers,
                 f"Value: {headers.get('X-Frame-Options', 'MISSING')}")

        log_test("X-XSS-Protection header present",
                 "X-XSS-Protection" in headers,
                 f"Value: {headers.get('X-XSS-Protection', 'MISSING')}")

    except requests.exceptions.ConnectionError:
        log_test("Security headers test", False, "Server not running!")


def test_http_methods():
    """Test 7: HTTP method restrictions"""
    print("\n--- Test 7: HTTP Method Security ---")
    try:
        # GET on /plan should not work (only POST allowed)
        response = requests.get(f"{BASE_URL}/plan", timeout=5)
        passed = response.status_code == 405  # Method Not Allowed
        log_test("GET /plan returns 405 (Method Not Allowed)", passed,
                 f"Status: {response.status_code}")

        # DELETE on /plan should not work
        response = requests.delete(f"{BASE_URL}/plan", timeout=5)
        passed = response.status_code in [405, 422]
        log_test("DELETE /plan blocked", passed,
                 f"Status: {response.status_code}")

    except requests.exceptions.ConnectionError:
        log_test("HTTP method tests", False, "Server not running!")


def test_content_type():
    """Test 8: Content-Type validation"""
    print("\n--- Test 8: Content-Type Validation ---")
    try:
        # Send plain text instead of JSON
        response = requests.post(
            f"{BASE_URL}/plan",
            data="source=Chennai&destination=Madurai",
            headers={"Content-Type": "text/plain"},
            timeout=10
        )
        passed = response.status_code in [415, 422]
        log_test("Plain text content-type rejected", passed,
                 f"Status: {response.status_code}")

    except requests.exceptions.ConnectionError:
        log_test("Content-type test", False, "Server not running!")


def test_locations_endpoint():
    """Test 9: Locations endpoint"""
    print("\n--- Test 9: Locations Endpoint ---")
    try:
        response = requests.get(f"{BASE_URL}/locations", timeout=5)
        passed = response.status_code == 200
        log_test("Locations endpoint returns 200", passed)

        if passed:
            data = response.json()
            log_test("Locations response has 'locations' field", "locations" in data)
            log_test("Locations list is not empty",
                     len(data.get("locations", [])) > 0,
                     f"Count: {len(data.get('locations', []))}")

    except requests.exceptions.ConnectionError:
        log_test("Locations endpoint test", False, "Server not running!")


def test_special_characters():
    """Test 10: Special character injection"""
    print("\n--- Test 10: Special Character Injection ---")
    try:
        special_inputs = [
            {"source": "../../etc/passwd", "destination": "Madurai"},
            {"source": "null", "destination": "Madurai"},
            {"source": "undefined", "destination": "Madurai"},
            {"source": "true", "destination": "Madurai"},
            {"source": "1; ls -la", "destination": "Madurai"},
        ]

        for payload in special_inputs:
            response = requests.post(f"{BASE_URL}/plan", json=payload, timeout=10)
            passed = response.status_code == 422
            log_test(f"Special input '{payload['source'][:20]}' blocked",
                     passed, f"Status: {response.status_code}")

    except requests.exceptions.ConnectionError:
        log_test("Special character tests", False, "Server not running!")


def print_summary():
    """Print test summary"""
    total = test_results["passed"] + test_results["failed"]
    print("\n" + "="*60)
    print("SECURITY TEST SUMMARY")
    print("="*60)
    print(f"Total Tests: {total}")
    print(f"✅ Passed: {test_results['passed']}")
    print(f"❌ Failed: {test_results['failed']}")
    print(f"Pass Rate: {(test_results['passed']/total*100):.1f}%" if total > 0 else "No tests run")
    print("="*60)

    if test_results["failed"] > 0:
        print("\nFailed Tests:")
        for test in test_results["tests"]:
            if not test["passed"]:
                print(f"  ❌ {test['name']}")
                if test["details"]:
                    print(f"     {test['details']}")


def main():
    """Run all security tests"""
    print("="*60)
    print("SMART TRAVEL PLANNER - SECURITY TEST SUITE")
    print("="*60)
    print(f"Testing API at: {BASE_URL}")
    print("Make sure the server is running before running tests!")
    print("="*60)

    # Run all tests
    test_health_endpoint()
    test_valid_request()
    test_invalid_location()
    test_same_source_destination()
    test_missing_fields()
    test_security_headers()
    test_http_methods()
    test_content_type()
    test_locations_endpoint()
    test_special_characters()

    # Print summary
    print_summary()

    # Exit with error code if tests failed
    if test_results["failed"] > 0:
        sys.exit(1)
    else:
        sys.exit(0)


if __name__ == "__main__":
    main()
