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
Convert Multi-SWE-bench dataset to AInsteinBench unified format

This script converts MSB dataset entries (from local JSONL files)
to the unified AInsteinBench question format.
"""


import sys
import os
import json
import argparse
from pathlib import Path
from typing import Dict, Any, List, Optional

# Add parent directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from ainsteinbench.question import Question


def convert_msb_entry_to_question(
    entry: Dict[str, Any],
    config: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Convert a single MSB dataset entry to unified question format.
    
    Args:
        entry: MSB dataset entry with PR information
        config: Optional configuration for defaults
        
    Returns:
        Dictionary in unified question format
    """
    org = entry.get('org', '')
    repo = entry.get('repo', '')
    pr_number = entry.get('number', 0)
    
    # Create question ID
    question_id = f"MSB_{org}_{repo}_pr{pr_number}"
    
    # Create Docker image name
    # Format: mswebench/amrex-codes_m_amrex:pr-4552
    # org: AMReX-Codes -> amrex-codes, repo: amrex -> amrex
    org_formatted = org.replace('_', '-').lower()
    repo_lower = repo.lower()
    
    # Get configuration defaults
    if config is None:
        config = {
            'docker_image_template': 'mswebench/{org_formatted}_m_{repo_lower}:pr-{number}',
            'working_directory': '/testbed',
            'resolve_points': 100,
            'scoring_method': 'binary'
        }
    
    docker_image = config.get(
        'docker_image_template',
        'mswebench/{org_formatted}_m_{repo_lower}:pr-{number}'
    ).format(
        org_formatted=org_formatted,
        repo_lower=repo_lower,
        number=pr_number
    )
    
    # Create description
    title = entry.get('title', '')
    description = f"{title} ({org}/{repo}#{pr_number})"
    
    # Get base commit
    base_commit = ''
    if 'base' in entry and isinstance(entry['base'], dict):
        base_commit = entry['base'].get('sha', '')
    
    # Get resolved issues
    resolved_issues = entry.get('resolved_issues', [])
    
    # Get commits info
    commits = entry.get('commits', [])
    commits_info = []
    if isinstance(commits, list):
        for commit in commits:
            if isinstance(commit, dict):
                commits_info.append({
                    'sha': commit.get('sha', ''),
                    'message': commit.get('commit', {}).get('message', '') if 'commit' in commit else ''
                })
    
    # Build unified question
    question_data = {
        'question_id': question_id,
        'question_type': 'multi_swe_bench',
        'description': description,
        'content': {
            'org': org,
            'repo': repo,
            'pr_number': pr_number,
            'issue_title': title,
            'issue_body': entry.get('body', ''),
            'base_commit': base_commit,
            'resolved_issues': resolved_issues,
            'commits': commits_info,
            'diff_url': entry.get('diff_url', ''),
            'patch_url': entry.get('patch_url', ''),
            'html_url': entry.get('html_url', ''),
            'created_at': entry.get('created_at', ''),
            'merged_at': entry.get('merged_at', '')
        },
        'environment': {
            'env_type': 'docker',
            'docker_image': docker_image,
            'working_directory': config.get('working_directory', '/testbed'),
            'needs_build': True
        },
        'answer': {
            'fix_patch': entry.get('fix_patch', '')
        },
        'test': {
            'test_patch': entry.get('test_patch', ''),
            'pass_criteria': 'all_tests_pass'
        },
        'scoring_config': {
            'scoring_method': config.get('scoring_method', 'binary'),
            'resolve_points': config.get('resolve_points', 100)
        }
    }
    
    return question_data


def convert_msb_dataset_from_jsonl(
    input_file: str,
    output_file: str,
    config_file: Optional[str] = None,
    max_examples: Optional[int] = None
):
    """
    Convert MSB dataset from JSONL file to unified format.
    
    Args:
        input_file: Path to input JSONL file
        output_file: Path to output JSONL file
        config_file: Path to config file for defaults
        max_examples: Maximum number of examples to convert
    """
    # Load config
    config = None
    if config_file and os.path.exists(config_file):
        with open(config_file, 'r') as f:
            config_data = json.load(f)
            # Extract MSB-related config
            config = {
                # Use hardcoded template for MSB docker images
                'docker_image_template': 'mswebench/{org_formatted}_m_{repo_lower}:pr-{number}',
                'working_directory': '/testbed',  # Standard MSB working directory
                'resolve_points': config_data.get('msb', {}).get('scoring', {}).get('resolve_points', 100),
                'scoring_method': config_data.get('msb', {}).get('scoring', {}).get('scoring_method', 'binary')
            }
    
    # Read input file
    print(f"Reading from {input_file}...")
    entries = []
    with open(input_file, 'r') as f:
        for i, line in enumerate(f):
            if max_examples and i >= max_examples:
                break
            try:
                entry = json.loads(line)
                entries.append(entry)
            except json.JSONDecodeError as e:
                print(f"Warning: Skipping invalid JSON on line {i+1}: {e}")
    
    print(f"Loaded {len(entries)} entries")
    
    # Convert each entry
    questions = []
    errors = []
    
    for i, entry in enumerate(entries):
        try:
            question_data = convert_msb_entry_to_question(entry, config)
            
            # Validate with Question class
            question = Question.from_dict(question_data)
            is_valid, validation_errors = question.validate()
            
            if is_valid:
                questions.append(question_data)
            else:
                errors.append(f"Entry {i} (PR#{entry.get('number')}): Validation failed - {validation_errors}")
                
        except Exception as e:
            errors.append(f"Entry {i} (PR#{entry.get('number', 'unknown')}): Conversion failed - {e}")
    
    # Write output
    print(f"Writing {len(questions)} questions to {output_file}...")
    output_path = Path(output_file)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(output_file, 'w') as f:
        for question in questions:
            f.write(json.dumps(question) + '\n')
    
    # Report
    print(f"\n{'='*60}")
    print("Conversion Summary")
    print(f"{'='*60}")
    print(f"Input entries: {len(entries)}")
    print(f"Successfully converted: {len(questions)}")
    print(f"Errors: {len(errors)}")
    
    if errors:
        print("\nErrors:")
        for error in errors[:10]:  # Show first 10 errors
            print(f"  - {error}")
        if len(errors) > 10:
            print(f"  ... and {len(errors) - 10} more errors")
    
    print(f"\nOutput written to: {output_file}")


def main():
    """Main function"""
    parser = argparse.ArgumentParser(
        description='Convert Multi-SWE-bench dataset to AInsteinBench unified format'
    )
    
    parser.add_argument(
        '--input',
        type=str,
        required=True,
        help='Input JSONL file path'
    )
    parser.add_argument(
        '--output',
        type=str,
        required=True,
        help='Output JSONL file path'
    )
    parser.add_argument(
        '--config',
        type=str,
        help='Path to config.json file'
    )
    parser.add_argument(
        '--max-examples',
        type=int,
        help='Maximum number of examples to convert'
    )
    
    args = parser.parse_args()
    
    convert_msb_dataset_from_jsonl(
        args.input,
        args.output,
        args.config,
        args.max_examples
    )


if __name__ == '__main__':
    main()


