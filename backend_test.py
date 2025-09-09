import requests
import sys
import json
from datetime import datetime

class CodeReviewAPITester:
    def __init__(self, base_url="https://pr-review-bot.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.tests_run = 0
        self.tests_passed = 0
        self.review_ids = []

    def run_test(self, name, method, endpoint, expected_status, data=None, timeout=60):
        """Run a single API test"""
        url = f"{self.api_url}/{endpoint}"
        headers = {'Content-Type': 'application/json'}

        self.tests_run += 1
        print(f"\n🔍 Testing {name}...")
        print(f"   URL: {url}")
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=headers, timeout=timeout)
            elif method == 'POST':
                response = requests.post(url, json=data, headers=headers, timeout=timeout)

            success = response.status_code == expected_status
            if success:
                self.tests_passed += 1
                print(f"✅ Passed - Status: {response.status_code}")
                try:
                    response_data = response.json()
                    print(f"   Response keys: {list(response_data.keys()) if isinstance(response_data, dict) else f'Array with {len(response_data)} items'}")
                    return True, response_data
                except:
                    return True, {}
            else:
                print(f"❌ Failed - Expected {expected_status}, got {response.status_code}")
                try:
                    error_detail = response.json()
                    print(f"   Error: {error_detail}")
                except:
                    print(f"   Error: {response.text}")
                return False, {}

        except requests.exceptions.Timeout:
            print(f"❌ Failed - Request timed out after {timeout} seconds")
            return False, {}
        except Exception as e:
            print(f"❌ Failed - Error: {str(e)}")
            return False, {}

    def test_root_endpoint(self):
        """Test the root API endpoint"""
        success, response = self.run_test(
            "Root API Endpoint",
            "GET",
            "",
            200
        )
        return success

    def test_file_upload_analysis(self):
        """Test file upload analysis with Python code"""
        test_code = '''def bad_function():
    x=1+2
    print("hello world")
    return x

# Missing docstring
def another_function(param):
    if param==None:
        return False
    return True
'''
        
        success, response = self.run_test(
            "File Upload Analysis (Python)",
            "POST",
            "analyze/upload",
            200,
            data={
                "filename": "test.py",
                "content": test_code,
                "language": "python"
            },
            timeout=120  # AI analysis can take time
        )
        
        if success and response:
            # Store review ID for later tests
            if 'id' in response:
                self.review_ids.append(response['id'])
            
            # Validate response structure
            required_fields = ['id', 'filename', 'language', 'issues', 'ai_suggestions', 'score', 'timestamp']
            missing_fields = [field for field in required_fields if field not in response]
            if missing_fields:
                print(f"⚠️  Missing fields in response: {missing_fields}")
            else:
                print(f"   ✅ All required fields present")
                print(f"   📊 Score: {response.get('score', 'N/A')}/100")
                print(f"   🐛 Issues found: {len(response.get('issues', []))}")
                print(f"   💡 AI suggestions: {len(response.get('ai_suggestions', []))}")
        
        return success

    def test_javascript_file_analysis(self):
        """Test file upload analysis with JavaScript code"""
        test_code = '''function badCode() {
    var x = 1;
    console.log(x);
    if (x = 2) {  // Assignment instead of comparison
        return x;
    }
}

// Missing semicolon
var globalVar = "test"
'''
        
        success, response = self.run_test(
            "File Upload Analysis (JavaScript)",
            "POST",
            "analyze/upload",
            200,
            data={
                "filename": "test.js",
                "content": test_code,
                "language": "javascript"
            },
            timeout=120
        )
        
        if success and response:
            if 'id' in response:
                self.review_ids.append(response['id'])
            print(f"   📊 Score: {response.get('score', 'N/A')}/100")
            print(f"   🐛 Issues found: {len(response.get('issues', []))}")
            print(f"   💡 AI suggestions: {len(response.get('ai_suggestions', []))}")
        
        return success

    def test_repository_analysis(self):
        """Test GitHub repository analysis"""
        success, response = self.run_test(
            "Repository Analysis",
            "POST",
            "analyze/repository",
            200,
            data={
                "repository_url": "https://github.com/octocat/Hello-World",
                "branch": "master"
            },
            timeout=180  # Repository analysis can take longer
        )
        
        if success and response:
            if isinstance(response, list):
                print(f"   📁 Files analyzed: {len(response)}")
                for i, result in enumerate(response[:3]):  # Show first 3 results
                    if 'id' in result:
                        self.review_ids.append(result['id'])
                    print(f"   File {i+1}: {result.get('filename', 'Unknown')} - Score: {result.get('score', 'N/A')}/100")
            else:
                print(f"   ⚠️  Expected array response, got: {type(response)}")
        
        return success

    def test_get_reviews(self):
        """Test getting recent reviews"""
        success, response = self.run_test(
            "Get Recent Reviews",
            "GET",
            "reviews?limit=10",
            200
        )
        
        if success and response:
            if isinstance(response, list):
                print(f"   📋 Reviews found: {len(response)}")
                if len(response) > 0:
                    first_review = response[0]
                    print(f"   Latest review: {first_review.get('filename', 'N/A')} ({first_review.get('language', 'N/A')})")
            else:
                print(f"   ⚠️  Expected array response, got: {type(response)}")
        
        return success

    def test_get_specific_review(self):
        """Test getting a specific review by ID"""
        if not self.review_ids:
            print("⚠️  No review IDs available for specific review test")
            return True  # Skip this test
        
        review_id = self.review_ids[0]
        success, response = self.run_test(
            f"Get Specific Review ({review_id[:8]}...)",
            "GET",
            f"reviews/{review_id}",
            200
        )
        
        if success and response:
            print(f"   📄 Review details: {response.get('filename', 'N/A')} - Score: {response.get('score', 'N/A')}/100")
        
        return success

    def test_error_handling(self):
        """Test error handling with invalid inputs"""
        print("\n🧪 Testing Error Handling...")
        
        # Test empty file upload
        success1, _ = self.run_test(
            "Empty File Upload",
            "POST",
            "analyze/upload",
            422,  # Validation error expected
            data={
                "filename": "",
                "content": "",
                "language": "python"
            }
        )
        
        # Test invalid repository URL
        success2, _ = self.run_test(
            "Invalid Repository URL",
            "POST",
            "analyze/repository",
            400,  # Bad request expected
            data={
                "repository_url": "not-a-valid-url",
                "branch": "main"
            }
        )
        
        # Test non-existent review ID
        success3, _ = self.run_test(
            "Non-existent Review ID",
            "GET",
            "reviews/non-existent-id",
            404  # Not found expected
        )
        
        return success1 and success2 and success3

def main():
    print("🚀 Starting AI Code Review Bot API Tests")
    print("=" * 50)
    
    tester = CodeReviewAPITester()
    
    # Run all tests
    tests = [
        tester.test_root_endpoint,
        tester.test_file_upload_analysis,
        tester.test_javascript_file_analysis,
        tester.test_repository_analysis,
        tester.test_get_reviews,
        tester.test_get_specific_review,
        tester.test_error_handling
    ]
    
    for test in tests:
        try:
            test()
        except Exception as e:
            print(f"❌ Test failed with exception: {str(e)}")
    
    # Print final results
    print("\n" + "=" * 50)
    print(f"📊 Final Results: {tester.tests_passed}/{tester.tests_run} tests passed")
    
    if tester.tests_passed == tester.tests_run:
        print("🎉 All tests passed!")
        return 0
    else:
        print("⚠️  Some tests failed. Check the output above for details.")
        return 1

if __name__ == "__main__":
    sys.exit(main())