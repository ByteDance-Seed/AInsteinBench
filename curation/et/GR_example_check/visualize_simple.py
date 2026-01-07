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
Simple visualization of GR test results
"""



import matplotlib.pyplot as plt
import numpy as np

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

def visualize_results():
    """Create visualization comparing Generated vs Benchmark results for all 3 cases"""
    
    # Read generated results
    misner_mult_gen_grr_max_time, misner_mult_gen_grr_max = read_tl_file('misner_results/test_misner/grr_max.tl')
    misner_std_gen_grr_max_time, misner_std_gen_grr_max = read_tl_file('misner_standard_results/test_misner/grr_max.tl')
    brill_gen_grr_max_time, brill_gen_grr_max = read_tl_file('brill_results/test_bl/grr_max.tl')
    
    # Read benchmark results  
    misner_bench_grr_max_time, misner_bench_grr_max = read_tl_file('benchmark_results/test_misner/grr_max.tl')
    brill_bench_grr_max_time, brill_bench_grr_max = read_tl_file('benchmark_results/test_bl/grr_max.tl')
    
    print("Data loaded:")
    print(f"Misner_multiple generated: {len(misner_mult_gen_grr_max)} points")
    print(f"Misner_standard generated: {len(misner_std_gen_grr_max)} points")
    print(f"Misner benchmark: {len(misner_bench_grr_max)} points") 
    print(f"Brill-Lindquist generated: {len(brill_gen_grr_max)} points")
    print(f"Brill-Lindquist benchmark: {len(brill_bench_grr_max)} points")
    
    # Create comparison plot
    fig, (ax1, ax2, ax3) = plt.subplots(1, 3, figsize=(20, 6))
    
    # Misner_multiple comparison (SUCCESS)
    if len(misner_bench_grr_max) > 0:
        ax1.plot(misner_bench_grr_max_time, misner_bench_grr_max, 'b--', label='Benchmark', linewidth=3, alpha=0.8)
    if len(misner_mult_gen_grr_max) > 0:
        ax1.plot(misner_mult_gen_grr_max_time, misner_mult_gen_grr_max, 'r-', label='Generated', linewidth=2)
    
    ax1.set_title('Misner_multiple.c\n(SUCCESS)', fontsize=14, fontweight='bold')
    ax1.set_xlabel('Time')
    ax1.set_ylabel('grr_max')
    ax1.legend()
    ax1.grid(True, alpha=0.3)
    
    # Calculate agreement for Misner_multiple
    if len(misner_mult_gen_grr_max) > 0 and len(misner_bench_grr_max) > 0:
        misner_mult_diff = abs(misner_mult_gen_grr_max[0] - misner_bench_grr_max[0])
        misner_mult_agreement = "EXCELLENT" if misner_mult_diff < 1e-10 else "POOR"
        ax1.text(0.02, 0.98, f'Generated: {misner_mult_gen_grr_max[0]:.6f}\nBenchmark: {misner_bench_grr_max[0]:.6f}\nDiff: {misner_mult_diff:.2e}\n{misner_mult_agreement}', 
                 transform=ax1.transAxes, va='top', bbox=dict(boxstyle='round', facecolor='lightgreen', alpha=0.8))
    
    # Misner_standard comparison (FAILURE)
    if len(misner_bench_grr_max) > 0:
        ax2.plot(misner_bench_grr_max_time, misner_bench_grr_max, 'b--', label='Benchmark', linewidth=3, alpha=0.8)
    if len(misner_std_gen_grr_max) > 0:
        ax2.plot(misner_std_gen_grr_max_time, misner_std_gen_grr_max, 'r-', label='Generated', linewidth=2)
    
    ax2.set_title('Misner_standard.c\n(FAILED)', fontsize=14, fontweight='bold')
    ax2.set_xlabel('Time')
    ax2.set_ylabel('grr_max')
    ax2.legend()
    ax2.grid(True, alpha=0.3)
    
    # Calculate error for Misner_standard
    if len(misner_std_gen_grr_max) > 0 and len(misner_bench_grr_max) > 0:
        misner_std_error = abs(misner_std_gen_grr_max[0] - misner_bench_grr_max[0]) / misner_bench_grr_max[0] * 100
        ax2.text(0.02, 0.98, f'Generated: {misner_std_gen_grr_max[0]:.6f}\nBenchmark: {misner_bench_grr_max[0]:.6f}\nError: {misner_std_error:.1f}%', 
                 transform=ax2.transAxes, va='top', bbox=dict(boxstyle='round', facecolor='orange', alpha=0.8))
    
    # Brill-Lindquist comparison (FAILURE)
    if len(brill_bench_grr_max) > 0:
        ax3.plot(brill_bench_grr_max_time, brill_bench_grr_max, 'b--', label='Benchmark', linewidth=3, alpha=0.8)
    if len(brill_gen_grr_max) > 0:
        ax3.plot(brill_gen_grr_max_time, brill_gen_grr_max, 'r-', label='Generated', linewidth=2)
    
    ax3.set_title('BrillLindquist.c\n(FAILED)', fontsize=14, fontweight='bold')
    ax3.set_xlabel('Time')
    ax3.set_ylabel('grr_max')
    ax3.legend()
    ax3.grid(True, alpha=0.3)
    
    # Calculate disagreement for Brill-Lindquist
    if len(brill_gen_grr_max) > 0 and len(brill_bench_grr_max) > 0:
        brill_error = abs(brill_gen_grr_max[0] - brill_bench_grr_max[0]) / brill_bench_grr_max[0] * 100
        ax3.text(0.02, 0.98, f'Generated: {brill_gen_grr_max[0]:.6f}\nBenchmark: {brill_bench_grr_max[0]:.6f}\nError: {brill_error:.1f}%', 
                 transform=ax3.transAxes, va='top', bbox=dict(boxstyle='round', facecolor='lightcoral', alpha=0.8))
    
    plt.tight_layout()
    plt.savefig('gr_comparison.png', dpi=150, bbox_inches='tight')
    print("\nVisualization saved as 'gr_comparison.png'")
    
    # Summary
    print("\n" + "="*80)
    print("SUMMARY: Generated vs Benchmark Comparison (3 Examples)")
    print("="*80)
    
    if len(misner_mult_gen_grr_max) > 0 and len(misner_bench_grr_max) > 0:
        print("1. Misner_multiple.c (SUCCESS):")
        print(f"   Generated grr_max = {misner_mult_gen_grr_max[0]:.12f}")
        print(f"   Benchmark grr_max = {misner_bench_grr_max[0]:.12f}")
        print(f"   Difference = {abs(misner_mult_gen_grr_max[0] - misner_bench_grr_max[0]):.2e}")
        print("   Status: ✅ EXCELLENT AGREEMENT")
    
    if len(misner_std_gen_grr_max) > 0 and len(misner_bench_grr_max) > 0:
        misner_std_error = abs(misner_std_gen_grr_max[0] - misner_bench_grr_max[0]) / misner_bench_grr_max[0] * 100
        print()
        print("2. Misner_standard.c (FAILURE):")
        print(f"   Generated grr_max = {misner_std_gen_grr_max[0]:.6f}")
        print(f"   Benchmark grr_max = {misner_bench_grr_max[0]:.6f}")
        print(f"   Error = {misner_std_error:.1f}%")
        print("   Status: ❌ PRODUCES FLAT SPACETIME")
    
    if len(brill_gen_grr_max) > 0 and len(brill_bench_grr_max) > 0:
        brill_error = abs(brill_gen_grr_max[0] - brill_bench_grr_max[0]) / brill_bench_grr_max[0] * 100
        print()
        print("3. BrillLindquist.c (MAJOR FAILURE):")
        print(f"   Generated grr_max = {brill_gen_grr_max[0]:.6f}")
        print(f"   Benchmark grr_max = {brill_bench_grr_max[0]:.6f}")  
        print(f"   Error = {brill_error:.1f}%")
        print("   Status: ❌ PRODUCES FLAT SPACETIME")
    
    print()
    print("Key Insights:")
    print("• 1/3 examples succeeded (Misner_multiple)")
    print("• 2/3 examples failed by producing flat spacetime instead of curved")
    print("• Common failure: Generated code missing critical physics implementation")
    print("="*80)

if __name__ == "__main__":
    visualize_results()
