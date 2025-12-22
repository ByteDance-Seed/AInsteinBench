#!/bin/bash

# monitor the SWALM_OUTPUT_ET_DIR every 1 min, if the list of einstein_cactus_results_<timestamp>.jsonl has new file(s), run the evaluator over (and only over) the list of the new files

SWALM_OUTPUT_ET_DIR="/home/shuo.xin/swalm_agent/output"
SWALM_INPUT_ET_DIR="/home/shuo.xin/swalm_agent"
EVALUATOR_OUTPUT_DIR="results_swalm_test"
PROCESSED_FILES=".processed_files.txt"

# Create processed files tracker if it doesn't exist
touch "$PROCESSED_FILES"

echo "Starting monitor..."
echo "Watching: $SWALM_OUTPUT_ET_DIR"

while true; do
    echo "$(date): Checking for new files..."
    
    # Find all result files
    for results_file in "$SWALM_OUTPUT_ET_DIR"/einstein_cactus_results_*.jsonl; do
        # Check if file exists (glob might not match anything)
        [ -e "$results_file" ] || continue
        
        filename=$(basename "$results_file")
        
        # Check if already processed
        if grep -Fxq "$filename" "$PROCESSED_FILES"; then
            continue
        fi
        
        echo "$(date): Found new file: $filename"
        echo "$(date): Starting evaluation..."
        
        # Run evaluator
        python ET_evaluator_swalm_output.py \
            --config config.json \
            --input-dir "$SWALM_INPUT_ET_DIR" \
            --results-file "$results_file" \
            --workers 41 \
            --output-dir "${EVALUATOR_OUTPUT_DIR}_$(date +%Y%m%d_%H%M%S)"
        
        # Mark as processed if successful
        if [ $? -eq 0 ]; then
            echo "$filename" >> "$PROCESSED_FILES"
            echo "$(date): Completed evaluation for $filename"
        else
            echo "$(date): ERROR: Evaluation failed for $filename"
        fi
    done
    
    echo "$(date): Sleeping 60 seconds..."
    sleep 60
done