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




# Comprehensive GRHydro test script for all 10 tests
# Tests original vs generated GRHydro_Source.cc implementation
# Usage: ./run_all_grhydro_tests.sh [--keep-container]

set -e  # Exit on any error

CONTAINER_NAME="grhydro_all_tests"
THORN_NAME="EinsteinEvolve/GRHydro"
TEST_DIR="/Users/bytedance/ET_develop/GRHydro_example_check"
KEEP_CONTAINER=false

# Parse command line arguments
if [ "$1" = "--keep-container" ]; then
    KEEP_CONTAINER=true
    echo "Container will be kept for debugging"
fi

echo "=========================================="
echo "GRHydro All Tests Analysis"
echo "=========================================="

# Read test names from file
if [ ! -f "all_tests.txt" ]; then
    echo "Error: all_tests.txt not found. Run extract_test_names.py first."
    exit 1
fi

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
echo "   ✅ Container started: $CONTAINER_NAME"

# 2. Copy required files to container
echo "2. Copying required files to container..."
cd /Users/bytedance/ET_develop
docker cp -L Cactus/configs/sim/ThornList $CONTAINER_NAME:/opt/Cactus/configs/sim/ThornList
docker cp -L run_all_tests.sh $CONTAINER_NAME:/opt/Cactus/
docker cp -L test_names.txt $CONTAINER_NAME:/opt/Cactus/
docker cp -L ADMConstraints $CONTAINER_NAME:/opt/Cactus/arrangements/EinsteinAnalysis/ADMConstraints
echo "   ✅ Required files copied"
cd $TEST_DIR

# 3. Build with original code first (baseline)
echo ""
echo "3. Building with original code..."
if docker exec $CONTAINER_NAME bash -c "cd /opt/Cactus && timeout 300 ./simfactory/bin/sim build" 2>/dev/null; then
    echo "   ✅ Original code builds successfully"
    original_builds=true
else
    echo "   ❌ Original code build failed"
    original_builds=false
    exit 1
fi

# 4. Run all tests with original code
echo ""
echo "4. Running all tests with original code..."
mkdir -p original_results
original_passed=0
original_failed=0

while IFS= read -r test_name; do
    echo "   Testing: $test_name"
    if docker exec $CONTAINER_NAME bash -c "cd /opt/Cactus && timeout 180 ./exe/cactus_sim arrangements/$THORN_NAME/test/${test_name}.par" >/dev/null 2>&1; then
        echo "     ✅ $test_name - Original PASSED"
        docker cp $CONTAINER_NAME:/opt/Cactus/${test_name}/ $TEST_DIR/original_results/ 2>/dev/null || echo "     No results to copy"
        ((original_passed++))
    else
        echo "     ❌ $test_name - Original FAILED"
        ((original_failed++))
    fi
done < all_tests.txt

# 5. Deploy generated code and rebuild
echo ""
echo "5. Deploying generated code and rebuilding..."
docker cp $TEST_DIR/GRHydro_Source_generated.cc $CONTAINER_NAME:/opt/Cactus/arrangements/$THORN_NAME/src/GRHydro_Source.cc

if docker exec $CONTAINER_NAME bash -c "cd /opt/Cactus && timeout 300 ./simfactory/bin/sim build" 2>/dev/null; then
    echo "   ✅ Generated code builds successfully"
    generated_builds=true
else
    echo "   ❌ Generated code build failed"
    generated_builds=false
    exit 1
fi

# 6. Run all tests with generated code
echo ""
echo "6. Running all tests with generated code..."
mkdir -p generated_results
generated_passed=0
generated_failed=0

while IFS= read -r test_name; do
    echo "   Testing: $test_name"
    if docker exec $CONTAINER_NAME bash -c "cd /opt/Cactus && timeout 180 ./exe/cactus_sim arrangements/$THORN_NAME/test/${test_name}.par" >/dev/null 2>&1; then
        echo "     ✅ $test_name - Generated PASSED"
        docker cp $CONTAINER_NAME:/opt/Cactus/${test_name}/ $TEST_DIR/generated_results/ 2>/dev/null || echo "     No results to copy"
        ((generated_passed++))
    else
        echo "     ❌ $test_name - Generated FAILED"
        ((generated_failed++))
    fi
done < all_tests.txt

# 7. Restore original code (only if container is not kept)
if [ "$KEEP_CONTAINER" = "false" ]; then
    echo ""
    echo "7. Restoring original code..."
    docker cp $TEST_DIR/GRHydro_Source_original.cc $CONTAINER_NAME:/opt/Cactus/arrangements/$THORN_NAME/src/GRHydro_Source.cc
fi

# 8. Compare results for tests that ran successfully with both versions
echo ""
echo "8. Comparing results..."
cd /Users/bytedance/ET_develop

comparison_results=()
while IFS= read -r test_name; do
    if [ -d "$TEST_DIR/original_results/$test_name" ] && [ -d "$TEST_DIR/generated_results/$test_name" ]; then
        echo "   Comparing: $test_name"
        if python smart_diff_comparison.py "$TEST_DIR/original_results/$test_name" "$TEST_DIR/generated_results/$test_name" >/dev/null 2>&1; then
            echo "     ✅ $test_name - Results MATCH within tolerance"
            comparison_results+=("$test_name:MATCH")
        else
            echo "     ⚠️  $test_name - Results DIFFER beyond tolerance"
            comparison_results+=("$test_name:DIFFER")
        fi
    else
        echo "     ⏭️  $test_name - Skipping (missing results)"
        comparison_results+=("$test_name:SKIP")
    fi
done < all_tests.txt

cd $TEST_DIR

echo ""
echo "=========================================="
echo "COMPREHENSIVE TEST SUMMARY"
echo "=========================================="
echo "Build Results:"
echo "  Original code:   $([ "$original_builds" = true ] && echo "✅ Success" || echo "❌ Failed")"
echo "  Generated code:  $([ "$generated_builds" = true ] && echo "✅ Success" || echo "❌ Failed")"
echo ""
echo "Test Execution Results:"
echo "  Original:  $original_passed passed, $original_failed failed"
echo "  Generated: $generated_passed passed, $generated_failed failed"
echo ""
echo "Numerical Comparison Results:"
for result in "${comparison_results[@]}"; do
    test_name=$(echo "$result" | cut -d: -f1)
    status=$(echo "$result" | cut -d: -f2)
    case $status in
        "MATCH")  echo "  $test_name: ✅ Results match within tolerance" ;;
        "DIFFER") echo "  $test_name: ⚠️  Results differ beyond tolerance" ;;
        "SKIP")   echo "  $test_name: ⏭️  Skipped (missing results)" ;;
    esac
done

echo ""
echo "Results organized in:"
echo "- original_results/ (baseline runs with original code)"
echo "- generated_results/ (test runs with LLM-generated code)"
echo ""
echo "Ready for detailed analysis of individual test differences!"
