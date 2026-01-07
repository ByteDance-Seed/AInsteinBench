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
Collect pass@n results for multiple models (Claude4 and GPT4o).
Handles varying example counts across commits by finding common examples.
"""



import os
import time
from typing import List, Dict, Set, Tuple
from collections import defaultdict
from datasets import Dataset, load_dataset
from huggingface_hub import list_repo_commits, HfApi
import numpy as np


class PassAtNCollector:
    """Collects and processes pass@n data for a model"""
    
    def __init__(self, dataset_name: str, model_name: str):
        self.dataset_name = dataset_name
        self.model_name = model_name
        self.api = HfApi()
        
    def load_all_commits_data(self) -> Tuple[List[Dict], Set[int]]:
        """
        Load evaluation results from all commits.
        Returns: (all_data, common_example_indices)
        """
        print(f"\n{'='*80}")
        print(f"Loading data for {self.model_name}")
        print(f"Dataset: {self.dataset_name}")
        print(f"{'='*80}")
        
        commits = list(list_repo_commits(self.dataset_name, repo_type="dataset"))
        print(f"Total commits found: {len(commits)}")
        
        # Skip initial commit (empty or initialization), load from second-to-last backwards
        commits_to_process = commits[:-1]  # Exclude the very last (first chronologically)
        commits_to_process = list(reversed(commits_to_process))  # Process in chronological order
        
        print(f"Processing {len(commits_to_process)} commits with data...")
        
        all_data = []
        example_indices_per_commit = []
        
        for i, commit in enumerate(commits_to_process):
            try:
                dataset = load_dataset(self.dataset_name, split="train", revision=commit.commit_id)
                commit_data = {
                    'commit_id': commit.commit_id,
                    'commit_date': commit.created_at,
                    'data': dataset
                }
                all_data.append(commit_data)
                
                # Track example indices for this commit
                indices = set(dataset['example_index'])
                example_indices_per_commit.append(indices)
                
                print(f"  Commit {i+1:2d}/{len(commits_to_process)}: {len(dataset)} examples (date: {commit.created_at})")
                
            except Exception as e:
                print(f"  Commit {i+1:2d}: ERROR - {str(e)[:100]}")
                continue
        
        # Find common example indices across all commits
        if example_indices_per_commit:
            common_indices = set.intersection(*example_indices_per_commit)
            print(f"\n✓ Loaded {len(all_data)} commits successfully")
            print(f"✓ Common examples across all commits: {len(common_indices)}")
            
            # Show some statistics
            all_indices_counts = [len(indices) for indices in example_indices_per_commit]
            print(f"  Example count range: {min(all_indices_counts)} - {max(all_indices_counts)}")
            print(f"  Examples excluded: {max(all_indices_counts) - len(common_indices)}")
        else:
            common_indices = set()
            print("✗ No valid commits loaded")
        
        return all_data, common_indices
    
    def organize_results_by_example(self, all_data: List[Dict], common_indices: Set[int]) -> Dict[int, List[Dict]]:
        """
        Organize results by example index, filtering to common indices only.
        """
        print(f"\nOrganizing results by example (filtering to {len(common_indices)} common examples)...")
        
        results_by_example = defaultdict(list)
        
        for commit_data in all_data:
            dataset = commit_data['data']
            for example in dataset:
                example_idx = example['example_index']
                
                # Only include examples that exist in ALL commits
                if example_idx in common_indices:
                    results_by_example[example_idx].append({
                        'commit_id': commit_data['commit_id'],
                        'commit_date': commit_data['commit_date'],
                        'overall_score': example['overall_score'],
                        'thorn_name': example['thorn_name'],
                        'src_filename': example['src_filename']
                    })
        
        print(f"✓ Organized {len(results_by_example)} examples")
        
        # Verify all examples have the correct number of trials
        n_trials = len(all_data)
        for example_idx, trials in results_by_example.items():
            if len(trials) != n_trials:
                print(f"⚠ WARNING: Example {example_idx} has {len(trials)} trials, expected {n_trials}")
        
        return results_by_example
    
    def calculate_pass_at_n(self, results_by_example: Dict[int, List[Dict]], n_trials: int) -> List[Dict]:
        """
        Calculate pass@n scores for all examples.
        """
        print(f"\nCalculating pass@n scores (n_trials={n_trials})...")
        
        pass_at_n_results = []
        
        for example_idx in sorted(results_by_example.keys()):
            trials = results_by_example[example_idx]
            
            # Sort by commit date to ensure chronological order
            trials = sorted(trials, key=lambda x: x['commit_date'])
            
            # Verify we have the expected number of trials
            if len(trials) != n_trials:
                print(f"⚠ Skipping example {example_idx}: has {len(trials)} trials, expected {n_trials}")
                continue
            
            # Extract scores
            scores = [trial['overall_score'] for trial in trials]
            
            # Calculate pass@n for each n
            pass_at_n = {}
            pass_rate_at_n = {}
            
            for n in range(1, n_trials + 1):
                # pass@n = 1 if any of the first n trials achieved perfect score (100)
                first_n_scores = scores[:n]
                passed = any(score == 100 for score in first_n_scores)
                pass_at_n[f'pass_at_{n}'] = passed
                
                # Calculate pass rate (how many perfect scores / n)
                num_perfect = sum(1 for score in first_n_scores if score == 100)
                pass_rate_at_n[f'pass_rate_at_{n}'] = num_perfect / n
            
            # Calculate overall statistics
            total_passes = sum(1 for score in scores if score == 100)
            pass_rate_n_trials = total_passes / n_trials
            
            result = {
                'example_index': example_idx,
                'thorn_name': trials[0]['thorn_name'],
                'src_filename': trials[0]['src_filename'],
                'all_scores': scores,
                'total_passes': total_passes,
                'pass_rate_n_trials': pass_rate_n_trials,
                'n_trials': n_trials,
                **pass_at_n,
                **pass_rate_at_n
            }
            
            pass_at_n_results.append(result)
        
        print(f"✓ Calculated pass@n for {len(pass_at_n_results)} examples")
        
        return pass_at_n_results
    
    def run_sanity_checks(self, pass_at_n_results: List[Dict], n_trials: int):
        """Run comprehensive sanity checks"""
        print(f"\n{'='*80}")
        print("RUNNING SANITY CHECKS")
        print(f"{'='*80}")
        
        checks_passed = 0
        checks_total = 0
        
        # Check 1: All examples have n_trials trials
        checks_total += 1
        if all(len(r['all_scores']) == n_trials for r in pass_at_n_results):
            print("✓ Check 1: All examples have correct number of trials")
            checks_passed += 1
        else:
            print("✗ Check 1: Some examples have incorrect number of trials")
        
        # Check 2: pass@n is monotonically non-decreasing
        checks_total += 1
        monotonic = True
        for result in pass_at_n_results:
            for n in range(1, n_trials):
                if result[f'pass_at_{n+1}'] < result[f'pass_at_{n}']:
                    monotonic = False
                    break
            if not monotonic:
                break
        
        if monotonic:
            print("✓ Check 2: pass@n is monotonically non-decreasing for all examples")
            checks_passed += 1
        else:
            print("✗ Check 2: pass@n violates monotonicity")
        
        # Check 3: total_passes equals sum of perfect scores
        checks_total += 1
        total_passes_correct = all(
            r['total_passes'] == sum(1 for s in r['all_scores'] if s == 100)
            for r in pass_at_n_results
        )
        if total_passes_correct:
            print("✓ Check 3: total_passes matches count of perfect scores")
            checks_passed += 1
        else:
            print("✗ Check 3: total_passes mismatch")
        
        # Check 4: pass_rate_n_trials is correct
        checks_total += 1
        pass_rate_correct = all(
            abs(r['pass_rate_n_trials'] - r['total_passes'] / n_trials) < 0.0001
            for r in pass_at_n_results
        )
        if pass_rate_correct:
            print("✓ Check 4: pass_rate_n_trials is correctly calculated")
            checks_passed += 1
        else:
            print("✗ Check 4: pass_rate_n_trials calculation error")
        
        # Check 5: pass@n_trials equals 1 if total_passes > 0
        checks_total += 1
        pass_at_max_correct = all(
            (r['total_passes'] > 0) == r[f'pass_at_{n_trials}']
            for r in pass_at_n_results
        )
        if pass_at_max_correct:
            print("✓ Check 5: pass@n_trials matches total_passes > 0")
            checks_passed += 1
        else:
            print("✗ Check 5: pass@n_trials inconsistency")
        
        # Check 6: Scores are in valid range [0, 100]
        checks_total += 1
        scores_valid = all(
            all(0 <= score <= 100 for score in r['all_scores'])
            for r in pass_at_n_results
        )
        if scores_valid:
            print("✓ Check 6: All scores in valid range [0, 100]")
            checks_passed += 1
        else:
            print("✗ Check 6: Some scores out of range")
        
        # Check 7: Example indices are unique
        checks_total += 1
        indices = [r['example_index'] for r in pass_at_n_results]
        if len(indices) == len(set(indices)):
            print("✓ Check 7: All example indices are unique")
            checks_passed += 1
        else:
            print("✗ Check 7: Duplicate example indices found")
        
        # Check 8: pass@1 equals 1 if first score is 100
        checks_total += 1
        pass_at_1_correct = all(
            r['pass_at_1'] == (r['all_scores'][0] == 100)
            for r in pass_at_n_results
        )
        if pass_at_1_correct:
            print("✓ Check 8: pass@1 correctly reflects first trial")
            checks_passed += 1
        else:
            print("✗ Check 8: pass@1 logic error")
        
        print(f"\n{'='*80}")
        print(f"SANITY CHECKS: {checks_passed}/{checks_total} PASSED")
        print(f"{'='*80}")
        
        return checks_passed == checks_total


def create_and_upload_datasets(model_name: str, pass_at_n_results: List[Dict], n_trials: int):
    """Create detailed and simple datasets and upload to HuggingFace"""
    
    print(f"\n{'='*80}")
    print(f"Creating datasets for {model_name}")
    print(f"{'='*80}")
    
    # Create detailed dataset
    detailed_dataset = Dataset.from_list(pass_at_n_results)
    
    # Create simple dataset
    simplified_results = []
    for result in pass_at_n_results:
        max_score = max(result['all_scores'])
        pass_at_n_trials = result[f'pass_at_{n_trials}']
        pass_rate_n_trials = result['pass_rate_n_trials']
        
        simplified_entry = {
            'example_index': result['example_index'],
            'thorn_name': result['thorn_name'],
            'src_filename': result['src_filename'],
            'pass_at_n_trials': bool(pass_at_n_trials),
            'max_score': float(max_score),
            'pass_rate_n_trials': float(pass_rate_n_trials),
            'n_trials': n_trials
        }
        simplified_results.append(simplified_entry)
    
    simple_dataset = Dataset.from_list(simplified_results)
    
    # Upload to HuggingFace
    detailed_name = f"xinshuo/ET_evaluated_{model_name}_passatn_detailed"
    simple_name = f"xinshuo/ET_evaluated_{model_name}_passatn"
    
    print(f"\nUploading detailed dataset to {detailed_name}...")
    detailed_dataset.push_to_hub(detailed_name)
    print(f"✓ Detailed dataset uploaded")
    
    print(f"\nUploading simple dataset to {simple_name}...")
    simple_dataset.push_to_hub(simple_name)
    print(f"✓ Simple dataset uploaded")
    
    return detailed_dataset, simple_dataset


def main():
    """Main execution function"""
    
    print("\n" + "="*80)
    print("PASS@N COLLECTION FOR MULTIPLE MODELS")
    print("="*80)
    
    # Process Claude 4
    print("\n" + "#"*80)
    print("# PROCESSING CLAUDE 4")
    print("#"*80)
    
    claude_collector = PassAtNCollector(
        dataset_name="xinshuo/ET_evaluated_claude4_20251007",
        model_name="claude4"
    )
    
    claude_data, claude_common_indices = claude_collector.load_all_commits_data()
    claude_results_by_example = claude_collector.organize_results_by_example(claude_data, claude_common_indices)
    claude_n_trials = len(claude_data)
    claude_pass_at_n = claude_collector.calculate_pass_at_n(claude_results_by_example, claude_n_trials)
    claude_checks_passed = claude_collector.run_sanity_checks(claude_pass_at_n, claude_n_trials)
    
    if claude_checks_passed:
        claude_detailed, claude_simple = create_and_upload_datasets("claude4", claude_pass_at_n, claude_n_trials)
        print(f"\n✓ Claude 4 processing complete: {len(claude_pass_at_n)} examples, {claude_n_trials} trials")
    else:
        print("\n✗ Claude 4 sanity checks failed, skipping upload")
        return
    
    # Process GPT-4o
    print("\n" + "#"*80)
    print("# PROCESSING GPT-4O")
    print("#"*80)
    
    gpt_collector = PassAtNCollector(
        dataset_name="xinshuo/ET_evaluated_GPT4o_20251008",
        model_name="gpt4o"
    )
    
    gpt_data, gpt_common_indices = gpt_collector.load_all_commits_data()
    gpt_results_by_example = gpt_collector.organize_results_by_example(gpt_data, gpt_common_indices)
    gpt_n_trials = len(gpt_data)
    gpt_pass_at_n = gpt_collector.calculate_pass_at_n(gpt_results_by_example, gpt_n_trials)
    gpt_checks_passed = gpt_collector.run_sanity_checks(gpt_pass_at_n, gpt_n_trials)
    
    if gpt_checks_passed:
        gpt_detailed, gpt_simple = create_and_upload_datasets("gpt4o", gpt_pass_at_n, gpt_n_trials)
        print(f"\n✓ GPT-4o processing complete: {len(gpt_pass_at_n)} examples, {gpt_n_trials} trials")
    else:
        print("\n✗ GPT-4o sanity checks failed, skipping upload")
        return
    
    # Summary
    print("\n" + "="*80)
    print("FINAL SUMMARY")
    print("="*80)
    print(f"\nClaude 4:")
    print(f"  Examples: {len(claude_pass_at_n)}")
    print(f"  Trials: {claude_n_trials}")
    print(f"  Pass@1: {sum(r['pass_at_1'] for r in claude_pass_at_n)/len(claude_pass_at_n):.1%}")
    print(f"  Pass@{claude_n_trials}: {sum(r[f'pass_at_{claude_n_trials}'] for r in claude_pass_at_n)/len(claude_pass_at_n):.1%}")
    
    print(f"\nGPT-4o:")
    print(f"  Examples: {len(gpt_pass_at_n)}")
    print(f"  Trials: {gpt_n_trials}")
    print(f"  Pass@1: {sum(r['pass_at_1'] for r in gpt_pass_at_n)/len(gpt_pass_at_n):.1%}")
    print(f"  Pass@{gpt_n_trials}: {sum(r[f'pass_at_{gpt_n_trials}'] for r in gpt_pass_at_n)/len(gpt_pass_at_n):.1%}")
    
    print("\n✓ ALL PROCESSING COMPLETE!")


if __name__ == "__main__":
    main()

