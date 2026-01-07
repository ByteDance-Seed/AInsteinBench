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
Extract reference answers from unified question files and save to data/answers/

This script reads questions from data/questions/*.jsonl and extracts the
reference answers, saving them to data/answers/ with appropriate file extensions.
"""


import sys
import os
import json
import argparse
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from ainsteinbench.question import Question


def extract_answers_from_jsonl(
    input_file: str,
    output_dir: str,
    verbose: bool = True
):
    """
    Extract reference answers from a unified question JSONL file.
    
    Args:
        input_file: Path to input JSONL file with questions
        output_dir: Directory to save extracted answers
        verbose: Whether to print progress
    """
    # Create output directory
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    
    # Track statistics
    total_questions = 0
    extracted_et = 0
    extracted_msb = 0
    errors = []
    
    # Read and process each question
    if verbose:
        print(f"Reading questions from {input_file}...")
    
    with open(input_file, 'r') as f:
        for line_num, line in enumerate(f, 1):
            try:
                # Parse question
                question_data = json.loads(line)
                question = Question.from_dict(question_data)
                total_questions += 1
                
                question_id = question.question_id
                question_type = question.question_type
                
                # Extract answer based on type
                if question_type == 'einstein_toolkit':
                    # ET answers contain src_code
                    src_code = question_data['answer'].get('src_code', '')
                    if src_code:
                        # Save as .c or .cc file
                        # Determine extension from original filename if available
                        src_filename = question_data['content'].get('src_filename', '')
                        if src_filename.endswith('.cc') or src_filename.endswith('.C'):
                            ext = '.cc'
                        elif src_filename.endswith('.F'):
                            ext = '.F'
                        else:
                            ext = '.c'
                        
                        output_file = output_path / f"{question_id}{ext}"
                        with open(output_file, 'w') as out_f:
                            out_f.write(src_code)
                        extracted_et += 1
                        
                        if verbose:
                            print(f"  ✓ Extracted ET answer: {output_file.name}")
                    else:
                        errors.append(f"Line {line_num}: ET question {question_id} has empty src_code")
                
                elif question_type == 'multi_swe_bench':
                    # MSB answers contain fix_patch
                    fix_patch = question_data['answer'].get('fix_patch', '')
                    if fix_patch:
                        # Save as .patch file
                        output_file = output_path / f"{question_id}.patch"
                        with open(output_file, 'w') as out_f:
                            out_f.write(fix_patch)
                        extracted_msb += 1
                        
                        if verbose:
                            print(f"  ✓ Extracted MSB answer: {output_file.name}")
                    else:
                        errors.append(f"Line {line_num}: MSB question {question_id} has empty fix_patch")
                
                else:
                    errors.append(f"Line {line_num}: Unknown question type '{question_type}'")
                    
            except json.JSONDecodeError as e:
                errors.append(f"Line {line_num}: JSON decode error - {e}")
            except Exception as e:
                errors.append(f"Line {line_num}: Error - {e}")
    
    # Print summary
    print(f"\n{'='*70}")
    print("Answer Extraction Summary")
    print(f"{'='*70}")
    print(f"Input file: {input_file}")
    print(f"Output directory: {output_dir}")
    print(f"Total questions processed: {total_questions}")
    print(f"  - ET answers extracted: {extracted_et}")
    print(f"  - MSB answers extracted: {extracted_msb}")
    print(f"  - Errors: {len(errors)}")
    
    if errors and verbose:
        print("\nErrors encountered:")
        for error in errors[:10]:  # Show first 10 errors
            print(f"  - {error}")
        if len(errors) > 10:
            print(f"  ... and {len(errors) - 10} more errors")
    
    print(f"{'='*70}\n")


def main():
    """Main function"""
    parser = argparse.ArgumentParser(
        description='Extract reference answers from unified question files'
    )
    
    parser.add_argument(
        '--input',
        type=str,
        help='Input JSONL file path (if not specified, process all files in data/questions/)'
    )
    parser.add_argument(
        '--output-dir',
        type=str,
        default='data/answers',
        help='Output directory for answers (default: data/answers)'
    )
    parser.add_argument(
        '--quiet',
        action='store_true',
        help='Suppress verbose output'
    )
    
    args = parser.parse_args()
    
    # Determine input files
    if args.input:
        input_files = [args.input]
    else:
        # Find all JSONL files in data/questions/
        questions_dir = Path('data/questions')
        if not questions_dir.exists():
            print(f"Error: Questions directory '{questions_dir}' not found")
            sys.exit(1)
        
        input_files = list(questions_dir.glob('*.jsonl'))
        if not input_files:
            print(f"Error: No JSONL files found in '{questions_dir}'")
            sys.exit(1)
        
        input_files = [str(f) for f in input_files]
    
    # Process each input file
    for input_file in input_files:
        extract_answers_from_jsonl(
            input_file,
            args.output_dir,
            verbose=not args.quiet
        )


if __name__ == '__main__':
    main()

