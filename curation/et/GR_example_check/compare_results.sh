#!/bin/bash

# Compare Misner_standard test results across benchmark, generated, and patched versions
# Usage: ./compare_results.sh

echo "================================================================================"
echo "                    MISNER_STANDARD Test Results Comparison"
echo "================================================================================"

# Define file paths
BENCHMARK_DIR="benchmark_results/test_misner"
GENERATED_DIR="misner_standard_results/test_misner" 
PATCHED_DIR="patched_results/misner_standard_patched/test_misner"

# Function to extract value from .tl file (2nd line, 2nd column)
get_value() {
    local file="$1"
    if [ -f "$file" ]; then
        awk 'NR==2 {print $2}' "$file"
    else
        echo "N/A"
    fi
}

# Extract all values
echo "| Metric   | Benchmark           | Generated           | Corrected           |"
echo "|----------|---------------------|---------------------|---------------------|"

metrics=("grr_max" "grr_min" "grr_nm1" "grr_nm2")

for metric in "${metrics[@]}"; do
    benchmark=$(get_value "$BENCHMARK_DIR/${metric}.tl")
    generated=$(get_value "$GENERATED_DIR/${metric}.tl") 
    patched=$(get_value "$PATCHED_DIR/${metric}.tl")
    
    printf "| %-8s | %-19s | %-19s | %-19s |\n" \
           "$metric" "$benchmark" "$generated" "$patched"
done

echo "================================================================================"
