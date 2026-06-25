#!/usr/bin/env python3

import requests
import sys
import json
from datetime import datetime, timezone, timedelta

class ProdiFYAPITester:
    def __init__(self, base_url="https://workflow-engine-120.preview.emergentagent.com/api"):
        self.base_url = base_url
        self.session = requests.Session()
        self.tests_run = 0
        self.tests_passed = 0
        self.admin_email = "admin@prodify.com"
        self.admin_password = "Admin123!"
        self.test_user_email = f"testuser_{datetime.now().strftime('%H%M%S')}@test.com"
        self.test_user_password = "TestPass123!"
        self.created_task_id = None

    def log_test(self, name, success, details=""):
        """Log test result"""
        self.tests_run += 1
        if success:
            self.tests_passed += 1
            print(f"✅ {name} - PASSED")
        else:
            print(f"❌ {name} - FAILED: {details}")
        return success

    def make_request(self, method, endpoint, data=None, expected_status=200):
        """Make HTTP request and return response"""
        url = f"{self.base_url}/{endpoint}"
        
        try:
            if method == 'GET':
                response = self.session.get(url)
            elif method == 'POST':
                response = self.session.post(url, json=data)
            elif method == 'PUT':
                response = self.session.put(url, json=data)
            elif method == 'DELETE':
                response = self.session.delete(url)
            
            success = response.status_code == expected_status
            return success, response
            
        except Exception as e:
            return False, str(e)

    def test_health_check(self):
        """Test API health check"""
        success, response = self.make_request('GET', '', expected_status=200)
        if success:
            try:
                data = response.json()
                return self.log_test("Health Check", 
                    "message" in data and "ProdiFY API is running" in data["message"])
            except:
                return self.log_test("Health Check", False, "Invalid JSON response")
        return self.log_test("Health Check", False, f"Status: {response.status_code if hasattr(response, 'status_code') else 'Connection Error'}")

    def test_user_registration(self):
        """Test user registration"""
        data = {
            "name": "Test User",
            "email": self.test_user_email,
            "password": self.test_user_password
        }
        
        success, response = self.make_request('POST', 'auth/register', data, expected_status=200)
        if success:
            try:
                user_data = response.json()
                return self.log_test("User Registration", 
                    "id" in user_data and "email" in user_data and user_data["email"] == self.test_user_email)
            except:
                return self.log_test("User Registration", False, "Invalid JSON response")
        return self.log_test("User Registration", False, f"Status: {response.status_code if hasattr(response, 'status_code') else 'Connection Error'}")

    def test_admin_login(self):
        """Test admin login"""
        data = {
            "email": self.admin_email,
            "password": self.admin_password
        }
        
        success, response = self.make_request('POST', 'auth/login', data, expected_status=200)
        if success:
            try:
                user_data = response.json()
                # Check if cookies are set
                has_cookies = 'access_token' in response.cookies or 'refresh_token' in response.cookies
                return self.log_test("Admin Login", 
                    "id" in user_data and "email" in user_data and has_cookies)
            except:
                return self.log_test("Admin Login", False, "Invalid JSON response")
        return self.log_test("Admin Login", False, f"Status: {response.status_code if hasattr(response, 'status_code') else 'Connection Error'}")

    def test_get_current_user(self):
        """Test get current user (requires authentication)"""
        success, response = self.make_request('GET', 'auth/me', expected_status=200)
        if success:
            try:
                user_data = response.json()
                return self.log_test("Get Current User", 
                    "id" in user_data and "email" in user_data)
            except:
                return self.log_test("Get Current User", False, "Invalid JSON response")
        return self.log_test("Get Current User", False, f"Status: {response.status_code if hasattr(response, 'status_code') else 'Connection Error'}")

    def test_create_task(self):
        """Test task creation"""
        data = {
            "title": "Test Task",
            "description": "This is a test task",
            "priority": "high",
            "status": "todo",
            "tags": ["test", "automation"]
        }
        
        success, response = self.make_request('POST', 'tasks', data, expected_status=200)
        if success:
            try:
                task_data = response.json()
                if "id" in task_data and task_data["title"] == "Test Task":
                    self.created_task_id = task_data["id"]
                    return self.log_test("Create Task", True)
                else:
                    return self.log_test("Create Task", False, "Missing task data")
            except:
                return self.log_test("Create Task", False, "Invalid JSON response")
        return self.log_test("Create Task", False, f"Status: {response.status_code if hasattr(response, 'status_code') else 'Connection Error'}")

    def test_get_tasks(self):
        """Test get tasks list"""
        success, response = self.make_request('GET', 'tasks', expected_status=200)
        if success:
            try:
                tasks = response.json()
                return self.log_test("Get Tasks", isinstance(tasks, list))
            except:
                return self.log_test("Get Tasks", False, "Invalid JSON response")
        return self.log_test("Get Tasks", False, f"Status: {response.status_code if hasattr(response, 'status_code') else 'Connection Error'}")

    def test_get_single_task(self):
        """Test get single task"""
        if not self.created_task_id:
            return self.log_test("Get Single Task", False, "No task ID available")
        
        success, response = self.make_request('GET', f'tasks/{self.created_task_id}', expected_status=200)
        if success:
            try:
                task_data = response.json()
                return self.log_test("Get Single Task", 
                    "id" in task_data and task_data["id"] == self.created_task_id)
            except:
                return self.log_test("Get Single Task", False, "Invalid JSON response")
        return self.log_test("Get Single Task", False, f"Status: {response.status_code if hasattr(response, 'status_code') else 'Connection Error'}")

    def test_update_task(self):
        """Test task update"""
        if not self.created_task_id:
            return self.log_test("Update Task", False, "No task ID available")
        
        data = {
            "title": "Updated Test Task",
            "description": "This task has been updated",
            "priority": "medium"
        }
        
        success, response = self.make_request('PUT', f'tasks/{self.created_task_id}', data, expected_status=200)
        if success:
            try:
                task_data = response.json()
                return self.log_test("Update Task", 
                    task_data["title"] == "Updated Test Task" and task_data["priority"] == "medium")
            except:
                return self.log_test("Update Task", False, "Invalid JSON response")
        return self.log_test("Update Task", False, f"Status: {response.status_code if hasattr(response, 'status_code') else 'Connection Error'}")

    def test_task_reorder(self):
        """Test task reorder/drag-drop"""
        if not self.created_task_id:
            return self.log_test("Task Reorder", False, "No task ID available")
        
        data = {
            "task_id": self.created_task_id,
            "new_status": "in_progress",
            "position": 0
        }
        
        success, response = self.make_request('POST', 'tasks/reorder', data, expected_status=200)
        if success:
            try:
                result = response.json()
                return self.log_test("Task Reorder", "message" in result)
            except:
                return self.log_test("Task Reorder", False, "Invalid JSON response")
        return self.log_test("Task Reorder", False, f"Status: {response.status_code if hasattr(response, 'status_code') else 'Connection Error'}")

    def test_task_stats(self):
        """Test task statistics"""
        success, response = self.make_request('GET', 'tasks/stats/summary', expected_status=200)
        if success:
            try:
                stats = response.json()
                required_fields = ["total", "todo", "in_progress", "done", "progress", "overdue"]
                return self.log_test("Task Stats", 
                    all(field in stats for field in required_fields))
            except:
                return self.log_test("Task Stats", False, "Invalid JSON response")
        return self.log_test("Task Stats", False, f"Status: {response.status_code if hasattr(response, 'status_code') else 'Connection Error'}")

    def test_search_tasks(self):
        """Test task search functionality"""
        success, response = self.make_request('GET', 'tasks?search=Updated', expected_status=200)
        if success:
            try:
                tasks = response.json()
                return self.log_test("Search Tasks", isinstance(tasks, list))
            except:
                return self.log_test("Search Tasks", False, "Invalid JSON response")
        return self.log_test("Search Tasks", False, f"Status: {response.status_code if hasattr(response, 'status_code') else 'Connection Error'}")

    def test_filter_tasks(self):
        """Test task filtering"""
        success, response = self.make_request('GET', 'tasks?priority=medium&status=in_progress', expected_status=200)
        if success:
            try:
                tasks = response.json()
                return self.log_test("Filter Tasks", isinstance(tasks, list))
            except:
                return self.log_test("Filter Tasks", False, "Invalid JSON response")
        return self.log_test("Filter Tasks", False, f"Status: {response.status_code if hasattr(response, 'status_code') else 'Connection Error'}")

    def test_get_tags(self):
        """Test get tags"""
        success, response = self.make_request('GET', 'tags', expected_status=200)
        if success:
            try:
                tags = response.json()
                return self.log_test("Get Tags", isinstance(tags, list))
            except:
                return self.log_test("Get Tags", False, "Invalid JSON response")
        return self.log_test("Get Tags", False, f"Status: {response.status_code if hasattr(response, 'status_code') else 'Connection Error'}")

    def test_delete_task(self):
        """Test task deletion"""
        if not self.created_task_id:
            return self.log_test("Delete Task", False, "No task ID available")
        
        success, response = self.make_request('DELETE', f'tasks/{self.created_task_id}', expected_status=200)
        if success:
            try:
                result = response.json()
                return self.log_test("Delete Task", "message" in result)
            except:
                return self.log_test("Delete Task", False, "Invalid JSON response")
        return self.log_test("Delete Task", False, f"Status: {response.status_code if hasattr(response, 'status_code') else 'Connection Error'}")

    def test_logout(self):
        """Test user logout"""
        success, response = self.make_request('POST', 'auth/logout', expected_status=200)
        if success:
            try:
                result = response.json()
                return self.log_test("Logout", "message" in result)
            except:
                return self.log_test("Logout", False, "Invalid JSON response")
        return self.log_test("Logout", False, f"Status: {response.status_code if hasattr(response, 'status_code') else 'Connection Error'}")

    def test_brute_force_protection(self):
        """Test brute force protection"""
        print("\n🔒 Testing brute force protection...")
        
        # Try 6 failed login attempts
        failed_attempts = 0
        for i in range(6):
            data = {
                "email": "test@example.com",
                "password": "wrongpassword"
            }
            success, response = self.make_request('POST', 'auth/login', data, expected_status=401)
            if success:
                failed_attempts += 1
            elif hasattr(response, 'status_code') and response.status_code == 429:
                # Got rate limited, which is expected
                return self.log_test("Brute Force Protection", True)
        
        # If we didn't get rate limited after 6 attempts, that's a problem
        return self.log_test("Brute Force Protection", False, f"No rate limiting after {failed_attempts} failed attempts")

    def run_all_tests(self):
        """Run all API tests"""
        print("🚀 Starting ProdiFY API Tests...")
        print(f"📍 Testing against: {self.base_url}")
        print("=" * 60)

        # Test sequence
        tests = [
            self.test_health_check,
            self.test_user_registration,
            self.test_admin_login,
            self.test_get_current_user,
            self.test_create_task,
            self.test_get_tasks,
            self.test_get_single_task,
            self.test_update_task,
            self.test_task_reorder,
            self.test_task_stats,
            self.test_search_tasks,
            self.test_filter_tasks,
            self.test_get_tags,
            self.test_delete_task,
            self.test_logout,
            self.test_brute_force_protection
        ]

        for test in tests:
            test()

        # Print summary
        print("\n" + "=" * 60)
        print(f"📊 Test Results: {self.tests_passed}/{self.tests_run} passed")
        success_rate = (self.tests_passed / self.tests_run * 100) if self.tests_run > 0 else 0
        print(f"📈 Success Rate: {success_rate:.1f}%")
        
        if self.tests_passed == self.tests_run:
            print("🎉 All tests passed!")
            return 0
        else:
            print("⚠️  Some tests failed!")
            return 1

def main():
    tester = ProdiFYAPITester()
    return tester.run_all_tests()

if __name__ == "__main__":
    sys.exit(main())