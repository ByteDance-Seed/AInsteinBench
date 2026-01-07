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
Convert Einstein Toolkit dataset to Multi-SWE-bench format
"""



import argparse
import json
import os
from datasets import load_dataset, Dataset
from typing import Dict, List, Any
from tqdm import tqdm


def create_fix_patch(thorn_path: str, src_filename: str, file_content: str) -> str:
    """
    Create a git diff patch for adding a new file.
    
    Args:
        thorn_path: Path like "arrangements/EinsteinEvolve/GRHydro"
        src_filename: Filename like "GRHydro_Initialize.c"
        file_content: Complete file content
    
    Returns:
        Git diff patch string
    """
    lines = file_content.splitlines()
    num_lines = len(lines)
    
    # Create proper git diff format for new file
    patch_lines = [
        f"diff --git a/{thorn_path}/src/{src_filename} b/{thorn_path}/src/{src_filename}",
        "new file mode 100644",
        "index 0000000..0000000",
        "--- /dev/null",
        f"+++ b/{thorn_path}/src/{src_filename}",
        f"@@ -0,0 +1,{num_lines} @@"
    ]
    
    # Add each line with + prefix
    for line in lines:
        patch_lines.append(f"+{line}")
    
    return '\n'.join(patch_lines)


def create_test_patch(test_paths: List[str]) -> str:
    """
    Create a git diff patch for creating all_tests.txt.
    
    Args:
        test_paths: List of full test paths (e.g., "EinsteinEvolve/GRHydro/test/tov_slowsector")
    
    Returns:
        Git diff patch string
    """
    # Extract just the test basenames for all_tests.txt
    # From "EinsteinEvolve/GRHydro/test/tov_slowsector" -> "tov_slowsector"
    test_basenames = [os.path.basename(t) for t in test_paths]
    num_tests = len(test_basenames)
    
    if num_tests == 0:
        # Create empty file if no tests
        return '\n'.join([
            "diff --git a/all_tests.txt b/all_tests.txt",
            "new file mode 100644",
            "index 0000000..0000000",
            "--- /dev/null",
            "+++ b/all_tests.txt",
            "@@ -0,0 +1,0 @@"
        ])
    
    patch_lines = [
        "diff --git a/all_tests.txt b/all_tests.txt",
        "new file mode 100644",
        "index 0000000..0000000",
        "--- /dev/null",
        "+++ b/all_tests.txt",
        f"@@ -0,0 +1,{num_tests} @@"
    ]
    
    # Add each test basename with + prefix
    for test_name in test_basenames:
        patch_lines.append(f"+{test_name}")
    
    return '\n'.join(patch_lines)


def load_thorn_test_mapping(mapping_file: str = "thorn_to_tests.txt") -> Dict[str, List[str]]:
    """
    Load mapping from thorn names to test names.
    
    Returns:
        Dict mapping thorn_name -> list of test paths
    """
    mapping = {}
    current_thorn = None
    
    if not os.path.exists(mapping_file):
        print(f"Warning: {mapping_file} not found!")
        return mapping
    
    with open(mapping_file, 'r') as f:
        for line in f:
            original_line = line
            line = line.strip()
            
            if not line or line.startswith('#'):
                continue
            
            # Line format: "ThorName: tests"
            if ':' in line and 'tests' in line:
                current_thorn = line.split(':')[0].strip()
                mapping[current_thorn] = []
            
            # Indented lines are test paths
            elif original_line.startswith('  ') and current_thorn:
                test_path = line
                if test_path and not test_path.startswith('#'):
                    mapping[current_thorn].append(test_path)
    
    print(f"Loaded test mapping for {len(mapping)} thorns")
    return mapping


def convert_example_to_msb_format(
    example: Dict[str, Any], 
    index: int,
    thorn_test_mapping: Dict[str, List[str]]
) -> Dict[str, Any]:
    """
    Convert a single Einstein Toolkit example to Multi-SWE-bench format.
    
    Args:
        example: Source dataset example
        index: PR number (unique identifier)
        thorn_test_mapping: Mapping of thorn -> full test paths
    
    Returns:
        Multi-SWE-bench formatted dict with only required keys
    """
    # Extract fields from source dataset
    thorn_name = example.get('thorn_name', '')
    src_filename = example.get('src_filename', '')
    code = example.get('src_code', '')
    
    # Skip if code is empty
    if not code or not code.strip():
        code = "// Empty file"
    
    # Get thorn path - assuming format like "EinsteinEvolve/GRHydro"
    # The full path in container will be: /opt/Cactus/arrangements/{thorn_name}/src/{src_filename}
    thorn_path = f"arrangements/{thorn_name}"
    
    # Get test paths for this thorn (full paths like "EinsteinEvolve/GRHydro/test/tov_slowsector")
    # Following ET_evaluator.py lines 625-627: available_tests = self.thorn_to_tests_mapping.get(thorn_name, [])
    test_paths = thorn_test_mapping.get(thorn_name, [])
    
    # Create patches
    fix_patch = create_fix_patch(thorn_path, src_filename, code)
    test_patch = create_test_patch(test_paths)
    
    # Create Multi-SWE-bench format entry with ONLY required keys
    # Note: p2p_tests, f2p_tests, etc. are generated by build_dataset.py after running tests
    msb_entry = {
        # Required: Repository identification
        "org": "einsteintoolkit",
        "repo": "Cactus",
        "number": index + 1,  # PR numbers start from 1
        
        # Required: PR metadata
        "state": "open",
        "title": f"Add missing {src_filename} in {thorn_name}",
        "body": f"This PR adds the missing source file {src_filename} to complete the {thorn_name} thorn implementation.",
        
        # Required: Base information
        "base": {
            "label": "einsteintoolkit:main",
            "ref": "main",
            "sha": "HEAD"  # Will be replaced with actual image name in instance implementation
        },
        
        # Required: Issues and patches
        "resolved_issues": [],
        "fix_patch": fix_patch,
        "test_patch": test_patch,
        
        # Optional: Metadata (with correct field name)
        "tag": "",
        "number_interval": "",
        "lang": "cpp"
    }
    
    return msb_entry


def main():
    """Main conversion function."""
    # Parse command-line arguments
    parser = argparse.ArgumentParser(
        description="Convert Einstein Toolkit dataset to Multi-SWE-bench format"
    )
    parser.add_argument(
        "--input_dataset",
        type=str,
        required=True,
        help="Input dataset name (e.g., xinshuo/ET_code_with_context_doc)"
    )
    parser.add_argument(
        "--output_dataset",
        type=str,
        required=True,
        help="Output dataset name (e.g., xinshuo/ET3k_msb)"
    )
    parser.add_argument(
        "--mapping_file",
        type=str,
        default="thorn_to_tests.txt",
        help="Path to thorn-to-tests mapping file"
    )
    parser.add_argument(
        "--output_file",
        type=str,
        default=None,
        help="Local output JSONL file path (default: auto-generated from output_dataset)"
    )
    args = parser.parse_args()
    
    # Generate output filename if not provided
    if args.output_file is None:
        dataset_name = args.output_dataset.split('/')[-1]
        args.output_file = f"{dataset_name}_dataset.jsonl"
    
    print("="*70)
    print("Einstein Toolkit to Multi-SWE-bench Converter")
    print("="*70)
    print(f"Input:  {args.input_dataset}")
    print(f"Output: {args.output_dataset}")
    print("="*70)
    
    # Load thorn-to-tests mapping
    print("\n[Step 1] Loading thorn-to-tests mapping...")
    thorn_test_mapping = load_thorn_test_mapping(args.mapping_file)
    
    # Load source dataset
    print(f"\n[Step 2] Loading source dataset: {args.input_dataset}...")
    try:
        source_dataset = load_dataset(args.input_dataset, split="train")
        print(f"Loaded {len(source_dataset)} examples")
    except Exception as e:
        print(f"Error loading source dataset: {e}")
        return
    
    # Convert all examples
    print("\n[Step 3] Converting to Multi-SWE-bench format...")
    msb_entries = []
    
    for idx, example in enumerate(tqdm(source_dataset, desc="Converting")):
        try:
            msb_entry = convert_example_to_msb_format(example, idx, thorn_test_mapping)
            msb_entries.append(msb_entry)
        except Exception as e:
            print(f"\nError converting example {idx}: {e}")
            print(f"Example data: {example.get('thorn_name', 'N/A')} / {example.get('src_filename', 'N/A')}")
            continue
    
    print(f"\nSuccessfully converted {len(msb_entries)} examples")
    
    # Save locally first
    print("\n[Step 4] Saving locally as JSONL...")
    with open(args.output_file, 'w') as f:
        for entry in msb_entries:
            f.write(json.dumps(entry, ensure_ascii=False) + '\n')
    print(f"Saved to: {args.output_file}")
    
    # Create HuggingFace dataset
    print("\n[Step 5] Creating HuggingFace dataset...")
    msb_dataset = Dataset.from_list(msb_entries)
    
    # Print sample
    print("\n[Step 6] Sample entry:")
    print("-"*70)
    # Find first example with non-empty code
    sample = msb_entries[0]
    for entry in msb_entries[:10]:
        if '"// Empty file"' not in entry['fix_patch']:
            sample = entry
            break
    
    print(f"Org/Repo: {sample['org']}/{sample['repo']}")
    print(f"Number: {sample['number']}")
    print(f"Title: {sample['title']}")
    print(f"Language: {sample['lang']}")
    print(f"Base SHA: {sample['base']['sha']}")
    print(f"\nFix patch preview (first 400 chars):")
    print(sample['fix_patch'][:400] + "...")
    print(f"\nTest patch preview (first 300 chars):")
    print(sample['test_patch'][:300] + ("..." if len(sample['test_patch']) > 300 else ""))
    print("-"*70)
    
    # Push to HuggingFace Hub
    print(f"\n[Step 7] Pushing to HuggingFace Hub: {args.output_dataset}...")
    try:
        msb_dataset.push_to_hub(
            args.output_dataset,
            private=False,
            commit_message=f"Convert Einstein Toolkit dataset to Multi-SWE-bench format from {args.input_dataset}"
        )
        print("✓ Successfully pushed to HuggingFace Hub!")
        print(f"Dataset URL: https://huggingface.co/datasets/{args.output_dataset}")
    except Exception as e:
        print(f"Error pushing to Hub: {e}")
        print("Dataset saved locally. You can manually upload it later.")
    
    # Print statistics
    print("\n" + "="*70)
    print("Conversion Statistics")
    print("="*70)
    print(f"Total examples: {len(msb_entries)}")
    
    # Count thorns
    thorns = set(entry['title'].split(' in ')[-1] for entry in msb_entries if ' in ' in entry['title'])
    print(f"Unique thorns: {len(thorns)}")
    
    # Count examples with tests (by checking if test_patch has content)
    with_tests = sum(1 for entry in msb_entries 
                     if '@@ -0,0 +1,0 @@' not in entry['test_patch'])
    print(f"Examples with tests: {with_tests}")
    print(f"Examples without tests: {len(msb_entries) - with_tests}")
    
    print("\n✓ Conversion complete!")
    print("="*70)


if __name__ == "__main__":
    main()

