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
Analysis and plotting script for pass@n results.
Creates comprehensive visualizations of the pass@n dataset performance.
"""



import matplotlib
matplotlib.use('Agg')  # Use non-interactive backend
import matplotlib.pyplot as plt
import numpy as np
from datasets import load_dataset
from collections import Counter
import os


def setup_plotting():
    """Setup matplotlib for nice plots"""
    plt.style.use('default')
    plt.rcParams['figure.figsize'] = (12, 8)
    plt.rcParams['font.size'] = 12
    plt.rcParams['axes.grid'] = True
    plt.rcParams['grid.alpha'] = 0.3
    
    # Define a nice color palette manually
    colors = ['#1f77b4', '#ff7f0e', '#2ca02c', '#d62728', '#9467bd', 
              '#8c564b', '#e377c2', '#7f7f7f', '#bcbd22', '#17becf']
    plt.rcParams['axes.prop_cycle'] = plt.cycler('color', colors)


def load_datasets():
    """Load both datasets for analysis"""
    print("Loading datasets...")
    
    detailed_dataset = load_dataset("xinshuo/ET_evaluated_claude4_passatn_detailed", split="train")
    simple_dataset = load_dataset("xinshuo/ET_evaluated_claude4_passatn", split="train")
    
    print(f"Loaded {len(detailed_dataset)} examples from detailed dataset")
    print(f"Loaded {len(simple_dataset)} examples from simple dataset")
    
    return detailed_dataset, simple_dataset


def plot_pass_at_n_curve(detailed_dataset, output_dir="plots"):
    """
    Plot 1: Pass@n rate vs n
    Shows how pass rate improves with more attempts
    """
    print("Creating Pass@n curve plot...")
    
    n_values = list(range(1, 12))  # 1 to 11
    pass_rates = []
    
    total_examples = len(detailed_dataset)
    
    for n in n_values:
        pass_count = sum(example[f'pass_at_{n}'] for example in detailed_dataset)
        pass_rate = pass_count / total_examples
        pass_rates.append(pass_rate)
    
    plt.figure(figsize=(10, 6))
    plt.plot(n_values, pass_rates, 'bo-', linewidth=2, markersize=8, label='Pass@n Rate')
    plt.xlabel('Number of Attempts (n)', fontsize=14)
    plt.ylabel('Pass@n Rate', fontsize=14)
    plt.grid(True, alpha=0.3)
    plt.ylim(0.25, 0.35)  # Focus on the relevant range
    
    # Add value annotations
    for i, (n, rate) in enumerate(zip(n_values, pass_rates)):
        plt.annotate(f'{rate:.3f}', (n, rate), textcoords="offset points", 
                    xytext=(0,10), ha='center', fontsize=10)
    
    plt.tight_layout()
    os.makedirs(output_dir, exist_ok=True)
    plt.savefig(f'{output_dir}/pass_at_n_curve.png', dpi=300, bbox_inches='tight')
    plt.close()
    
    return n_values, pass_rates


def plot_pass_rate_distribution(detailed_dataset, output_dir="plots"):
    """
    Plot 2: Distribution of total passes across all examples
    Shows how many examples achieved different numbers of perfect scores (0-11)
    """
    print("Creating pass count distribution plot...")
    
    # Get total passes for each example (0-11)
    total_passes = [example['total_passes'] for example in detailed_dataset]
    
    plt.figure(figsize=(10, 6))
    
    # Count examples for each number of passes (0-11)
    pass_counts = {}
    for passes in range(12):  # 0 to 11
        pass_counts[passes] = sum(1 for tp in total_passes if tp == passes)
    
    # Prepare data for plotting
    x_values = list(range(12))  # 0, 1, 2, ..., 11
    y_values = [pass_counts[i] for i in x_values]
    
    # Set y-limit to emphasize 1-10 range, cap large values
    max_display = 25  # Show up to 25 examples on y-axis
    y_capped = [min(count, max_display) for count in y_values]
    
    # Create bar plot
    bars = plt.bar(x_values, y_capped, alpha=0.7, color='skyblue', edgecolor='black')
    
    # Add annotations for actual values, especially for capped bars
    for i, (x, actual_count, displayed_count) in enumerate(zip(x_values, y_values, y_capped)):
        if actual_count > max_display:
            # For capped bars, show "above max" indicator
            plt.text(x, displayed_count + 0.5, f'{actual_count}\n({actual_count/len(detailed_dataset):.1%})', 
                    ha='center', va='bottom', fontsize=10, fontweight='bold',
                    bbox=dict(boxstyle="round,pad=0.2", facecolor="yellow", alpha=0.8))
    
    plt.xlabel('n passed out of 11 trials', fontsize=14)
    plt.ylabel('# questions', fontsize=14)
    plt.grid(True, alpha=0.3)
    plt.ylim(0, max_display + 2)
    
    # Set x-axis ticks to show all values 0-11
    plt.xticks(x_values)
    
    plt.tight_layout()
    plt.savefig(f'{output_dir}/pass_rate_distribution.png', dpi=300, bbox_inches='tight')
    plt.close()
    
    return total_passes


def plot_score_distribution(detailed_dataset, output_dir="plots"):
    """
    Plot 3: Distribution of all individual scores
    Shows the overall performance landscape
    """
    print("Creating score distribution plot...")
    
    all_scores = []
    for example in detailed_dataset:
        all_scores.extend(example['all_scores'])
    
    plt.figure(figsize=(10, 6))
    
    # Create histogram for scores
    bins = np.linspace(0, 100, 21)  # 20 bins from 0 to 100
    counts, bins, patches = plt.hist(all_scores, bins=bins, alpha=0.7, color='lightcoral', edgecolor='black')
    
    plt.xlabel('Score (0-100)', fontsize=14)
    plt.ylabel('Number of Evaluations', fontsize=14)
    plt.title('Distribution of Individual Evaluation Scores\n(Einstein Toolkit Code Generation)', fontsize=16)
    plt.grid(True, alpha=0.3)
    
    # Add statistics
    mean_score = np.mean(all_scores)
    perfect_scores = sum(1 for score in all_scores if score == 100.0)
    zero_scores = sum(1 for score in all_scores if score == 0.0)
    
    plt.axvline(mean_score, color='red', linestyle='--', linewidth=2, label=f'Mean: {mean_score:.1f}')
    
    plt.text(0.02, 0.95, f'Perfect scores (100): {perfect_scores:,} ({perfect_scores/len(all_scores):.1%})', 
             transform=plt.gca().transAxes, fontsize=11,
             bbox=dict(boxstyle="round,pad=0.3", facecolor="lightgreen", alpha=0.7))
    
    plt.text(0.02, 0.88, f'Zero scores: {zero_scores:,} ({zero_scores/len(all_scores):.1%})', 
             transform=plt.gca().transAxes, fontsize=11,
             bbox=dict(boxstyle="round,pad=0.3", facecolor="lightcoral", alpha=0.7))
    
    plt.text(0.02, 0.81, f'Total evaluations: {len(all_scores):,}', 
             transform=plt.gca().transAxes, fontsize=11,
             bbox=dict(boxstyle="round,pad=0.3", facecolor="lightblue", alpha=0.7))
    
    plt.legend()
    plt.tight_layout()
    plt.savefig(f'{output_dir}/score_distribution.png', dpi=300, bbox_inches='tight')
    plt.close()
    
    return all_scores


def plot_examples_by_total_passes(detailed_dataset, output_dir="plots"):
    """
    Plot 4: Number of examples by total passes
    Shows how many examples achieved different numbers of perfect scores
    """
    print("Creating examples by total passes plot...")
    
    total_passes = [example['total_passes'] for example in detailed_dataset]
    pass_counts = Counter(total_passes)
    
    passes = sorted(pass_counts.keys())
    counts = [pass_counts[p] for p in passes]
    
    plt.figure(figsize=(12, 6))
    
    bars = plt.bar(passes, counts, alpha=0.7, color='lightseagreen', edgecolor='black')
    plt.xlabel('Number of Perfect Scores (out of 11 trials)', fontsize=14)
    plt.ylabel('Number of Examples', fontsize=14)
    plt.title('Distribution of Examples by Total Perfect Scores\n(Einstein Toolkit Code Generation)', fontsize=16)
    plt.grid(True, alpha=0.3)
    
    # Add value labels on bars
    for bar, count in zip(bars, counts):
        height = bar.get_height()
        plt.text(bar.get_x() + bar.get_width()/2., height,
                f'{count}\n({count/len(detailed_dataset):.1%})',
                ha='center', va='bottom', fontsize=10)
    
    plt.xticks(passes)
    plt.tight_layout()
    plt.savefig(f'{output_dir}/examples_by_total_passes.png', dpi=300, bbox_inches='tight')
    plt.close()
    
    return pass_counts


def plot_cumulative_success_rate(detailed_dataset, output_dir="plots"):
    """
    Plot 5: Cumulative success rate showing marginal improvement
    """
    print("Creating cumulative success rate plot...")
    
    n_values = list(range(1, 12))
    cumulative_rates = []
    marginal_improvements = []
    
    total_examples = len(detailed_dataset)
    
    for n in n_values:
        pass_count = sum(example[f'pass_at_{n}'] for example in detailed_dataset)
        rate = pass_count / total_examples
        cumulative_rates.append(rate)
        
        if n == 1:
            marginal_improvements.append(rate)
        else:
            improvement = rate - cumulative_rates[n-2]
            marginal_improvements.append(improvement)
    
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 10))
    
    # Cumulative rate plot
    ax1.plot(n_values, cumulative_rates, 'bo-', linewidth=2, markersize=8)
    ax1.set_xlabel('Number of Attempts (n)', fontsize=12)
    ax1.set_ylabel('Cumulative Pass@n Rate', fontsize=12)
    ax1.set_title('Cumulative Success Rate', fontsize=14)
    ax1.grid(True, alpha=0.3)
    
    # Marginal improvement plot
    ax2.bar(n_values, marginal_improvements, alpha=0.7, color='orange', edgecolor='black')
    ax2.set_xlabel('Attempt Number', fontsize=12)
    ax2.set_ylabel('Marginal Improvement', fontsize=12)
    ax2.set_title('Marginal Improvement per Additional Attempt', fontsize=14)
    ax2.grid(True, alpha=0.3)
    
    # Add annotations
    for i, (n, improvement) in enumerate(zip(n_values, marginal_improvements)):
        if improvement > 0.001:  # Only annotate significant improvements
            ax2.text(n, improvement + 0.001, f'{improvement:.3f}', 
                    ha='center', va='bottom', fontsize=9)
    
    plt.tight_layout()
    plt.savefig(f'{output_dir}/cumulative_success_rate.png', dpi=300, bbox_inches='tight')
    plt.close()
    
    return cumulative_rates, marginal_improvements


def plot_performance_heatmap(detailed_dataset, output_dir="plots"):
    """
    Plot 6: Heatmap showing pass@n performance across different thorns
    """
    print("Creating performance heatmap...")
    
    # Group by thorn
    thorn_data = {}
    for example in detailed_dataset:
        thorn = example['thorn_name']
        if thorn not in thorn_data:
            thorn_data[thorn] = []
        thorn_data[thorn].append(example)
    
    # Filter to thorns with at least 5 examples for statistical significance
    filtered_thorns = {k: v for k, v in thorn_data.items() if len(v) >= 5}
    
    if len(filtered_thorns) == 0:
        print("No thorns with >= 5 examples found, skipping heatmap")
        return
    
    # Calculate pass rates for each thorn and n
    thorn_names = sorted(filtered_thorns.keys())[:20]  # Top 20 thorns
    n_values = list(range(1, 12))
    
    heatmap_data = []
    
    for thorn in thorn_names:
        thorn_examples = filtered_thorns[thorn]
        thorn_rates = []
        
        for n in n_values:
            pass_count = sum(example[f'pass_at_{n}'] for example in thorn_examples)
            rate = pass_count / len(thorn_examples)
            thorn_rates.append(rate)
        
        heatmap_data.append(thorn_rates)
    
    plt.figure(figsize=(12, 8))
    
    # Create heatmap
    heatmap_array = np.array(heatmap_data)
    im = plt.imshow(heatmap_array, cmap='RdYlBu_r', aspect='auto', vmin=0, vmax=1)
    
    # Set ticks and labels
    plt.yticks(range(len(thorn_names)), [name.split('/')[-1] for name in thorn_names], fontsize=10)
    plt.xticks(range(len(n_values)), [f'@{n}' for n in n_values])
    plt.xlabel('Pass@n', fontsize=14)
    plt.ylabel('Thorn (last component)', fontsize=14)
    plt.title('Pass@n Performance Heatmap by Thorn\n(Thorns with ≥5 examples)', fontsize=16)
    
    # Add colorbar
    cbar = plt.colorbar(im)
    cbar.set_label('Pass Rate', fontsize=12)
    
    # Add text annotations for values > 0.5
    for i in range(len(thorn_names)):
        for j in range(len(n_values)):
            value = heatmap_array[i, j]
            if value > 0.5:
                plt.text(j, i, f'{value:.2f}', ha='center', va='center', 
                        color='white', fontsize=8, weight='bold')
    
    plt.tight_layout()
    plt.savefig(f'{output_dir}/performance_heatmap.png', dpi=300, bbox_inches='tight')
    plt.close()
    
    return thorn_names, heatmap_data


def create_summary_dashboard(n_values, pass_rates, pass_rate_dist, output_dir="plots"):
    """
    Create a comprehensive dashboard summarizing all key metrics
    """
    print("Creating summary dashboard...")
    
    fig = plt.figure(figsize=(16, 10))
    
    # Create a 2x3 grid
    gs = fig.add_gridspec(2, 3, hspace=0.3, wspace=0.3)
    
    # Plot 1: Pass@n curve (top left)
    ax1 = fig.add_subplot(gs[0, 0])
    ax1.plot(n_values, pass_rates, 'bo-', linewidth=2, markersize=6)
    ax1.set_xlabel('Attempts (n)')
    ax1.set_ylabel('Pass@n Rate')
    ax1.set_title('Pass@n Performance')
    ax1.grid(True, alpha=0.3)
    
    # Plot 2: Pass rate distribution (top middle)
    ax2 = fig.add_subplot(gs[0, 1])
    ax2.hist(pass_rate_dist, bins=20, alpha=0.7, color='skyblue', edgecolor='black')
    ax2.set_xlabel('Pass Rate')
    ax2.set_ylabel('Count')
    ax2.set_title('Pass Rate Distribution')
    ax2.grid(True, alpha=0.3)
    
    # Plot 3: Key statistics (top right)
    ax3 = fig.add_subplot(gs[0, 2])
    ax3.axis('off')
    
    stats_text = f"""
    📊 DATASET SUMMARY
    
    Total Examples: 1,067
    Total Evaluations: 11,737
    
    🎯 PERFORMANCE METRICS
    
    Pass@1: {pass_rates[0]:.3f} ({pass_rates[0]:.1%})
    Pass@5: {pass_rates[4]:.3f} ({pass_rates[4]:.1%})
    Pass@11: {pass_rates[10]:.3f} ({pass_rates[10]:.1%})
    
    Improvement: +{pass_rates[10]-pass_rates[0]:.3f}
    
    🏆 DISTRIBUTION
    
    Perfect (100% pass): {sum(1 for r in pass_rate_dist if r == 1.0)}
    Zero (0% pass): {sum(1 for r in pass_rate_dist if r == 0.0)}
    Partial success: {sum(1 for r in pass_rate_dist if 0 < r < 1)}
    
    Mean pass rate: {np.mean(pass_rate_dist):.3f}
    """
    
    ax3.text(0.05, 0.95, stats_text, transform=ax3.transAxes, fontsize=11,
             verticalalignment='top', fontfamily='monospace',
             bbox=dict(boxstyle="round,pad=0.5", facecolor="lightgray", alpha=0.8))
    
    # Plot 4: Marginal improvements (bottom left)
    ax4 = fig.add_subplot(gs[1, 0])
    marginal = [pass_rates[0]] + [pass_rates[i] - pass_rates[i-1] for i in range(1, len(pass_rates))]
    ax4.bar(n_values, marginal, alpha=0.7, color='orange', edgecolor='black')
    ax4.set_xlabel('Attempt Number')
    ax4.set_ylabel('Marginal Improvement')
    ax4.set_title('Marginal Gains per Attempt')
    ax4.grid(True, alpha=0.3)
    
    # Plot 5: Cumulative view (bottom middle)
    ax5 = fig.add_subplot(gs[1, 1])
    ax5.fill_between(n_values, pass_rates, alpha=0.7, color='lightgreen')
    ax5.plot(n_values, pass_rates, 'g-', linewidth=2)
    ax5.set_xlabel('Attempts (n)')
    ax5.set_ylabel('Cumulative Pass Rate')
    ax5.set_title('Cumulative Success')
    ax5.grid(True, alpha=0.3)
    
    # Plot 6: Success categories (bottom right)
    ax6 = fig.add_subplot(gs[1, 2])
    categories = ['Zero\nSuccess', 'Partial\nSuccess', 'Perfect\nSuccess']
    counts = [
        sum(1 for r in pass_rate_dist if r == 0.0),
        sum(1 for r in pass_rate_dist if 0 < r < 1),
        sum(1 for r in pass_rate_dist if r == 1.0)
    ]
    colors = ['lightcoral', 'lightsalmon', 'lightgreen']
    
    wedges, texts, autotexts = ax6.pie(counts, labels=categories, colors=colors, 
                                       autopct='%1.1f%%', startangle=90)
    ax6.set_title('Success Categories')
    
    plt.suptitle('Einstein Toolkit Pass@n Analysis Dashboard', fontsize=18, fontweight='bold')
    plt.savefig(f'{output_dir}/summary_dashboard.png', dpi=300, bbox_inches='tight')
    plt.close()


def main():
    """Main analysis function"""
    print("🎯 PASS@N ANALYSIS AND VISUALIZATION")
    print("="*60)
    
    # Setup
    setup_plotting()
    output_dir = "plots"
    os.makedirs(output_dir, exist_ok=True)
    
    # Load data
    detailed_dataset, simple_dataset = load_datasets()
    
    # Generate all plots
    print("\n📊 Generating analysis plots...")
    
    n_values, pass_rates = plot_pass_at_n_curve(detailed_dataset, output_dir)
    pass_count_dist = plot_pass_rate_distribution(detailed_dataset, output_dir)
    all_scores = plot_score_distribution(detailed_dataset, output_dir)
    pass_counts = plot_examples_by_total_passes(detailed_dataset, output_dir)
    cumulative_rates, marginal_improvements = plot_cumulative_success_rate(detailed_dataset, output_dir)
    
    try:
        thorn_names, heatmap_data = plot_performance_heatmap(detailed_dataset, output_dir)
    except Exception as e:
        print(f"Skipping heatmap due to: {e}")
    
    # Create summary dashboard (convert pass counts back to rates for dashboard)
    simple_pass_rates = [example['pass_rate_n_trials'] for example in simple_dataset]
    create_summary_dashboard(n_values, pass_rates, simple_pass_rates, output_dir)
    
    print(f"\n✅ Analysis complete! All plots saved to '{output_dir}/' directory")
    print("\nGenerated plots:")
    print("  1. pass_at_n_curve.png - Pass@n rate vs number of attempts (focused y-axis)")
    print("  2. pass_rate_distribution.png - Distribution by total perfect scores (0-11)")
    print("  3. score_distribution.png - Distribution of individual scores")  
    print("  4. examples_by_total_passes.png - Examples by total perfect scores (detailed bars)")
    print("  5. cumulative_success_rate.png - Cumulative and marginal improvements")
    print("  6. performance_heatmap.png - Performance by thorn (if applicable)")
    print("  7. summary_dashboard.png - Comprehensive dashboard")
    
    # Print key insights
    print(f"\n🔍 KEY INSIGHTS:")
    print(f"  • Pass@1: {pass_rates[0]:.1%} → Pass@11: {pass_rates[10]:.1%} (+{pass_rates[10]-pass_rates[0]:.1%})")
    print(f"  • Perfect examples: {sum(1 for r in simple_pass_rates if r == 1.0)} ({sum(1 for r in simple_pass_rates if r == 1.0)/len(simple_pass_rates):.1%})")
    print(f"  • Zero-success examples: {sum(1 for r in simple_pass_rates if r == 0.0)} ({sum(1 for r in simple_pass_rates if r == 0.0)/len(simple_pass_rates):.1%})")
    print(f"  • Mean individual score: {np.mean(all_scores):.1f}/100")
    print(f"  • Perfect scores: {sum(1 for s in all_scores if s == 100.0)/len(all_scores):.1%} of evaluations")


if __name__ == "__main__":
    main()
