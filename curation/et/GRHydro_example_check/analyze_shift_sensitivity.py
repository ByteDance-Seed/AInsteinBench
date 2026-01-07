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
    """Read a .xg file and return time and data arrays"""
    try:
        with open(filename, 'r') as f:
            lines = f.readlines()
        
        data_lines = []
        for line in lines:
            line = line.strip()
            if line and not line.startswith('"') and not line.startswith('#'):
                data_lines.append(line)
        
        if not data_lines:
            return None, None
        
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
        return data[:, 0], data[:, 1]  # time, value
    except Exception as e:
        print(f"Error reading {filename}: {e}")
        return None, None

def analyze_test_sensitivity(test_name, original_dir, generated_dir):
    """Analyze sensitivity of a test to shift vector errors"""
    
    print(f"\n{'='*60}")
    print(f"ANALYZING: {test_name}")
    print(f"{'='*60}")
    
    original_files = set(os.path.basename(f) for f in glob.glob(os.path.join(original_dir, "*.xg")))
    generated_files = set(os.path.basename(f) for f in glob.glob(os.path.join(generated_dir, "*.xg")))
    common_files = original_files.intersection(generated_files)
    
    if not common_files:
        print("❌ No common files found")
        return None
    
    # Key variables to check
    key_variables = ['alp_minimum.xg', 'alp_maximum.xg', 'dens_maximum.xg', 'dens_minimum.xg', 
                    'press_maximum.xg', 'press_minimum.xg', 'tau_maximum.xg', 'tau_minimum.xg']
    
    max_relative_errors = {}
    final_relative_errors = {}
    
    for var_file in key_variables:
        if var_file not in common_files:
            continue
            
        original_file = os.path.join(original_dir, var_file)
        generated_file = os.path.join(generated_dir, var_file)
        
        t_orig, val_orig = read_xg_file(original_file)
        t_gen, val_gen = read_xg_file(generated_file)
        
        if t_orig is None or t_gen is None:
            continue
        
        # Calculate relative errors
        mask = np.abs(val_orig) > 1e-15
        if np.any(mask):
            rel_error = np.abs(val_gen[mask] - val_orig[mask]) / np.abs(val_orig[mask])
            max_rel_error = np.max(rel_error)
            final_rel_error = rel_error[-1] if len(rel_error) > 0 else 0
            
            max_relative_errors[var_file] = max_rel_error
            final_relative_errors[var_file] = final_rel_error
            
            print(f"{var_file:25s} Max Rel. Error: {max_rel_error:.2e}  Final Rel. Error: {final_rel_error:.2e}")
    
    # Calculate overall metrics
    if max_relative_errors:
        overall_max_error = max(max_relative_errors.values())
        overall_final_error = max(final_relative_errors.values())
        
        print(f"\n{'SUMMARY':25s} Max Rel. Error: {overall_max_error:.2e}  Final Rel. Error: {overall_final_error:.2e}")
        
        # Classification
        if overall_max_error < 1e-12:
            classification = "✅ PERFECT (Machine precision)"
        elif overall_max_error < 1e-6:
            classification = "✅ EXCELLENT (< 1 ppm)"
        elif overall_max_error < 1e-3:
            classification = "⚠️  GOOD (< 0.1%)"
        else:
            classification = "❌ FAILED (> 0.1%)"
            
        print(f"{'CLASSIFICATION':25s} {classification}")
        
        return {
            'test_name': test_name,
            'max_error': overall_max_error,
            'final_error': overall_final_error,
            'classification': classification,
            'variable_errors': max_relative_errors
        }
    
    return None

def main():
    """Main analysis function"""
    
    print("🎯 SHIFT VECTOR SENSITIVITY ANALYSIS")
    print("="*80)
    
    # Test cases to analyze
    test_cases = [
        # Expected to PASS (no shift sensitivity)
        ("GRHydro_test_shock", "original_results/GRHydro_test_shock", "generated_results/GRHydro_test_shock"),
        ("GRHydro_test_shock_ppm", "original_results/GRHydro_test_shock_ppm", "generated_results/GRHydro_test_shock_ppm"),
        ("GRHydro_test_shock_mp5", "original_results/GRHydro_test_shock_mp5", "generated_results/GRHydro_test_shock_mp5"),
        
        # Expected to FAIL (high shift sensitivity)  
        ("GRHydro_test_tov_ppm_ML", "original_results/GRHydro_test_tov_ppm_ML", "generated_results/GRHydro_test_tov_ppm_ML"),
        ("tov_carpetevolutionmask", "original_results/tov_carpetevolutionmask", "generated_results/tov_carpetevolutionmask"),
        ("tov_carpetevolutionmask2", "original_results/tov_carpetevolutionmask2", "generated_results/tov_carpetevolutionmask2"),
    ]
    
    results = []
    
    for test_name, orig_dir, gen_dir in test_cases:
        if os.path.exists(orig_dir) and os.path.exists(gen_dir):
            result = analyze_test_sensitivity(test_name, orig_dir, gen_dir)
            if result:
                results.append(result)
        else:
            print(f"\n❌ MISSING: {test_name} (directories not found)")
    
    # Summary table
    print(f"\n{'='*80}")
    print("FINAL SUMMARY: SHIFT SENSITIVITY HYPOTHESIS")
    print(f"{'='*80}")
    
    print(f"{'Test Name':35s} {'Max Error':15s} {'Classification':20s}")
    print("-" * 80)
    
    flat_spacetime_tests = []
    curved_spacetime_tests = []
    
    for result in results:
        print(f"{result['test_name']:35s} {result['max_error']:15.2e} {result['classification']:20s}")
        
        # Categorize by spacetime type
        if 'shock' in result['test_name'].lower():
            flat_spacetime_tests.append(result)
        else:
            curved_spacetime_tests.append(result)
    
    print(f"\n{'HYPOTHESIS VERIFICATION':35s}")
    print("-" * 80)
    
    if flat_spacetime_tests:
        flat_avg_error = np.mean([r['max_error'] for r in flat_spacetime_tests])
        print(f"{'Flat spacetime (shock) tests':35s} Avg Error: {flat_avg_error:.2e}")
        
    if curved_spacetime_tests:
        curved_avg_error = np.mean([r['max_error'] for r in curved_spacetime_tests])
        print(f"{'Curved spacetime (TOV) tests':35s} Avg Error: {curved_avg_error:.2e}")
        
    if flat_spacetime_tests and curved_spacetime_tests:
        error_ratio = curved_avg_error / flat_avg_error
        print(f"{'Error amplification ratio':35s} {error_ratio:.1e}x")
        
        if error_ratio > 1000:
            print(f"\n✅ HYPOTHESIS CONFIRMED: Curved spacetime tests are {error_ratio:.0e}x more sensitive!")
        else:
            print(f"\n❓ HYPOTHESIS UNCLEAR: Error ratio is only {error_ratio:.1f}x")

if __name__ == "__main__":
    main()

