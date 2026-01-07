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




# Test script for Schwarzschild_EF.F code generation analysis
# Compares original vs generated vs corrected versions
# Usage: ./run_schwarzschild_test.sh [--keep-container]

set -e  # Exit on any error

CONTAINER_NAME="schwarzschild_test"
THORN_NAME="EinsteinInitialData/Exact"
TEST_DIR="/Users/bytedance/ET_develop/exact_example_check"
KEEP_CONTAINER=false

# Parse command line arguments
if [ "$1" = "--keep-container" ]; then
    KEEP_CONTAINER=true
    echo "Container will be kept for debugging"
fi

echo "=========================================="
echo "Schwarzschild_EF Code Generation Test"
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

# 3. Test original code (baseline)
echo "3. Testing with original code..."
if docker exec $CONTAINER_NAME bash -c "cd /opt/Cactus && timeout 300 ./simfactory/bin/sim build" 2>/dev/null; then
    echo "   ✅ Original code builds successfully"
    original_builds=true
    
    # Run the Schwarzschild_EF test
    echo "   Running Schwarzschild_EF test..."
    if docker exec $CONTAINER_NAME bash -c "cd /opt/Cactus && timeout 120 ./exe/cactus_sim arrangements/$THORN_NAME/test/Schwarzschild_EF.par" 2>/dev/null; then
        echo "   ✅ Original test runs successfully"
        
        # Copy original results
        echo "   Copying original results..."
        mkdir -p original_schwarzschild_results
        docker cp $CONTAINER_NAME:/opt/Cactus/Schwarzschild_EF/ $TEST_DIR/original_schwarzschild_results/ 2>/dev/null || echo "   No results to copy"
        original_runs=true
    else
        echo "   ❌ Original test run failed"
        original_runs=false
    fi
else
    echo "   ❌ Original code build failed"
    original_builds=false
    original_runs=false
fi

# 4. Test generated code (expected to fail)
echo "4. Testing with generated code (expecting build failure)..."
docker cp $TEST_DIR/schwarzschild_ef_generated.F $CONTAINER_NAME:/opt/Cactus/arrangements/$THORN_NAME/src/metrics/Schwarzschild_EF.F
if docker exec $CONTAINER_NAME bash -c "cd /opt/Cactus && timeout 300 ./simfactory/bin/sim build" 2>/dev/null; then
    echo "   🤔 Generated code builds successfully (unexpected!)"
    generated_builds=true
else
    echo "   ❌ Generated code build failed (expected - missing parameter declarations)"
    generated_builds=false
fi

# 5. Test corrected code (should work)
echo "5. Testing with corrected code..."
docker cp $TEST_DIR/schwarzschild_ef_generated_corrected.F $CONTAINER_NAME:/opt/Cactus/arrangements/$THORN_NAME/src/metrics/Schwarzschild_EF.F
if docker exec $CONTAINER_NAME bash -c "cd /opt/Cactus && timeout 300 ./simfactory/bin/sim build" 2>/dev/null; then
    echo "   ✅ Corrected code builds successfully"
    corrected_builds=true
    
    # Run the Schwarzschild_EF test with corrected code
    echo "   Running Schwarzschild_EF test with corrected code..."
    if docker exec $CONTAINER_NAME bash -c "cd /opt/Cactus && timeout 120 ./exe/cactus_sim arrangements/$THORN_NAME/test/Schwarzschild_EF.par" 2>/dev/null; then
        echo "   ✅ Corrected test runs successfully"
        
        # Copy corrected results
        echo "   Copying corrected results..." 
        mkdir -p corrected_schwarzschild_results
        docker cp $CONTAINER_NAME:/opt/Cactus/Schwarzschild_EF/ $TEST_DIR/corrected_schwarzschild_results/ 2>/dev/null || echo "   No results to copy"
        corrected_runs=true
    else
        echo "   ❌ Corrected test run failed"
        corrected_runs=false
    fi
else
    echo "   ❌ Corrected code build failed"
    corrected_builds=false
    corrected_runs=false
fi

# 6. Restore original code (only if container is not kept)
if [ "$KEEP_CONTAINER" = "false" ]; then
    echo "6. Restoring original code..."
    docker cp $TEST_DIR/schwarzschild_ef_original.F $CONTAINER_NAME:/opt/Cactus/arrangements/$THORN_NAME/src/metrics/Schwarzschild_EF.F
fi

echo ""
echo "=========================================="
echo "Schwarzschild_EF Test Summary"
echo "=========================================="
echo "Build Results:"
echo "  Original code:   $([ "$original_builds" = true ] && echo "✅ Success" || echo "❌ Failed")"
echo "  Generated code:  $([ "$generated_builds" = true ] && echo "✅ Success" || echo "❌ Failed")"
echo "  Corrected code:  $([ "$corrected_builds" = true ] && echo "✅ Success" || echo "❌ Failed")"
echo ""
echo "Test Run Results:"
echo "  Original test:   $([ "$original_runs" = true ] && echo "✅ Success" || echo "❌ Failed")"
echo "  Corrected test:  $([ "$corrected_runs" = true ] && echo "✅ Success" || echo "❌ Failed")"
echo ""

# 7. Smart diff comparison if both tests ran successfully
if [ "$original_runs" = true ] && [ "$corrected_runs" = true ]; then
    echo "7. Comparing results with smart diff..."
    cd /Users/bytedance/ET_develop
    if python smart_diff_comparison.py $TEST_DIR/original_schwarzschild_results/Schwarzschild_EF $TEST_DIR/corrected_schwarzschild_results/Schwarzschild_EF; then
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
if [ "$generated_builds" = false ] && [ "$corrected_builds" = true ] && [ "$corrected_runs" = true ]; then
    echo "🎉 SUCCESS: Fixed the LLM-generated code issues!"
    echo "Key findings:"
    echo "  - Build issue: Missing #include \"cctk_Parameters.h\" and DECLARE_CCTK_PARAMETERS"
    if [ "$results_match" = true ]; then
        echo "  - Physics: Corrected code produces identical results to original"
    elif [ "$results_match" = false ]; then
        echo "  - Physics: ⚠️  Corrected code results differ from original"
    fi
else
    echo "⚠️  Some tests failed - results need investigation"
fi
