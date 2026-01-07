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
Analysis and plotting script for pass@n results across multiple models.
Generates individual model plots plus comparison plots.
"""



import matplotlib
matplotlib.use('Agg')  # Use non-interactive backend
import matplotlib.pyplot as plt
import numpy as np
from datasets import load_dataset
import os


def setup_plotting():
    """Setup matplotlib for nice plots"""
    plt.style.use('default')
    plt.rcParams['figure.figsize'] = (12, 8)
    plt.rcParams['font.size'] = 12
    plt.rcParams['axes.grid'] = True
    plt.rcParams['grid.alpha'] = 0.3


def load_model_datasets(model_name):
    """Load both detailed and simple datasets for a model"""
    print(f"\nLoading {model_name} datasets...")
    
    detailed_dataset = load_dataset(f"xinshuo/ET_evaluated_{model_name}_passatn_detailed", split="train")
    simple_dataset = load_dataset(f"xinshuo/ET_evaluated_{model_name}_passatn", split="train")
    
    n_trials = detailed_dataset[0]['n_trials']
    
    print(f"  Loaded {len(detailed_dataset)} examples with {n_trials} trials")
    
    return detailed_dataset, simple_dataset, n_trials


def plot_pass_at_n_curve(detailed_dataset, model_name, n_trials, output_dir="plots"):
    """Generate pass@n curve for a single model"""
    print(f"  Creating Pass@n curve for {model_name}...")
    
    n_values = list(range(1, n_trials + 1))
    pass_rates = []
    
    total_examples = len(detailed_dataset)
    
    for n in n_values:
        pass_count = sum(example[f'pass_at_{n}'] for example in detailed_dataset)
        pass_rate = pass_count / total_examples
        pass_rates.append(pass_rate)
    
    plt.figure(figsize=(10, 6))
    plt.plot(n_values, pass_rates, 'bo-', linewidth=2, markersize=8)
    plt.xlabel('Number of Attempts (n)', fontsize=14)
    plt.ylabel('Pass@n Rate', fontsize=14)
    plt.grid(True, alpha=0.3)
    
    # Auto-scale y-axis with some padding
    y_min = max(0, min(pass_rates) - 0.02)
    y_max = min(1.0, max(pass_rates) + 0.02)
    plt.ylim(y_min, y_max)
    
    # Add value annotations at key points
    key_points = [0, len(n_values)//4, len(n_values)//2, 3*len(n_values)//4, -1]
    for idx in key_points:
        n = n_values[idx]
        rate = pass_rates[idx]
        plt.annotate(f'{rate:.3f}', (n, rate), textcoords="offset points", 
                    xytext=(0,10), ha='center', fontsize=10)
    
    plt.tight_layout()
    os.makedirs(output_dir, exist_ok=True)
    plt.savefig(f'{output_dir}/{model_name}_pass_at_n_curve.png', dpi=300, bbox_inches='tight')
    plt.close()
    
    return n_values, pass_rates


def plot_pass_rate_distribution(detailed_dataset, model_name, n_trials, output_dir="plots"):
    """Generate pass rate distribution for a single model"""
    print(f"  Creating pass rate distribution for {model_name}...")
    
    total_passes = [example['total_passes'] for example in detailed_dataset]
    
    plt.figure(figsize=(10, 6))
    
    # Count examples for each number of passes
    pass_counts = {}
    for passes in range(n_trials + 1):
        pass_counts[passes] = sum(1 for tp in total_passes if tp == passes)
    
    x_values = list(range(n_trials + 1))
    y_values = [pass_counts[i] for i in x_values]
    
    # Set y-limit dynamically
    max_count = max(y_values)
    if max_count > 100:
        max_display = 30
        y_capped = [min(count, max_display) for count in y_values]
    else:
        max_display = max_count
        y_capped = y_values
    
    # Create bar plot
    plt.bar(x_values, y_capped, alpha=0.7, color='skyblue', edgecolor='black')
    
    # Add annotations for capped bars (0 and n_trials typically have most)
    for i, (x, actual_count, displayed_count) in enumerate(zip(x_values, y_values, y_capped)):
        if actual_count > max_display:
            plt.text(x, displayed_count + 0.5, f'{actual_count}\n({actual_count/len(detailed_dataset):.1%})', 
                    ha='center', va='bottom', fontsize=10, fontweight='bold',
                    bbox=dict(boxstyle="round,pad=0.2", facecolor="yellow", alpha=0.8))
    
    plt.xlabel(f'n passed out of {n_trials} trials', fontsize=14)
    plt.ylabel('# questions', fontsize=14)
    plt.grid(True, alpha=0.3)
    plt.ylim(0, max_display * 1.15)
    
    # Set x-axis ticks
    if n_trials <= 20:
        plt.xticks(x_values)
    else:
        # Show every 5th tick for large n
        plt.xticks([i for i in x_values if i % 5 == 0])
    
    plt.tight_layout()
    plt.savefig(f'{output_dir}/{model_name}_pass_rate_distribution.png', dpi=300, bbox_inches='tight')
    plt.close()
    
    return total_passes


def plot_comparison_pass_at_n(claude_data, gpt_data, claude_n, gpt_n, output_dir="plots"):
    """Generate comparison plot of pass@n curves for both models"""
    print("\n  Creating comparison Pass@n curve...")
    
    # Calculate pass rates for both models up to min(claude_n, gpt_n)
    max_n = min(claude_n, gpt_n)
    n_values = list(range(1, max_n + 1))
    
    claude_rates = []
    gpt_rates = []
    
    for n in n_values:
        claude_count = sum(example[f'pass_at_{n}'] for example in claude_data)
        claude_rate = claude_count / len(claude_data)
        claude_rates.append(claude_rate)
        
        gpt_count = sum(example[f'pass_at_{n}'] for example in gpt_data)
        gpt_rate = gpt_count / len(gpt_data)
        gpt_rates.append(gpt_rate)
    
    plt.figure(figsize=(12, 7))
    
    plt.plot(n_values, claude_rates, 'bo-', linewidth=2, markersize=8, label='Claude 4', alpha=0.8)
    plt.plot(n_values, gpt_rates, 'rs-', linewidth=2, markersize=8, label='GPT-4o', alpha=0.8)
    
    plt.xlabel('Number of Attempts (n)', fontsize=14)
    plt.ylabel('Pass@n Rate', fontsize=14)
    plt.title('Pass@n Performance Comparison: Claude 4 vs GPT-4o', fontsize=16)
    plt.grid(True, alpha=0.3)
    plt.legend(fontsize=12, loc='lower right')
    
    # Add annotations at key points
    key_indices = [0, max_n//2, max_n-1]
    for idx in key_indices:
        n = n_values[idx]
        
        # Claude annotation
        plt.annotate(f'{claude_rates[idx]:.3f}', (n, claude_rates[idx]), 
                    textcoords="offset points", xytext=(0,15), ha='center', 
                    fontsize=9, color='blue')
        
        # GPT annotation
        plt.annotate(f'{gpt_rates[idx]:.3f}', (n, gpt_rates[idx]), 
                    textcoords="offset points", xytext=(0,-20), ha='center', 
                    fontsize=9, color='red')
    
    # Add performance gap text
    gap_start = claude_rates[0] - gpt_rates[0]
    gap_end = claude_rates[-1] - gpt_rates[-1]
    
    plt.text(0.98, 0.02, f'Gap @1: {gap_start:+.1%}\nGap @{max_n}: {gap_end:+.1%}',
             transform=plt.gca().transAxes, fontsize=11, ha='right', va='bottom',
             bbox=dict(boxstyle="round,pad=0.5", facecolor="lightyellow", alpha=0.8))
    
    plt.tight_layout()
    plt.savefig(f'{output_dir}/comparison_pass_at_n.png', dpi=300, bbox_inches='tight')
    plt.close()
    
    return claude_rates, gpt_rates


def plot_comparison_distribution(claude_data, gpt_data, claude_n, gpt_n, output_dir="plots"):
    """Generate comparison of pass rate distributions"""
    print("  Creating comparison distribution plot...")
    
    # Get pass rates for both models
    claude_pass_rates = [example['pass_rate_n_trials'] for example in claude_data]
    gpt_pass_rates = [example['pass_rate_n_trials'] for example in gpt_data]
    
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 6))
    
    # Claude histogram
    ax1.hist(claude_pass_rates, bins=20, alpha=0.7, color='blue', edgecolor='black')
    ax1.set_xlabel(f'Pass Rate (out of {claude_n} trials)', fontsize=12)
    ax1.set_ylabel('Number of Questions', fontsize=12)
    ax1.set_title(f'Claude 4 Pass Rate Distribution', fontsize=14)
    ax1.grid(True, alpha=0.3)
    
    # Add statistics for Claude
    claude_mean = np.mean(claude_pass_rates)
    claude_median = np.median(claude_pass_rates)
    claude_perfect = sum(1 for r in claude_pass_rates if r == 1.0)
    claude_zero = sum(1 for r in claude_pass_rates if r == 0.0)
    
    ax1.axvline(claude_mean, color='red', linestyle='--', linewidth=2, label=f'Mean: {claude_mean:.3f}')
    ax1.legend()
    
    stats_text = f'Perfect: {claude_perfect} ({claude_perfect/len(claude_pass_rates):.1%})\n'
    stats_text += f'Zero: {claude_zero} ({claude_zero/len(claude_pass_rates):.1%})\n'
    stats_text += f'Partial: {len(claude_pass_rates)-claude_perfect-claude_zero}'
    ax1.text(0.98, 0.98, stats_text, transform=ax1.transAxes, fontsize=10,
             verticalalignment='top', horizontalalignment='right',
             bbox=dict(boxstyle='round', facecolor='lightblue', alpha=0.7))
    
    # GPT histogram
    ax2.hist(gpt_pass_rates, bins=20, alpha=0.7, color='red', edgecolor='black')
    ax2.set_xlabel(f'Pass Rate (out of {gpt_n} trials)', fontsize=12)
    ax2.set_ylabel('Number of Questions', fontsize=12)
    ax2.set_title(f'GPT-4o Pass Rate Distribution', fontsize=14)
    ax2.grid(True, alpha=0.3)
    
    # Add statistics for GPT
    gpt_mean = np.mean(gpt_pass_rates)
    gpt_median = np.median(gpt_pass_rates)
    gpt_perfect = sum(1 for r in gpt_pass_rates if r == 1.0)
    gpt_zero = sum(1 for r in gpt_pass_rates if r == 0.0)
    
    ax2.axvline(gpt_mean, color='darkred', linestyle='--', linewidth=2, label=f'Mean: {gpt_mean:.3f}')
    ax2.legend()
    
    stats_text = f'Perfect: {gpt_perfect} ({gpt_perfect/len(gpt_pass_rates):.1%})\n'
    stats_text += f'Zero: {gpt_zero} ({gpt_zero/len(gpt_pass_rates):.1%})\n'
    stats_text += f'Partial: {len(gpt_pass_rates)-gpt_perfect-gpt_zero}'
    ax2.text(0.98, 0.98, stats_text, transform=ax2.transAxes, fontsize=10,
             verticalalignment='top', horizontalalignment='right',
             bbox=dict(boxstyle='round', facecolor='lightcoral', alpha=0.7))
    
    plt.suptitle('Pass Rate Distribution Comparison: Claude 4 vs GPT-4o', fontsize=16, y=1.02)
    plt.tight_layout()
    plt.savefig(f'{output_dir}/comparison_distribution.png', dpi=300, bbox_inches='tight')
    plt.close()


def main():
    """Main analysis function"""
    print("="*80)
    print("PASS@N MULTI-MODEL ANALYSIS AND VISUALIZATION")
    print("="*80)
    
    # Setup
    setup_plotting()
    output_dir = "plots"
    os.makedirs(output_dir, exist_ok=True)
    
    # Load datasets for both models
    print("\n" + "="*80)
    print("LOADING DATASETS")
    print("="*80)
    
    claude_detailed, claude_simple, claude_n = load_model_datasets("claude4")
    gpt_detailed, gpt_simple, gpt_n = load_model_datasets("gpt4o")
    
    # Generate individual model plots
    print("\n" + "="*80)
    print("GENERATING CLAUDE 4 PLOTS")
    print("="*80)
    
    claude_n_values, claude_pass_rates = plot_pass_at_n_curve(claude_detailed, "claude4", claude_n, output_dir)
    claude_total_passes = plot_pass_rate_distribution(claude_detailed, "claude4", claude_n, output_dir)
    
    print("\n" + "="*80)
    print("GENERATING GPT-4O PLOTS")
    print("="*80)
    
    gpt_n_values, gpt_pass_rates = plot_pass_at_n_curve(gpt_detailed, "gpt4o", gpt_n, output_dir)
    gpt_total_passes = plot_pass_rate_distribution(gpt_detailed, "gpt4o", gpt_n, output_dir)
    
    # Generate comparison plots
    print("\n" + "="*80)
    print("GENERATING COMPARISON PLOTS")
    print("="*80)
    
    comparison_claude_rates, comparison_gpt_rates = plot_comparison_pass_at_n(
        claude_detailed, gpt_detailed, claude_n, gpt_n, output_dir
    )
    
    plot_comparison_distribution(
        claude_simple, gpt_simple, claude_n, gpt_n, output_dir
    )
    
    # Print summary
    print("\n" + "="*80)
    print("ANALYSIS COMPLETE")
    print("="*80)
    
    print(f"\n✓ All plots saved to '{output_dir}/' directory")
    print("\nGenerated plots:")
    print("  Individual Model Plots:")
    print("    1. claude4_pass_at_n_curve.png")
    print("    2. claude4_pass_rate_distribution.png")
    print("    3. gpt4o_pass_at_n_curve.png")
    print("    4. gpt4o_pass_rate_distribution.png")
    print("  Comparison Plots:")
    print("    5. comparison_pass_at_n.png")
    print("    6. comparison_distribution.png")
    
    print("\n" + "="*80)
    print("KEY INSIGHTS")
    print("="*80)
    
    print(f"\nClaude 4 ({len(claude_detailed)} examples, {claude_n} trials):")
    print(f"  Pass@1: {claude_pass_rates[0]:.1%}")
    print(f"  Pass@{claude_n}: {claude_pass_rates[-1]:.1%}")
    print(f"  Improvement: +{(claude_pass_rates[-1] - claude_pass_rates[0]):.1%}")
    
    claude_simple_rates = [e['pass_rate_n_trials'] for e in claude_simple]
    print(f"  Perfect examples: {sum(1 for r in claude_simple_rates if r == 1.0)} ({sum(1 for r in claude_simple_rates if r == 1.0)/len(claude_simple_rates):.1%})")
    print(f"  Zero-success: {sum(1 for r in claude_simple_rates if r == 0.0)} ({sum(1 for r in claude_simple_rates if r == 0.0)/len(claude_simple_rates):.1%})")
    
    print(f"\nGPT-4o ({len(gpt_detailed)} examples, {gpt_n} trials):")
    print(f"  Pass@1: {gpt_pass_rates[0]:.1%}")
    print(f"  Pass@{gpt_n}: {gpt_pass_rates[-1]:.1%}")
    print(f"  Improvement: +{(gpt_pass_rates[-1] - gpt_pass_rates[0]):.1%}")
    
    gpt_simple_rates = [e['pass_rate_n_trials'] for e in gpt_simple]
    print(f"  Perfect examples: {sum(1 for r in gpt_simple_rates if r == 1.0)} ({sum(1 for r in gpt_simple_rates if r == 1.0)/len(gpt_simple_rates):.1%})")
    print(f"  Zero-success: {sum(1 for r in gpt_simple_rates if r == 0.0)} ({sum(1 for r in gpt_simple_rates if r == 0.0)/len(gpt_simple_rates):.1%})")
    
    # Comparison at common n
    common_n = min(claude_n, gpt_n)
    print(f"\nComparison at n={common_n}:")
    print(f"  Claude 4 Pass@{common_n}: {claude_pass_rates[common_n-1]:.1%}")
    print(f"  GPT-4o Pass@{common_n}: {gpt_pass_rates[common_n-1]:.1%}")
    print(f"  Gap: {(claude_pass_rates[common_n-1] - gpt_pass_rates[common_n-1]):.1%} (Claude advantage)")


if __name__ == "__main__":
    main()

