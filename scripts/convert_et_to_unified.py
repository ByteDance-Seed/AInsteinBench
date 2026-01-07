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
Convert Einstein Toolkit dataset to AInsteinBench unified format

This script converts ET dataset entries (from HuggingFace or local files)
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


def load_thorn_to_tests_mapping(mapping_file: str) -> Dict[str, List[str]]:
    """
    Load thorn-to-tests mapping from file.
    
    Args:
        mapping_file: Path to thorn_to_tests.txt file
        
    Returns:
        Dictionary mapping thorn names to list of test paths
    """
    mapping = {}
    current_thorn = None
    
    if not os.path.exists(mapping_file):
        print(f"Warning: {mapping_file} not found. Tests will be empty.")
        return mapping
    
    with open(mapping_file, 'r') as f:
        for line in f:
            original_line = line
            line = line.strip()
            
            if not line or line.startswith('#'):
                continue
            
            if ':' in line and 'tests' in line:
                current_thorn = line.split(':')[0].strip()
                mapping[current_thorn] = []
            
            elif original_line.startswith('  ') and current_thorn:
                test_path = line
                if test_path and not test_path.startswith('#'):
                    mapping[current_thorn].append(test_path)
    
    return mapping


def convert_et_entry_to_question(
    entry: Dict[str, Any],
    thorn_to_tests: Optional[Dict[str, List[str]]] = None,
    config: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Convert a single ET dataset entry to unified question format.
    
    Args:
        entry: ET dataset entry with fields like thorn_name, src_filename, etc.
        thorn_to_tests: Mapping from thorn names to test paths
        config: Optional configuration for defaults
        
    Returns:
        Dictionary in unified question format
    """
    thorn_name = entry.get('thorn_name', '')
    src_filename = entry.get('src_filename', '')
    
    # Create question ID
    # Convert thorn_name "EinsteinAnalysis/ADMConstraints" to "EinsteinAnalysis_ADMConstraints"
    thorn_id = thorn_name.replace('/', '_')
    src_id = src_filename.replace('/', '_').replace('.', '_')
    question_id = f"ET_{thorn_id}_{src_id}"
    
    # Get test names for this thorn
    test_names = []
    if thorn_to_tests and thorn_name in thorn_to_tests:
        test_names = thorn_to_tests[thorn_name]
    
    # Get configuration defaults
    if config is None:
        config = {
            'docker_image': 'rynge/einsteintoolkit',
            'working_directory': '/opt/Cactus',
            'build_points': 40,
            'test_run_points': 10,
            'test_accuracy_points': 50,
            'rtol': 1e-6,
            'atol': 1e-12,
            'benchmark_base': 'Cactus/arrangements'
        }
    
    # Create description
    description = f"Implement {src_filename} for {thorn_name} thorn"
    
    # Build unified question
    question_data = {
        'question_id': question_id,
        'question_type': 'einstein_toolkit',
        'description': description,
        'content': {
            'thorn_name': thorn_name,
            'src_filename': src_filename,
            'interface': entry.get('interface', ''),
            'schedule': entry.get('schedule', ''),
            'param': entry.get('param', ''),
            'configuration': entry.get('configuration', ''),
            'context': entry.get('context', ''),
            'combined_doc_context': entry.get('combined_doc_context', '')
        },
        'environment': {
            'env_type': 'docker',
            'docker_image': config.get('docker_image', 'rynge/einsteintoolkit'),
            'working_directory': config.get('working_directory', '/opt/Cactus'),
            'setup_commands': [
                'cp ThornList /opt/Cactus/configs/sim/ThornList',
                'chmod +x run_all_tests.sh',
                'mkdir -p /opt/Cactus/log_files'
            ]
        },
        'answer': {
            'src_code': entry.get('src_code', '')
        },
        'test': {
            'test_names': test_names,
            'benchmark_base': config.get('benchmark_base', 'Cactus/arrangements'),
            'comparison_method': 'numerical_tolerance'
        },
        'scoring_config': {
            'build_points': config.get('build_points', 40),
            'test_run_points': config.get('test_run_points', 10),
            'test_accuracy_points': config.get('test_accuracy_points', 50),
            'tolerances': {
                'rtol': config.get('rtol', 1e-6),
                'atol': config.get('atol', 1e-12)
            }
        }
    }
    
    return question_data


def convert_et_dataset_from_jsonl(
    input_file: str,
    output_file: str,
    thorn_to_tests_file: Optional[str] = None,
    config_file: Optional[str] = None,
    max_examples: Optional[int] = None
):
    """
    Convert ET dataset from JSONL file to unified format.
    
    Args:
        input_file: Path to input JSONL file
        output_file: Path to output JSONL file
        thorn_to_tests_file: Path to thorn_to_tests.txt mapping
        config_file: Path to config file for defaults
        max_examples: Maximum number of examples to convert
    """
    # Load thorn to tests mapping
    thorn_to_tests = {}
    if thorn_to_tests_file:
        thorn_to_tests = load_thorn_to_tests_mapping(thorn_to_tests_file)
        print(f"Loaded test mapping for {len(thorn_to_tests)} thorns")
    
    # Load config
    config = None
    if config_file and os.path.exists(config_file):
        with open(config_file, 'r') as f:
            config_data = json.load(f)
            # Extract ET-related config
            config = {
                'docker_image': config_data.get('et', {}).get('docker', {}).get('image_name', 'rynge/einsteintoolkit'),
                'working_directory': config_data.get('et', {}).get('docker', {}).get('working_directory', '/opt/Cactus'),
                'build_points': config_data.get('et', {}).get('scoring', {}).get('build_points', 40),
                'test_run_points': config_data.get('et', {}).get('scoring', {}).get('test_run_points', 10),
                'test_accuracy_points': config_data.get('et', {}).get('scoring', {}).get('test_accuracy_points', 50),
                'rtol': config_data.get('et', {}).get('tolerances', {}).get('rtol', 1e-6),
                'atol': config_data.get('et', {}).get('tolerances', {}).get('atol', 1e-12),
                'benchmark_base': config_data.get('et', {}).get('paths', {}).get('benchmark_base', 'Cactus/arrangements')
            }
    
    # Read input file
    print(f"Reading from {input_file}...")
    entries = []
    with open(input_file, 'r') as f:
        for i, line in enumerate(f):
            if max_examples and i >= max_examples:
                break
            entry = json.loads(line)
            entries.append(entry)
    
    print(f"Loaded {len(entries)} entries")
    
    # Convert each entry
    questions = []
    errors = []
    
    for i, entry in enumerate(entries):
        try:
            question_data = convert_et_entry_to_question(entry, thorn_to_tests, config)
            
            # Validate with Question class
            question = Question.from_dict(question_data)
            is_valid, validation_errors = question.validate()
            
            if is_valid:
                questions.append(question_data)
            else:
                errors.append(f"Entry {i}: Validation failed - {validation_errors}")
                
        except Exception as e:
            errors.append(f"Entry {i}: Conversion failed - {e}")
    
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


def convert_et_dataset_from_huggingface(
    dataset_name: str,
    split: str,
    output_file: str,
    thorn_to_tests_file: Optional[str] = None,
    config_file: Optional[str] = None,
    max_examples: Optional[int] = None
):
    """
    Convert ET dataset from HuggingFace to unified format.
    
    Args:
        dataset_name: HuggingFace dataset name
        split: Dataset split (train, test, etc.)
        output_file: Path to output JSONL file
        thorn_to_tests_file: Path to thorn_to_tests.txt mapping
        config_file: Path to config file for defaults
        max_examples: Maximum number of examples to convert
    """
    try:
        from datasets import load_dataset
    except ImportError:
        print("Error: 'datasets' package not found. Please install it:")
        print("  pip install datasets")
        sys.exit(1)
    
    print(f"Loading dataset {dataset_name} (split: {split})...")
    dataset = load_dataset(dataset_name, split=split)
    
    if max_examples:
        dataset = dataset.select(range(min(max_examples, len(dataset))))
    
    print(f"Loaded {len(dataset)} entries")
    
    # Convert to list of dicts
    entries = [dict(entry) for entry in dataset]
    
    # Create temporary JSONL file
    import tempfile
    with tempfile.NamedTemporaryFile(mode='w', suffix='.jsonl', delete=False) as tmp_file:
        tmp_path = tmp_file.name
        for entry in entries:
            tmp_file.write(json.dumps(entry) + '\n')
    
    try:
        # Use existing JSONL converter
        convert_et_dataset_from_jsonl(
            tmp_path,
            output_file,
            thorn_to_tests_file,
            config_file,
            max_examples
        )
    finally:
        # Clean up temp file
        os.unlink(tmp_path)


def main():
    """Main function"""
    parser = argparse.ArgumentParser(
        description='Convert Einstein Toolkit dataset to AInsteinBench unified format'
    )
    
    parser.add_argument(
        '--input',
        type=str,
        help='Input JSONL file path (for local dataset)'
    )
    parser.add_argument(
        '--dataset',
        type=str,
        default='xinshuo/ET_code_with_context_doc',
        help='HuggingFace dataset name (default: xinshuo/ET_code_with_context_doc)'
    )
    parser.add_argument(
        '--split',
        type=str,
        default='train',
        help='Dataset split (default: train)'
    )
    parser.add_argument(
        '--output',
        type=str,
        required=True,
        help='Output JSONL file path'
    )
    parser.add_argument(
        '--thorn-to-tests',
        type=str,
        help='Path to thorn_to_tests.txt mapping file'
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
    parser.add_argument(
        '--source',
        type=str,
        choices=['huggingface', 'local'],
        default='huggingface',
        help='Data source (default: huggingface)'
    )
    
    args = parser.parse_args()
    
    if args.source == 'local':
        if not args.input:
            print("Error: --input required for local source")
            sys.exit(1)
        
        convert_et_dataset_from_jsonl(
            args.input,
            args.output,
            args.thorn_to_tests,
            args.config,
            args.max_examples
        )
    else:
        convert_et_dataset_from_huggingface(
            args.dataset,
            args.split,
            args.output,
            args.thorn_to_tests,
            args.config,
            args.max_examples
        )


if __name__ == '__main__':
    main()


