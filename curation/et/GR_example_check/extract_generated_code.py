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
"""
Script to extract generated code from ET evaluation results JSON file
"""



import json
import sys
from pathlib import Path

def extract_generated_code():
    """Extract specific generated code examples from the evaluation results"""
    
    results_file = Path("/Users/bytedance/ET_develop/results/evaluation_results_20250929_204824.json")
    output_dir = Path("/Users/bytedance/ET_develop/GR_example_check")
    
    # Target examples to extract
    targets = {
        767: {
            "filename": "Misner_multiple.c", 
            "output": "Misner_multiple_generated.c",
            "description": "Misner multiple black holes - PASSED all tests"
        },
        769: {
            "filename": "BrillLindquist.c",
            "output": "BrillLindquist_generated.c", 
            "description": "Brill-Lindquist black holes - FAILED test_bl"
        },
        764: {
            "filename": "Misner_standard.c",
            "output": "Misner_standard_generated.c",
            "description": "Misner standard black holes - FAILED test_misner"
        }
    }
    
    print("Loading evaluation results...")
    
    try:
        with open(results_file, 'r') as f:
            # Load JSON data
            data = json.load(f)
            print(f"Loaded {len(data)} evaluation results")
    except Exception as e:
        print(f"Error loading JSON file: {e}")
        return
    
    found_examples = {}
    
    # Search through all results
    for result in data:
        if "example_index" in result and result["example_index"] in targets:
            example_idx = result["example_index"]
            expected_filename = targets[example_idx]["filename"]
            
            # Verify this is the right file
            if result.get("src_filename") == expected_filename:
                found_examples[example_idx] = result
                print(f"Found example {example_idx}: {expected_filename}")
                print(f"  - {targets[example_idx]['description']}")
                print(f"  - Thorn: {result.get('thorn_name', 'N/A')}")
                print(f"  - Build success: {result.get('build_result', {}).get('success', 'N/A')}")
                
                test_result = result.get('test_result', {})
                if 'test_results' in test_result:
                    passed = test_result.get('passed_tests', 0)
                    total = test_result.get('total_tests', 0)
                    print(f"  - Tests: {passed}/{total} passed")
                
                print()
    
    # Extract and save generated code
    for example_idx, result in found_examples.items():
        target_info = targets[example_idx]
        output_file = output_dir / target_info["output"]
        
        if "generated_code" in result:
            generated_code = result["generated_code"]
            
            # Save to file
            with open(output_file, 'w') as f:
                f.write(generated_code)
            
            print(f"Extracted generated code for example {example_idx}")
            print(f"  Saved to: {output_file}")
            print(f"  Code length: {len(generated_code)} characters")
            print()
        else:
            print(f"Warning: No generated_code found for example {example_idx}")
    
    # Summary
    missing = set(targets.keys()) - set(found_examples.keys())
    if missing:
        print(f"Missing examples: {missing}")
        print("Searching for any examples with matching filenames...")
        
        for result in data:
            src_file = result.get("src_filename", "")
            for missing_idx in missing:
                if targets[missing_idx]["filename"] in src_file:
                    print(f"  Found similar: example {result.get('example_index')} - {src_file}")
    
    print(f"Successfully extracted {len(found_examples)}/{len(targets)} examples")
    
    # Show some basic statistics from the extracted examples
    for example_idx, result in found_examples.items():
        print(f"\nExample {example_idx} details:")
        print(f"  Worker ID: {result.get('worker_id', 'N/A')}")
        print(f"  Timestamp: {result.get('timestamp', 'N/A')}")
        if 'score_result' in result:
            score = result['score_result']
            print(f"  Overall Score: {score.get('overall_score', 'N/A')}")
            print(f"  Build Score: {score.get('build_score', 'N/A')}")
            print(f"  Test Score: {score.get('test_accuracy_score', 'N/A')}")

if __name__ == "__main__":
    extract_generated_code()
