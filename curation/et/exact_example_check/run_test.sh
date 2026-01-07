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




# Single test script for Exact thorn gauge function
# Produces benchmark_schwarzschild_results/ and generated_schwarzschild_results/
# Usage: ./run_test.sh [--keep-container]

set -e  # Exit on any error

CONTAINER_NAME="exact_test"
THORN_NAME="EinsteinInitialData/Exact"
TEST_DIR="/Users/bytedance/ET_develop/exact_example_check"
KEEP_CONTAINER=false

# Parse command line arguments
if [ "$1" = "--keep-container" ]; then
    KEEP_CONTAINER=true
    echo "Container will be kept for debugging"
fi

echo "=========================================="
echo "Exact Thorn Gauge Test"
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

# 1. Copy benchmark results (no running needed)
echo "1. Setting up benchmark results..."
if [ ! -d "benchmark_schwarzschild_results" ]; then
    mkdir -p benchmark_schwarzschild_results
    cp -r /Users/bytedance/ET_develop/Cactus/repos/einsteininitialdata/Exact/test/Schwarzschild_EF/* benchmark_schwarzschild_results/
    echo "   ✅ Benchmark results copied"
else
    echo "   ✅ Benchmark results already exist"
fi

# 2. Start container for generated code testing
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

# 4. Deploy generated code and test
echo ""
echo "4. Testing generated gauge.F code..."
docker cp $TEST_DIR/gauge_generated.F $CONTAINER_NAME:/opt/Cactus/arrangements/$THORN_NAME/src/gauge.F

# Build
echo "5. Building Cactus with generated code..."
docker exec $CONTAINER_NAME bash -c "cd /opt/Cactus && timeout 300 ./simfactory/bin/sim build"

if [ $? -eq 0 ]; then
    echo "   ✅ Build SUCCESS"
    
    # Run Schwarzschild_EF test (expected to fail but produce partial results)
    echo "6. Running Schwarzschild_EF test..."
    docker exec $CONTAINER_NAME bash -c "cd /opt/Cactus && timeout 120 ./exe/cactus_sim arrangements/$THORN_NAME/test/Schwarzschild_EF.par" || echo "   Expected crash occurred"
    
    # Copy results (even partial ones)
    echo "7. Copying generated results..."
    rm -rf generated_schwarzschild_results
    docker cp $CONTAINER_NAME:/opt/Cactus/Schwarzschild_EF generated_schwarzschild_results/ 2>/dev/null || echo "   No output directory created"
    
    if [ -d generated_schwarzschild_results ]; then
        echo "   ✅ Generated results saved"
    else
        echo "   ❌ No generated results to save"
    fi
    
else
    echo "   ❌ Build FAILED with generated code"
fi

echo ""
echo "=========================================="
echo "Test Complete"
echo "=========================================="
echo "Results produced:"
echo "- benchmark_schwarzschild_results/ (reference data)"
echo "- generated_schwarzschild_results/ (test data with partial output before crash)"
echo ""
echo "Ready for comparison analysis!"