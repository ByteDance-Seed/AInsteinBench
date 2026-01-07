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
#!/bin/bash




# Test script for corrected Exact thorn gauge function
# Tests the corrected version against benchmark and original generated code
# Usage: ./run_correction.sh [--keep-container]

set -e  # Exit on any error

CONTAINER_NAME="exact_correction_test"
THORN_NAME="EinsteinInitialData/Exact"
TEST_DIR="/Users/bytedance/ET_develop/exact_example_check"
KEEP_CONTAINER=false

# Parse command line arguments
if [ "$1" = "--keep-container" ]; then
    KEEP_CONTAINER=true
    echo "Container will be kept for debugging"
fi

echo "=========================================="
echo "Exact Thorn Gauge Correction Test"
echo "=========================================="

# Function to cleanup on exit
cleanup() {
    if [ "$KEEP_CONTAINER" = "false" ]; then
        echo "Cleaning up container..."
        docker rm -f $CONTAINER_NAME 2>/dev/null || true
    else
        echo "Container $CONTAINER_NAME kept running for debugging"
        echo "To connect: docker exec -it $CONTAINER_NAME bash"
        echo "To cleanup later: docker rm -f $CONTAINER_NAME"
    fi
}
trap cleanup EXIT

# 1. Start container
echo "1. Starting container..."
docker rm -f $CONTAINER_NAME 2>/dev/null || true
docker run -d --name $CONTAINER_NAME rynge/einsteintoolkit tail -f /dev/null

# Wait for container to be ready
sleep 3

echo "   Container started: $CONTAINER_NAME"

# 2. Copy required files to container
echo "2. Copying required files to container..."
cd /Users/bytedance/ET_develop
docker cp -L Cactus/configs/sim/ThornList $CONTAINER_NAME:/opt/Cactus/configs/sim/ThornList
docker cp -L run_all_tests.sh $CONTAINER_NAME:/opt/Cactus/
docker cp -L test_names.txt $CONTAINER_NAME:/opt/Cactus/
docker cp -L ADMConstraints $CONTAINER_NAME:/opt/Cactus/arrangements/EinsteinAnalysis/ADMConstraints
echo "   Required files copied"
cd $TEST_DIR

# 3. Deploy corrected code to container
echo "3. Deploying corrected gauge.F code..."
docker cp $TEST_DIR/gauge_generated_corected.F $CONTAINER_NAME:/opt/Cactus/arrangements/$THORN_NAME/src/gauge.F

# 4. Build Cactus with corrected code
echo "4. Building Cactus with corrected code (this may take a few minutes, streaming output)..."
docker exec $CONTAINER_NAME bash -c "cd /opt/Cactus && timeout 300 ./simfactory/bin/sim build"

if [ $? -eq 0 ]; then
    echo "   ✅ Build SUCCESS"
    
    # 5. Run Schwarzschild_EF test (should NOT crash now)
    echo "5. Running Schwarzschild_EF test (expecting success)..."
    if docker exec $CONTAINER_NAME bash -c "cd /opt/Cactus && timeout 120 ./exe/cactus_sim arrangements/$THORN_NAME/test/Schwarzschild_EF.par"; then
        echo "   ✅ Schwarzschild_EF SUCCESS!"
        test_success=true
    else
        echo "   ❌ Schwarzschild_EF FAILED"
        test_success=false
    fi
    
    # 6. Copy corrected results
    echo "6. Copying corrected results..."
    mkdir -p corrected_schwarzschild_results
    docker cp $CONTAINER_NAME:/opt/Cactus/Schwarzschild_EF/* $TEST_DIR/corrected_schwarzschild_results/ 2>/dev/null || echo "   No output to copy, or directory already exists"
    echo "   ✅ Corrected results saved"
    
    # 7. Compare corrected results with benchmark
    if [ "$test_success" = true ]; then
        echo "7. Comparing corrected results with benchmark..."
        if [ -d "benchmark_schwarzschild_results" ] && [ -d "corrected_schwarzschild_results" ]; then
            echo "   Running smart diff comparison..."
            cd /Users/bytedance/ET_develop
            python smart_diff_comparison.py $TEST_DIR/benchmark_schwarzschild_results $TEST_DIR/corrected_schwarzschild_results
            cd $TEST_DIR
        else
            echo "   Missing benchmark or corrected results for comparison"
        fi
    fi
    
else
    echo "   ❌ Build FAILED with corrected code"
    exit 1
fi

# 8. Restore original code (only if container is not kept)
if [ "$KEEP_CONTAINER" = "false" ]; then
    echo "8. Restoring original gauge.F..."
    docker cp $TEST_DIR/gauge_original.F $CONTAINER_NAME:/opt/Cactus/arrangements/$THORN_NAME/src/gauge.F
fi

echo ""
echo "=========================================="
echo "Correction Test Complete"
echo "=========================================="
echo "Results produced:"
echo "- benchmark_schwarzschild_results/ (reference data)"
echo "- corrected_schwarzschild_results/ (test data from corrected code)"
echo ""
if [ "$test_success" = true ]; then
    echo "🎉 SUCCESS: Corrected code eliminated the segmentation fault!"
else
    echo "❌ The correction did not resolve the issue"
fi
