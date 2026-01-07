# Copyright (c) 2025 Bytedance Ltd. and/or its affiliates

#  Licensed under the Apache License, Version 2.0 (the "License");
#  you may not use this file except in compliance with the License.
#  You may obtain a copy of the License at

#      http://www.apache.org/licenses/LICENSE-2.0

#  Unless required by applicable law or agreed to in writing, software
#  distributed under the License is distributed on an "AS IS" BASIS,
#  WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
#  See the License for the specific language governing permissions and
#  limitations under the License.
#!/usr/bin/env python3



import json

def extract_test_names():
    """Extract all test names from the GRHydro test results"""
    
    with open('test_results.json', 'r') as f:
        data = json.load(f)
    
    test_results = data[0]['test_result']['test_results']
    
    print("GRHydro Test Names and Status:")
    print("=" * 60)
    
    passed_tests = []
    failed_tests = []
    
    for test in test_results:
        test_name = test['test_name']
        success = test['success']
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{test_name:35s} {status}")
        
        if success:
            passed_tests.append(test_name)
        else:
            failed_tests.append(test_name)
    
    print("\n" + "=" * 60)
    print(f"Total tests: {len(test_results)}")
    print(f"Passed: {len(passed_tests)}")
    print(f"Failed: {len(failed_tests)}")
    
    # Write test lists to files
    with open('passed_tests.txt', 'w') as f:
        for test in passed_tests:
            f.write(f"{test}\n")
    
    with open('failed_tests.txt', 'w') as f:
        for test in failed_tests:
            f.write(f"{test}\n")
    
    with open('all_tests.txt', 'w') as f:
        for test in test_results:
            f.write(f"{test['test_name']}\n")
    
    print("\nTest lists written to:")
    print("- all_tests.txt (all 10 tests)")
    print("- passed_tests.txt (6 passing tests)")
    print("- failed_tests.txt (4 failing tests)")

if __name__ == "__main__":
    extract_test_names()
