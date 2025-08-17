import requests
import sys
import os
from datetime import datetime
import json
from io import BytesIO
from PIL import Image
import numpy as np

class BloodVisionAPITester:
    def __init__(self, base_url="https://bloodvision-lab.preview.emergentagent.com/api"):
        self.base_url = base_url
        self.tests_run = 0
        self.tests_passed = 0
        self.analysis_id = None

    def run_test(self, name, method, endpoint, expected_status, data=None, files=None):
        """Run a single API test"""
        url = f"{self.base_url}/{endpoint}"
        headers = {}
        
        # Don't set Content-Type for file uploads
        if not files:
            headers['Content-Type'] = 'application/json'

        self.tests_run += 1
        print(f"\n🔍 Testing {name}...")
        print(f"   URL: {url}")
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=headers)
            elif method == 'POST':
                if files:
                    response = requests.post(url, files=files, data=data)
                else:
                    response = requests.post(url, json=data, headers=headers)

            success = response.status_code == expected_status
            if success:
                self.tests_passed += 1
                print(f"✅ Passed - Status: {response.status_code}")
                try:
                    response_data = response.json()
                    print(f"   Response: {json.dumps(response_data, indent=2)[:200]}...")
                    return True, response_data
                except:
                    return True, {}
            else:
                print(f"❌ Failed - Expected {expected_status}, got {response.status_code}")
                try:
                    error_data = response.json()
                    print(f"   Error: {error_data}")
                except:
                    print(f"   Error: {response.text}")
                return False, {}

        except Exception as e:
            print(f"❌ Failed - Error: {str(e)}")
            return False, {}

    def create_test_image(self):
        """Create a simple test image that resembles blood cells"""
        # Create a 400x400 RGB image with white background
        img = Image.new('RGB', (400, 400), color='white')
        pixels = img.load()
        
        # Add some circular shapes to simulate blood cells
        center_points = [(100, 100), (200, 150), (300, 200), (150, 250), (250, 300)]
        
        for center_x, center_y in center_points:
            for x in range(max(0, center_x-20), min(400, center_x+20)):
                for y in range(max(0, center_y-20), min(400, center_y+20)):
                    distance = ((x - center_x) ** 2 + (y - center_y) ** 2) ** 0.5
                    if distance <= 15:
                        # Create reddish circular shapes
                        intensity = max(0, 255 - int(distance * 10))
                        pixels[x, y] = (intensity, intensity//3, intensity//3)
        
        # Convert to bytes
        img_bytes = BytesIO()
        img.save(img_bytes, format='PNG')
        img_bytes.seek(0)
        return img_bytes

    def test_health_endpoint(self):
        """Test the health check endpoint"""
        success, response = self.run_test(
            "Health Check",
            "GET",
            "health",
            200
        )
        return success

    def test_analyze_blood_sample(self):
        """Test blood sample analysis with a test image"""
        test_image = self.create_test_image()
        
        files = {
            'file': ('test_blood_sample.png', test_image, 'image/png')
        }
        
        success, response = self.run_test(
            "Analyze Blood Sample",
            "POST",
            "analyze-blood-sample",
            200,
            files=files
        )
        
        if success and 'analysis_id' in response:
            self.analysis_id = response['analysis_id']
            print(f"   Analysis ID: {self.analysis_id}")
            
            # Validate response structure
            if 'results' in response:
                results = response['results']
                required_fields = ['blockage_detected', 'blockage_severity', 'affected_cells', 
                                 'total_cells', 'blockage_percentage']
                
                for field in required_fields:
                    if field not in results:
                        print(f"❌ Missing required field: {field}")
                        return False
                
                print(f"   Blockage Detected: {results['blockage_detected']}")
                print(f"   Severity: {results['blockage_severity']}")
                print(f"   Affected Cells: {results['affected_cells']}/{results['total_cells']}")
                print(f"   Blockage Percentage: {results['blockage_percentage']}%")
                
            if 'recommendations' in response:
                print(f"   Recommendations: {len(response['recommendations'])} provided")
        
        return success

    def test_analysis_history(self):
        """Test getting analysis history"""
        success, response = self.run_test(
            "Get Analysis History",
            "GET",
            "analysis-history",
            200
        )
        
        if success and 'analyses' in response:
            analyses = response['analyses']
            print(f"   Found {len(analyses)} analyses in history")
            
            if len(analyses) > 0:
                # Validate structure of first analysis
                first_analysis = analyses[0]
                required_fields = ['analysis_id', 'filename', 'analysis_timestamp', 'results']
                
                for field in required_fields:
                    if field not in first_analysis:
                        print(f"❌ Missing required field in history: {field}")
                        return False
                        
                print(f"   Latest analysis: {first_analysis['filename']} - {first_analysis['results']['blockage_severity']}")
        
        return success

    def test_get_analysis_details(self):
        """Test getting specific analysis details"""
        if not self.analysis_id:
            print("⚠️  Skipping analysis details test - no analysis ID available")
            return True
            
        success, response = self.run_test(
            "Get Analysis Details",
            "GET",
            f"analysis/{self.analysis_id}",
            200
        )
        
        if success and 'analysis' in response:
            analysis = response['analysis']
            print(f"   Retrieved analysis: {analysis.get('filename', 'Unknown')}")
            print(f"   Timestamp: {analysis.get('analysis_timestamp', 'Unknown')}")
        
        return success

    def test_invalid_file_upload(self):
        """Test uploading an invalid file type"""
        # Create a text file instead of an image
        text_content = BytesIO(b"This is not an image file")
        
        files = {
            'file': ('test.txt', text_content, 'text/plain')
        }
        
        success, response = self.run_test(
            "Invalid File Upload",
            "POST",
            "analyze-blood-sample",
            400,  # Expecting 400 Bad Request
            files=files
        )
        
        return success

    def test_missing_file_upload(self):
        """Test uploading without a file"""
        success, response = self.run_test(
            "Missing File Upload",
            "POST",
            "analyze-blood-sample",
            422,  # Expecting 422 Unprocessable Entity
        )
        
        return success

def main():
    print("🩸 BloodVision Lab API Testing Suite")
    print("=" * 50)
    
    # Initialize tester
    tester = BloodVisionAPITester()
    
    # Run all tests
    tests = [
        ("Health Check", tester.test_health_endpoint),
        ("Blood Sample Analysis", tester.test_analyze_blood_sample),
        ("Analysis History", tester.test_analysis_history),
        ("Analysis Details", tester.test_get_analysis_details),
        ("Invalid File Upload", tester.test_invalid_file_upload),
        ("Missing File Upload", tester.test_missing_file_upload),
    ]
    
    print(f"\nRunning {len(tests)} test suites...")
    
    for test_name, test_func in tests:
        print(f"\n{'='*20} {test_name} {'='*20}")
        try:
            test_func()
        except Exception as e:
            print(f"❌ Test suite failed with exception: {str(e)}")
    
    # Print final results
    print(f"\n{'='*50}")
    print(f"📊 Final Results:")
    print(f"   Tests Run: {tester.tests_run}")
    print(f"   Tests Passed: {tester.tests_passed}")
    print(f"   Success Rate: {(tester.tests_passed/tester.tests_run)*100:.1f}%" if tester.tests_run > 0 else "No tests run")
    
    if tester.tests_passed == tester.tests_run:
        print("🎉 All tests passed!")
        return 0
    else:
        print("⚠️  Some tests failed. Check the output above for details.")
        return 1

if __name__ == "__main__":
    sys.exit(main())