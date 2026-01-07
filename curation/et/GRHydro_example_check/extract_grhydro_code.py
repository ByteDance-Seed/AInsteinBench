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

def extract_grhydro_code():
    """Extract the generated GRHydro_Source.cc code from test results"""
    
    # Read the test results
    with open('test_results.json', 'r') as f:
        data = json.load(f)
    
    # Extract the generated code
    generated_code = data[0]['generated_code']
    
    # Write the generated code
    with open('GRHydro_Source_generated.cc', 'w') as f:
        f.write(generated_code)
    
    print("Generated code extracted to GRHydro_Source_generated.cc")
    
    # Print some basic info
    print(f"Example index: {data[0]['example_index']}")
    print(f"Thorn name: {data[0]['thorn_name']}")
    print(f"Source filename: {data[0]['src_filename']}")
    print(f"Build success: {data[0]['build_result']['success']}")
    print(f"Test success: {data[0]['test_result']['success']}")
    print(f"Total tests: {data[0]['test_result']['total_tests']}")
    print(f"Passed tests: {data[0]['test_result']['passed_tests']}")
    print(f"Failed tests: {data[0]['test_result']['failed_tests']}")

if __name__ == "__main__":
    extract_grhydro_code()
