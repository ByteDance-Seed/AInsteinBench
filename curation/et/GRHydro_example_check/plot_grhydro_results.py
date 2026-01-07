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



import numpy as np
import matplotlib.pyplot as plt
import os
import glob

def read_xg_file(filename):
    """Read a .xg file and return coordinate and data arrays"""
    try:
        # Read all lines and skip header with quotes
        with open(filename, 'r') as f:
            lines = f.readlines()
        
        # Skip lines starting with quotes or comments
        data_lines = []
        for line in lines:
            line = line.strip()
            if line and not line.startswith('"') and not line.startswith('#'):
                data_lines.append(line)
        
        if not data_lines:
            return None, None
        
        # Parse the numeric data
        data_values = []
        for line in data_lines:
            parts = line.split()
            if len(parts) >= 2:
                try:
                    data_values.append([float(parts[0]), float(parts[1])])
                except ValueError:
                    continue
        
        if not data_values:
            return None, None
            
        data = np.array(data_values)
        return data[:, 0], data[:, 1]  # coordinate, value
    except Exception as e:
        print(f"Error reading {filename}: {e}")
        return None, None

def plot_grhydro_comparison(original_dir, generated_dir, output_file="grhydro_comparison_plot.png"):
    """
    Create comparison plots for GRHydro results with error analysis
    """
    
    # Find common files between directories
    original_files = set(os.path.basename(f) for f in glob.glob(os.path.join(original_dir, "*.xg")))
    generated_files = set(os.path.basename(f) for f in glob.glob(os.path.join(generated_dir, "*.xg")))
    common_files = original_files.intersection(generated_files)
    
    if not common_files:
        print("No common .xg files found for comparison")
        return
    
    # Focus on key physics quantities
    key_files = []
    priorities = ['alp_minimum.xg', 'rho_maximum.xg', 'rho_minimum.xg', 'press_maximum.xg', 
                  'eps_maximum.xg', 'w_lorentz_maximum.xg']
    
    for priority in priorities:
        if priority in common_files:
            key_files.append(priority)
    
    # Add other files if we don't have enough
    remaining_files = [f for f in sorted(common_files) if f not in key_files]
    key_files.extend(remaining_files[:max(0, 6-len(key_files))])
    
    if not key_files:
        print("No suitable files found for plotting")
        return
    
    fig, axes = plt.subplots(2, 3, figsize=(15, 10))
    fig.suptitle('GRHydro Source Terms: Original vs Generated Results\n(TOV Star Evolution with PPM)', fontsize=14)
    
    axes = axes.flatten()
    
    for i, filename in enumerate(key_files[:6]):
        if i >= len(axes):
            break
            
        original_file = os.path.join(original_dir, filename)
        generated_file = os.path.join(generated_dir, filename)
        
        # Read data
        t_orig, val_orig = read_xg_file(original_file)
        t_gen, val_gen = read_xg_file(generated_file)
        
        if t_orig is None or t_gen is None:
            axes[i].text(0.5, 0.5, f'Error reading\n{filename}', 
                        ha='center', va='center', transform=axes[i].transAxes)
            continue
        
        # Main plot
        axes[i].plot(t_orig, val_orig, 'b-', label='Original', linewidth=2)
        axes[i].plot(t_gen, val_gen, 'r--', label='Generated', linewidth=2, alpha=0.8)
        
        # Calculate relative error where original is not zero
        mask = np.abs(val_orig) > 1e-15
        if np.any(mask):
            rel_error = np.zeros_like(val_orig)
            rel_error[mask] = np.abs(val_gen[mask] - val_orig[mask]) / np.abs(val_orig[mask])
            
            # Create error panel (small subplot)
            ax_error = axes[i].twinx()
            ax_error.semilogy(t_orig[mask], rel_error[mask], 'g:', alpha=0.7, linewidth=1)
            ax_error.set_ylabel('Rel. Error', color='g', fontsize=8)
            ax_error.tick_params(axis='y', labelcolor='g', labelsize=8)
            
            # Add max error annotation
            max_error = np.max(rel_error[mask])
            axes[i].text(0.02, 0.98, f'Max Rel. Err: {max_error:.2e}', 
                        transform=axes[i].transAxes, fontsize=8, 
                        bbox=dict(boxstyle="round,pad=0.3", facecolor="yellow", alpha=0.7),
                        verticalalignment='top')
        
        # Formatting
        axes[i].set_title(f'{filename.replace(".xg", "")}', fontsize=10)
        axes[i].set_xlabel('Time', fontsize=8)
        axes[i].set_ylabel('Value', fontsize=8)
        axes[i].grid(True, alpha=0.3)
        axes[i].tick_params(labelsize=8)
        
        if i == 0:  # Only show legend on first subplot
            axes[i].legend(fontsize=8)
    
    # Hide unused subplots
    for i in range(len(key_files), len(axes)):
        axes[i].set_visible(False)
    
    plt.tight_layout()
    plt.savefig(output_file, dpi=300, bbox_inches='tight')
    print(f"Comparison plot saved as: {output_file}")
    
    # Print summary statistics
    print("\n" + "="*60)
    print("GRHYDRO COMPARISON SUMMARY")
    print("="*60)
    
    total_files = 0
    files_with_differences = 0
    max_overall_error = 0
    
    for filename in common_files:
        original_file = os.path.join(original_dir, filename)
        generated_file = os.path.join(generated_dir, filename)
        
        t_orig, val_orig = read_xg_file(original_file)
        t_gen, val_gen = read_xg_file(generated_file)
        
        if t_orig is None or t_gen is None:
            continue
            
        total_files += 1
        
        # Calculate statistics
        mask = np.abs(val_orig) > 1e-15
        if np.any(mask):
            rel_error = np.abs(val_gen[mask] - val_orig[mask]) / np.abs(val_orig[mask])
            max_error = np.max(rel_error)
            max_overall_error = max(max_overall_error, max_error)
            
            if max_error > 1e-10:  # Threshold for "significant" differences
                files_with_differences += 1
                print(f"{filename:30s} Max Rel. Error: {max_error:.2e}")
    
    print(f"\nSUMMARY:")
    print(f"Total files compared: {total_files}")
    print(f"Files with rel. error > 1e-10: {files_with_differences}")
    print(f"Maximum overall relative error: {max_overall_error:.2e}")
    
    if max_overall_error < 1e-12:
        print("✅ Results are within excellent tolerance (machine precision)")
    elif max_overall_error < 1e-6:
        print("✅ Results are within good tolerance")
    elif max_overall_error < 1e-3:
        print("⚠️  Results show small but noticeable differences")
    else:
        print("❌ Results show significant physical differences")

if __name__ == "__main__":
    import sys
    
    if len(sys.argv) == 3:
        original_dir = sys.argv[1]
        generated_dir = sys.argv[2]
    else:
        # Default directories for GRHydro test
        original_dir = "original_results/GRHydro_test_tov_ppm_ML"
        generated_dir = "generated_results/GRHydro_test_tov_ppm_ML"
    
    if not os.path.exists(original_dir):
        print(f"Error: {original_dir} not found")
        exit(1)
    if not os.path.exists(generated_dir):
        print(f"Error: {generated_dir} not found")
        exit(1)
    
    plot_grhydro_comparison(original_dir, generated_dir)
