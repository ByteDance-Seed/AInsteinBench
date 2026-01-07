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
Simple script to test the Question class with sample questions
"""



import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from ainsteinbench.question import Question
import json


def test_sample_question(filepath):
    """Test loading and validating a sample question"""
    print(f"\n{'='*60}")
    print(f"Testing: {filepath}")
    print(f"{'='*60}")
    
    try:
        # Load the file
        with open(filepath, 'r') as f:
            data = json.load(f)
        
        print(f"✓ Successfully loaded JSON")
        
        # Create Question
        question = Question.from_dict(data)
        print(f"✓ Successfully created Question object")
        
        # Validate
        is_valid, errors = question.validate()
        if is_valid:
            print(f"✓ Question is valid!")
        else:
            print(f"✗ Validation errors:")
            for error in errors:
                print(f"  - {error}")
            return False
        
        # Print info
        print(f"\nQuestion Details:")
        print(f"  ID: {question.question_id}")
        print(f"  Type: {question.question_type}")
        print(f"  Description: {question.description}")
        print(f"  Difficulty: {question.difficulty or 'N/A'}")
        
        # Test serialization
        json_str = question.to_json()
        print(f"  JSON size: {len(json_str)} bytes")
        
        # Test round-trip
        question2 = Question.from_json(json_str)
        assert question == question2
        print(f"✓ Round-trip serialization works")
        
        print(f"\n{'='*60}")
        print(f"✅ All tests passed for {os.path.basename(filepath)}")
        print(f"{'='*60}")
        return True
        
    except Exception as e:
        print(f"✗ Error: {e}")
        import traceback
        traceback.print_exc()
        print(f"\n{'='*60}")
        print(f"❌ Tests failed for {os.path.basename(filepath)}")
        print(f"{'='*60}")
        return False


def main():
    """Main function"""
    print("\n" + "="*60)
    print("AInsteinBench Question Class Test")
    print("="*60)
    
    # Get sample questions directory
    script_dir = os.path.dirname(os.path.abspath(__file__))
    questions_dir = os.path.join(script_dir, '..', 'data', 'questions')
    
    # Find all sample JSON files
    sample_files = [
        os.path.join(questions_dir, f)
        for f in os.listdir(questions_dir)
        if f.startswith('sample_') and f.endswith('.json')
    ]
    
    if not sample_files:
        print("No sample question files found!")
        return 1
    
    print(f"Found {len(sample_files)} sample question(s)")
    
    # Test each file
    results = []
    for filepath in sorted(sample_files):
        result = test_sample_question(filepath)
        results.append((filepath, result))
    
    # Summary
    print("\n" + "="*60)
    print("SUMMARY")
    print("="*60)
    
    passed = sum(1 for _, r in results if r)
    total = len(results)
    
    for filepath, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status}: {os.path.basename(filepath)}")
    
    print(f"\nTotal: {passed}/{total} passed")
    
    if passed == total:
        print("\n🎉 All tests passed!")
        return 0
    else:
        print(f"\n⚠️  {total - passed} test(s) failed")
        return 1


if __name__ == "__main__":
    sys.exit(main())


