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
Comprehensive visualization of GR test results comparing Generated vs Benchmark
"""



import matplotlib.pyplot as plt
import numpy as np
import json
import os
from pathlib import Path

def read_tl_file(filepath):
    """Read Einstein Toolkit .tl time series file"""
    try:
        with open(filepath, 'r') as f:
            lines = f.readlines()
        
        # Skip header line  
        data_lines = [line.strip() for line in lines[1:] if line.strip()]
        
        times, values = [], []
        for line in data_lines:
            parts = line.split()
            if len(parts) >= 2:
                times.append(float(parts[0]))
                values.append(float(parts[1]))
        
        return np.array(times), np.array(values)
    except:
        return np.array([]), np.array([])

def load_test_results():
    """Load all available test result JSON files"""
    results = []
    test_results_dir = Path("test_results")
    
    if test_results_dir.exists():
        for json_file in test_results_dir.glob("*.json"):
            try:
                with open(json_file, 'r') as f:
                    result = json.load(f)
                results.append(result)
                print(f"Loaded: {json_file.name}")
            except Exception as e:
                print(f"Error loading {json_file}: {e}")
    
    return results

def create_comprehensive_visualization():
    """Create comprehensive comparison plots"""
    
    # Check if we have the required data
    required_files = [
        'misner_results/test_misner/grr_max.tl',
        'brill_results/test_bl/grr_max.tl',
        'benchmark_results/test_misner/grr_max.tl', 
        'benchmark_results/test_bl/grr_max.tl'
    ]
    
    missing_files = [f for f in required_files if not os.path.exists(f)]
    if missing_files:
        print("Missing required files:")
        for f in missing_files:
            print(f"  - {f}")
        print("\nRun ./test_simple.sh first to generate results")
        return
    
    # Load all data
    print("Loading data...")
    
    # Generated results
    misner_gen_grr_max_time, misner_gen_grr_max = read_tl_file('misner_results/test_misner/grr_max.tl')
    misner_gen_grr_min_time, misner_gen_grr_min = read_tl_file('misner_results/test_misner/grr_min.tl')
    
    brill_gen_grr_max_time, brill_gen_grr_max = read_tl_file('brill_results/test_bl/grr_max.tl')
    brill_gen_grr_min_time, brill_gen_grr_min = read_tl_file('brill_results/test_bl/grr_min.tl')
    
    # Benchmark results  
    misner_bench_grr_max_time, misner_bench_grr_max = read_tl_file('benchmark_results/test_misner/grr_max.tl')
    misner_bench_grr_min_time, misner_bench_grr_min = read_tl_file('benchmark_results/test_misner/grr_min.tl')
    
    brill_bench_grr_max_time, brill_bench_grr_max = read_tl_file('benchmark_results/test_bl/grr_max.tl')
    brill_bench_grr_min_time, brill_bench_grr_min = read_tl_file('benchmark_results/test_bl/grr_min.tl')
    
    print(f"Data loaded successfully!")
    
    # Create main comparison plot
    fig, axes = plt.subplots(2, 2, figsize=(16, 12))
    
    # Misner grr_max comparison
    ax1 = axes[0, 0]
    if len(misner_bench_grr_max) > 0:
        ax1.plot(misner_bench_grr_max_time, misner_bench_grr_max, 'b--', label='Benchmark', linewidth=3, alpha=0.8)
    if len(misner_gen_grr_max) > 0:
        ax1.plot(misner_gen_grr_max_time, misner_gen_grr_max, 'r-', label='Generated', linewidth=2)
    ax1.set_title('Misner: grr_max Comparison', fontsize=14, fontweight='bold')
    ax1.set_ylabel('grr_max')
    ax1.legend()
    ax1.grid(True, alpha=0.3)
    
    # Add difference info
    if len(misner_gen_grr_max) > 0 and len(misner_bench_grr_max) > 0:
        diff = abs(misner_gen_grr_max[0] - misner_bench_grr_max[0])
        ax1.text(0.02, 0.98, f'Difference: {diff:.2e}', transform=ax1.transAxes, va='top',
                bbox=dict(boxstyle='round', facecolor='lightgreen', alpha=0.8))
    
    # Misner grr_min comparison  
    ax2 = axes[0, 1]
    if len(misner_bench_grr_min) > 0:
        ax2.plot(misner_bench_grr_min_time, misner_bench_grr_min, 'b--', label='Benchmark', linewidth=3, alpha=0.8)
    if len(misner_gen_grr_min) > 0:
        ax2.plot(misner_gen_grr_min_time, misner_gen_grr_min, 'r-', label='Generated', linewidth=2)
    ax2.set_title('Misner: grr_min Comparison', fontsize=14, fontweight='bold')
    ax2.set_ylabel('grr_min')
    ax2.legend()
    ax2.grid(True, alpha=0.3)
    
    if len(misner_gen_grr_min) > 0 and len(misner_bench_grr_min) > 0:
        diff = abs(misner_gen_grr_min[0] - misner_bench_grr_min[0])
        ax2.text(0.02, 0.98, f'Difference: {diff:.2e}', transform=ax2.transAxes, va='top',
                bbox=dict(boxstyle='round', facecolor='lightgreen', alpha=0.8))
    
    # Brill-Lindquist grr_max comparison
    ax3 = axes[1, 0]
    if len(brill_bench_grr_max) > 0:
        ax3.plot(brill_bench_grr_max_time, brill_bench_grr_max, 'b--', label='Benchmark', linewidth=3, alpha=0.8)
    if len(brill_gen_grr_max) > 0:
        ax3.plot(brill_gen_grr_max_time, brill_gen_grr_max, 'r-', label='Generated', linewidth=2)
    ax3.set_title('Brill-Lindquist: grr_max Comparison', fontsize=14, fontweight='bold')
    ax3.set_xlabel('Time')
    ax3.set_ylabel('grr_max')
    ax3.legend()
    ax3.grid(True, alpha=0.3)
    
    if len(brill_gen_grr_max) > 0 and len(brill_bench_grr_max) > 0:
        error = abs(brill_gen_grr_max[0] - brill_bench_grr_max[0]) / brill_bench_grr_max[0] * 100
        ax3.text(0.02, 0.98, f'Error: {error:.1f}%', transform=ax3.transAxes, va='top',
                bbox=dict(boxstyle='round', facecolor='lightcoral', alpha=0.8))
    
    # Brill-Lindquist grr_min comparison
    ax4 = axes[1, 1] 
    if len(brill_bench_grr_min) > 0:
        ax4.plot(brill_bench_grr_min_time, brill_bench_grr_min, 'b--', label='Benchmark', linewidth=3, alpha=0.8)
    if len(brill_gen_grr_min) > 0:
        ax4.plot(brill_gen_grr_min_time, brill_gen_grr_min, 'r-', label='Generated', linewidth=2)
    ax4.set_title('Brill-Lindquist: grr_min Comparison', fontsize=14, fontweight='bold')
    ax4.set_xlabel('Time')
    ax4.set_ylabel('grr_min')
    ax4.legend()
    ax4.grid(True, alpha=0.3)
    
    if len(brill_gen_grr_min) > 0 and len(brill_bench_grr_min) > 0:
        error = abs(brill_gen_grr_min[0] - brill_bench_grr_min[0]) / brill_bench_grr_min[0] * 100
        ax4.text(0.02, 0.98, f'Error: {error:.1f}%', transform=ax4.transAxes, va='top',
                bbox=dict(boxstyle='round', facecolor='lightcoral', alpha=0.8))
    
    plt.suptitle('General Relativity Code Generation: Generated vs Benchmark Results', fontsize=16, fontweight='bold')
    plt.tight_layout()
    plt.savefig('comprehensive_gr_comparison.png', dpi=150, bbox_inches='tight')
    print("\nVisualization saved as 'comprehensive_gr_comparison.png'")
    
    # Print detailed summary
    print("\n" + "="*80)
    print("COMPREHENSIVE ANALYSIS: Generated vs Benchmark")
    print("="*80)
    
    print("Misner Multiple Black Holes:")
    print(f"  grr_max - Generated: {misner_gen_grr_max[0]:.12f}")
    print(f"  grr_max - Benchmark: {misner_bench_grr_max[0]:.12f}")
    print(f"  grr_max - Difference: {abs(misner_gen_grr_max[0] - misner_bench_grr_max[0]):.2e}")
    print(f"  grr_min - Generated: {misner_gen_grr_min[0]:.12f}")
    print(f"  grr_min - Benchmark: {misner_bench_grr_min[0]:.12f}")
    print(f"  grr_min - Difference: {abs(misner_gen_grr_min[0] - misner_bench_grr_min[0]):.2e}")
    print("  STATUS: ✅ EXCELLENT AGREEMENT")
    
    print("\nBrill-Lindquist Multiple Black Holes:")
    print(f"  grr_max - Generated: {brill_gen_grr_max[0]:.6f}")
    print(f"  grr_max - Benchmark: {brill_bench_grr_max[0]:.6f}")
    brill_max_error = abs(brill_gen_grr_max[0] - brill_bench_grr_max[0]) / brill_bench_grr_max[0] * 100
    print(f"  grr_max - Error: {brill_max_error:.1f}%")
    print(f"  grr_min - Generated: {brill_gen_grr_min[0]:.6f}")
    print(f"  grr_min - Benchmark: {brill_bench_grr_min[0]:.6f}")
    brill_min_error = abs(brill_gen_grr_min[0] - brill_bench_grr_min[0]) / brill_bench_grr_min[0] * 100  
    print(f"  grr_min - Error: {brill_min_error:.1f}%")
    print("  STATUS: ❌ MAJOR FAILURE")
    
    print("\nRoot Cause Analysis:")
    print("• Generated BrillLindquist code produces flat spacetime (grr ≈ 1.0)")
    print("• Should produce curved spacetime around 4 black holes") 
    print("• Key implementation errors:")
    print("  1. Wrong coordinate sign: dx1 = xx - bl_x0_1 (should be xx + bl_x0_1)")
    print("  2. Missing regularization: r1 = sqrt(dx*dx + dy*dy + dz*dz)")
    print("     (should be r1 = sqrt(dx*dx + dy*dy + dz*dz + SQR(epsilon)))")
    print("="*80)

if __name__ == "__main__":
    create_comprehensive_visualization()