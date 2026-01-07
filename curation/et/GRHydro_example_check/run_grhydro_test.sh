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




# GRHydro test script for source term analysis
# Tests the generated vs original GRHydro_Source.cc implementation
# Usage: ./run_grhydro_test.sh [--keep-container]

set -e  # Exit on any error

CONTAINER_NAME="grhydro_test"
THORN_NAME="EinsteinEvolve/GRHydro"
TEST_DIR="/Users/bytedance/ET_develop/GRHydro_example_check"
KEEP_CONTAINER=false

# Parse command line arguments
if [ "$1" = "--keep-container" ]; then
    KEEP_CONTAINER=true
    echo "Container will be kept for debugging"
fi

echo "=========================================="
echo "GRHydro Source Terms Test"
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

# 1. Copy benchmark results (from original code tests)
echo "1. Setting up benchmark results..."
if [ ! -d "benchmark_results" ]; then
    mkdir -p benchmark_results
    # Copy the failed test results as benchmarks
    cp -r /Users/bytedance/ET_develop/Cactus/arrangements/$THORN_NAME/test/GRHydro_test_tov_ppm_ML/* benchmark_results/
    echo "   ✅ Benchmark results copied"
else
    echo "   ✅ Benchmark results already exist"
fi

# 2. Start container
echo ""
echo "2. Starting container..."
docker rm -f $CONTAINER_NAME 2>/dev/null || true
docker run -d --name $CONTAINER_NAME rynge/einsteintoolkit tail -f /dev/null

# Wait for container to be ready
sleep 3
echo "   ✅ Container started: $CONTAINER_NAME"

# 3. Copy required files to container
echo "3. Copying required files to container..."
cd /Users/bytedance/ET_develop
docker cp -L Cactus/configs/sim/ThornList $CONTAINER_NAME:/opt/Cactus/configs/sim/ThornList
docker cp -L run_all_tests.sh $CONTAINER_NAME:/opt/Cactus/
docker cp -L test_names.txt $CONTAINER_NAME:/opt/Cactus/
docker cp -L ADMConstraints $CONTAINER_NAME:/opt/Cactus/arrangements/EinsteinAnalysis/ADMConstraints
echo "   ✅ Required files copied"
cd $TEST_DIR

# 4. Test original code (baseline)
echo ""
echo "4. Testing with original code..."
if docker exec $CONTAINER_NAME bash -c "cd /opt/Cactus && timeout 300 ./simfactory/bin/sim build" 2>/dev/null; then
    echo "   ✅ Original code builds successfully"
    
    # Run the failing test (GRHydro_test_tov_ppm_ML)
    echo "   Running GRHydro_test_tov_ppm_ML test..."
    if docker exec $CONTAINER_NAME bash -c "cd /opt/Cactus && timeout 300 ./exe/cactus_sim arrangements/$THORN_NAME/test/GRHydro_test_tov_ppm_ML.par" 2>/dev/null; then
        echo "   ✅ Original test runs successfully"
        
        # Copy original results
        echo "   Copying original results..."
        mkdir -p original_results
        docker cp $CONTAINER_NAME:/opt/Cactus/GRHydro_test_tov_ppm_ML/ $TEST_DIR/original_results/ 2>/dev/null || echo "   No results to copy"
        original_runs=true
    else
        echo "   ❌ Original test run failed"
        original_runs=false
    fi
else
    echo "   ❌ Original code build failed"
    original_runs=false
fi

# 5. Test generated code
echo ""
echo "5. Testing with generated code..."
docker cp $TEST_DIR/GRHydro_Source_generated.cc $CONTAINER_NAME:/opt/Cactus/arrangements/$THORN_NAME/src/GRHydro_Source.cc

if docker exec $CONTAINER_NAME bash -c "cd /opt/Cactus && timeout 300 ./simfactory/bin/sim build" 2>/dev/null; then
    echo "   ✅ Generated code builds successfully"
    
    # Run the same test with generated code
    echo "   Running GRHydro_test_tov_ppm_ML test with generated code..."
    if docker exec $CONTAINER_NAME bash -c "cd /opt/Cactus && timeout 300 ./exe/cactus_sim arrangements/$THORN_NAME/test/GRHydro_test_tov_ppm_ML.par" 2>/dev/null; then
        echo "   ✅ Generated test runs successfully"
        
        # Copy generated results
        echo "   Copying generated results..."
        mkdir -p generated_results
        docker cp $CONTAINER_NAME:/opt/Cactus/GRHydro_test_tov_ppm_ML/ $TEST_DIR/generated_results/ 2>/dev/null || echo "   No results to copy"
        generated_runs=true
    else
        echo "   ❌ Generated test run failed"
        generated_runs=false
    fi
else
    echo "   ❌ Generated code build failed"
    generated_runs=false
fi

# 6. Restore original code (only if container is not kept)
if [ "$KEEP_CONTAINER" = "false" ]; then
    echo ""
    echo "6. Restoring original code..."
    docker cp $TEST_DIR/GRHydro_Source_original.cc $CONTAINER_NAME:/opt/Cactus/arrangements/$THORN_NAME/src/GRHydro_Source.cc
fi

echo ""
echo "=========================================="
echo "GRHydro Test Summary"
echo "=========================================="
echo "Test Results:"
echo "  Original test:   $([ "$original_runs" = true ] && echo "✅ Success" || echo "❌ Failed")"
echo "  Generated test:  $([ "$generated_runs" = true ] && echo "✅ Success" || echo "❌ Failed")"
echo ""

# 7. Smart diff comparison if both tests ran successfully
if [ "$original_runs" = true ] && [ "$generated_runs" = true ]; then
    echo "7. Comparing results with smart diff..."
    cd /Users/bytedance/ET_develop
    if python smart_diff_comparison.py $TEST_DIR/original_results/GRHydro_test_tov_ppm_ML $TEST_DIR/generated_results/GRHydro_test_tov_ppm_ML; then
        echo "   ✅ Results match within tolerance"
        results_match=true
    else
        echo "   ⚠️  Results differ beyond tolerance"
        results_match=false
    fi
    cd $TEST_DIR
else
    echo "7. Skipping smart diff (missing test results)"
    results_match="N/A"
fi

echo ""
echo "Results produced:"
echo "- benchmark_results/ (reference data from original tests)"
echo "- original_results/ (baseline run with original code)"
echo "- generated_results/ (test run with LLM-generated code)"
echo ""
echo "Ready for detailed analysis!"
