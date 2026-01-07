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
Collect pass@n scores from multiple evaluation runs stored in HuggingFace dataset commits.
Creates a new dataset with pass@n metrics for each example.
"""



import os
import json
from datasets import load_dataset, Dataset
from huggingface_hub import HfApi, list_repo_commits
from typing import Dict, List, Tuple
import numpy as np
from collections import defaultdict


def load_all_commits_data(dataset_name: str) -> Tuple[List[str], List[List[Dict]]]:
    """
    Load data from all commits of the evaluation dataset (excluding initial commit).
    
    Returns:
        Tuple of (commit_ids, list_of_datasets) where each dataset is a list of examples
    """
    print(f"Loading commits from dataset: {dataset_name}")
    
    # Get all commits
    commits = list_repo_commits(dataset_name, repo_type="dataset")
    print(f"Found {len(commits)} total commits")
    
    # Exclude the initial commit (last in the list, chronologically first)
    commits_to_use = commits[:-1] if len(commits) > 1 else commits
    print(f"Using {len(commits_to_use)} commits (excluding initial)")
    
    commit_ids = []
    datasets = []
    
    for i, commit in enumerate(commits_to_use):
        commit_id = commit.commit_id
        print(f"Loading commit {i+1}/{len(commits_to_use)}: {commit_id[:8]}...")
        
        try:
            dataset = load_dataset(dataset_name, split="train", revision=commit_id)
            print(f"  Loaded {len(dataset)} examples")
            
            commit_ids.append(commit_id)
            datasets.append(dataset)
            
        except Exception as e:
            print(f"  Failed to load commit {commit_id[:8]}: {e}")
            continue
    
    print(f"Successfully loaded {len(datasets)} datasets")
    return commit_ids, datasets


def organize_results_by_example(datasets: List[List[Dict]]) -> Dict[int, List[Dict]]:
    """
    Organize results by example index across all commits.
    
    Args:
        datasets: List of datasets (each is a list of examples)
    
    Returns:
        Dictionary mapping example_index -> list of results across commits
    """
    print("Organizing results by example index...")
    
    results_by_example = defaultdict(list)
    
    for commit_idx, dataset in enumerate(datasets):
        print(f"Processing commit {commit_idx + 1}/{len(datasets)}...")
        
        for example in dataset:
            example_index = example['example_index']
            
            # Extract key metrics
            result = {
                'commit_idx': commit_idx,
                'overall_score': example['overall_score'],
                'build_score': example['build_score'],
                'test_run_score': example['test_run_score'],
                'test_accuracy_score': example['test_accuracy_score'],
                'thorn_name': example['thorn_name'],
                'src_filename': example['src_filename'],
                'worker_id': example.get('worker_id', -1)
            }
            
            results_by_example[example_index].append(result)
    
    print(f"Organized results for {len(results_by_example)} examples")
    return dict(results_by_example)


def calculate_pass_at_n(results_by_example: Dict[int, List[Dict]], n_trials: int) -> List[Dict]:
    """
    Calculate pass@n scores for each example.
    Pass means overall_score == 100.
    
    Args:
        results_by_example: Dictionary mapping example_index -> list of results
        n_trials: Total number of trials (commits)
    
    Returns:
        List of dictionaries with pass@n metrics for each example
    """
    print(f"Calculating pass@n scores for n_trials = {n_trials}...")
    
    pass_at_n_results = []
    
    for example_index in sorted(results_by_example.keys()):
        results = results_by_example[example_index]
        
        # Ensure we have results for all trials
        if len(results) != n_trials:
            print(f"Warning: Example {example_index} has {len(results)} results, expected {n_trials}")
            continue
        
        # Sort results by commit order
        results.sort(key=lambda x: x['commit_idx'])
        
        # Extract overall scores
        overall_scores = [r['overall_score'] for r in results]
        
        # Calculate pass@n for n from 1 to n_trials
        pass_at_n_scores = {}
        pass_rates = {}
        
        for n in range(1, n_trials + 1):
            # Get first n scores
            first_n_scores = overall_scores[:n]
            
            # pass@n = 1 if any of the first n trials passed (score == 100)
            pass_at_n = 1 if any(score == 100 for score in first_n_scores) else 0
            pass_at_n_scores[f'pass_at_{n}'] = pass_at_n
            
            # pass_rate = number of passes / n
            n_passes = sum(1 for score in first_n_scores if score == 100)
            pass_rates[f'pass_rate_{n}'] = n_passes / n
        
        # Create result entry
        result_entry = {
            'example_index': example_index,
            'thorn_name': results[0]['thorn_name'],
            'src_filename': results[0]['src_filename'],
            'n_trials': n_trials,
            **pass_at_n_scores,
            **pass_rates,
            'all_scores': overall_scores,
            'total_passes': sum(1 for score in overall_scores if score == 100)
        }
        
        pass_at_n_results.append(result_entry)
    
    print(f"Calculated pass@n for {len(pass_at_n_results)} examples")
    return pass_at_n_results


def create_and_upload_datasets(pass_at_n_results: List[Dict], detailed_dataset_name: str, simple_dataset_name: str, n_trials: int):
    """
    Create and upload both detailed and simplified pass@n datasets to HuggingFace.
    
    Args:
        pass_at_n_results: List of pass@n results
        detailed_dataset_name: Name for the detailed dataset
        simple_dataset_name: Name for the simplified dataset
        n_trials: Total number of trials
    """
    
    # 1. Create detailed dataset (all pass@n metrics)
    print(f"Creating detailed dataset: {detailed_dataset_name}")
    detailed_dataset = Dataset.from_list(pass_at_n_results)
    
    print(f"Detailed dataset created with {len(detailed_dataset)} examples")
    print(f"Detailed dataset columns: {detailed_dataset.column_names}")
    
    # Upload detailed dataset
    print("Uploading detailed dataset to HuggingFace...")
    detailed_dataset.push_to_hub(detailed_dataset_name)
    print(f"Successfully uploaded to: https://huggingface.co/datasets/{detailed_dataset_name}")
    
    # 2. Create simplified dataset (only key metrics)
    print(f"\nCreating simplified dataset: {simple_dataset_name}")
    
    simplified_results = []
    for result in pass_at_n_results:
        # Calculate max score across all trials
        max_score = max(result['all_scores'])
        
        # Get pass@n_trials (pass@11 in our case)
        pass_at_n_trials = result[f'pass_at_{n_trials}']
        
        # Get pass rate across all n_trials
        pass_rate_n_trials = result[f'pass_rate_{n_trials}']
        
        simplified_entry = {
            'example_index': result['example_index'],
            'thorn_name': result['thorn_name'],
            'src_filename': result['src_filename'],
            'pass_at_n_trials': bool(pass_at_n_trials),  # Convert to boolean
            'max_score': float(max_score),  # Ensure float type
            'pass_rate_n_trials': float(pass_rate_n_trials),  # Ensure float type
            'n_trials': n_trials
        }
        
        simplified_results.append(simplified_entry)
    
    # Create simplified HuggingFace dataset
    simple_dataset = Dataset.from_list(simplified_results)
    
    print(f"Simplified dataset created with {len(simple_dataset)} examples")
    print(f"Simplified dataset columns: {simple_dataset.column_names}")
    
    # Upload simplified dataset
    print("Uploading simplified dataset to HuggingFace...")
    simple_dataset.push_to_hub(simple_dataset_name)
    print(f"Successfully uploaded to: https://huggingface.co/datasets/{simple_dataset_name}")
    
    return detailed_dataset, simple_dataset


def run_sanity_checks(pass_at_n_results: List[Dict], n_trials: int):
    """Run multiple sanity checks on the results."""
    print("\n" + "="*60)
    print("RUNNING SANITY CHECKS")
    print("="*60)
    
    # Check 1: All examples have correct number of trials
    print("Check 1: Verifying trial counts...")
    for result in pass_at_n_results:
        assert result['n_trials'] == n_trials, f"Example {result['example_index']} has wrong n_trials"
        assert len(result['all_scores']) == n_trials, f"Example {result['example_index']} has wrong number of scores"
    print("✓ All examples have correct trial counts")
    
    # Check 2: pass@n is monotonic (pass@n >= pass@(n-1))
    print("Check 2: Verifying pass@n monotonicity...")
    for result in pass_at_n_results:
        for n in range(2, n_trials + 1):
            pass_at_n = result[f'pass_at_{n}']
            pass_at_n_minus_1 = result[f'pass_at_{n-1}']
            assert pass_at_n >= pass_at_n_minus_1, f"Example {result['example_index']}: pass@{n} < pass@{n-1}"
    print("✓ pass@n scores are monotonic")
    
    # Check 3: pass_rate consistency
    print("Check 3: Verifying pass rates...")
    for result in pass_at_n_results:
        total_passes = result['total_passes']
        for n in range(1, n_trials + 1):
            expected_max_rate = min(total_passes, n) / n
            actual_rate = result[f'pass_rate_{n}']
            assert actual_rate <= expected_max_rate + 1e-10, f"Example {result['example_index']}: rate too high for n={n}"
    print("✓ Pass rates are consistent")
    
    # Check 4: Statistics
    print("Check 4: Computing statistics...")
    total_examples = len(pass_at_n_results)
    
    for n in [1, n_trials//2, n_trials]:
        if n <= n_trials:
            pass_at_n_counts = sum(result[f'pass_at_{n}'] for result in pass_at_n_results)
            pass_at_n_rate = pass_at_n_counts / total_examples
            print(f"  pass@{n}: {pass_at_n_counts}/{total_examples} ({pass_at_n_rate:.3f})")
    
    # Check 5: Overall score distribution
    print("Check 5: Overall score distribution...")
    all_scores = []
    for result in pass_at_n_results:
        all_scores.extend(result['all_scores'])
    
    perfect_scores = sum(1 for score in all_scores if score == 100)
    total_scores = len(all_scores)
    print(f"  Perfect scores (100): {perfect_scores}/{total_scores} ({perfect_scores/total_scores:.3f})")
    print(f"  Mean score: {np.mean(all_scores):.2f}")
    print(f"  Std score: {np.std(all_scores):.2f}")
    
    print("✓ All sanity checks passed!")


def main():
    """Main function to collect pass@n scores."""
    
    # Configuration
    source_dataset_name = "xinshuo/ET_evaluated_claude4_20251007"
    detailed_dataset_name = "xinshuo/ET_evaluated_claude4_passatn_detailed"
    simple_dataset_name = "xinshuo/ET_evaluated_claude4_passatn"
    
    print("Starting pass@n collection pipeline...")
    print(f"Source dataset: {source_dataset_name}")
    print(f"Detailed output dataset: {detailed_dataset_name}")
    print(f"Simple output dataset: {simple_dataset_name}")
    
    # Step 1: Load all commits data
    commit_ids, datasets = load_all_commits_data(source_dataset_name)
    n_trials = len(datasets)
    
    if n_trials == 0:
        print("Error: No datasets loaded. Exiting.")
        return
    
    print(f"Working with {n_trials} trials")
    
    # Step 2: Organize results by example
    results_by_example = organize_results_by_example(datasets)
    
    # Step 3: Calculate pass@n scores
    pass_at_n_results = calculate_pass_at_n(results_by_example, n_trials)
    
    # Step 4: Run sanity checks
    run_sanity_checks(pass_at_n_results, n_trials)
    
    # Step 5: Create and upload both datasets
    detailed_dataset, simple_dataset = create_and_upload_datasets(
        pass_at_n_results, detailed_dataset_name, simple_dataset_name, n_trials
    )
    
    print("\n" + "="*60)
    print("PASS@N COLLECTION COMPLETED SUCCESSFULLY!")
    print("="*60)
    print(f"Created detailed dataset: {detailed_dataset_name}")
    print(f"Created simple dataset: {simple_dataset_name}")
    print(f"Total examples: {len(pass_at_n_results)}")
    print(f"Number of trials: {n_trials}")
    
    # Print summary of simple dataset
    print(f"\nSimple dataset summary:")
    print(f"  Columns: {simple_dataset.column_names}")
    if len(simple_dataset) > 0:
        example = simple_dataset[0]
        print(f"  Sample data: pass_at_n_trials={example['pass_at_n_trials']}, max_score={example['max_score']}, pass_rate={example['pass_rate_n_trials']}")


if __name__ == "__main__":
    main()
