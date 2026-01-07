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

#



# Test the simple patches for both failed cases
# Just uses basic Docker commands - no complex infrastructure

set -e  # Exit on any error

CONTAINER_NAME="gr_patch_test"
THORN_NAME="EinsteinInitialData/IDAnalyticBH"
TEST_DIR="/Users/bytedance/ET_develop/GR_example_check"

echo "=========================================="
echo "Testing Simple Patches"
echo "=========================================="

# Function to cleanup on exit
cleanup() {
    echo "Cleaning up container..."
    docker rm -f $CONTAINER_NAME 2>/dev/null || true
}
trap cleanup EXIT

# 1. Start container
echo "1. Starting container..."
docker rm -f $CONTAINER_NAME 2>/dev/null || true
docker run -d --name $CONTAINER_NAME rynge/einsteintoolkit tail -f /dev/null

# Wait for container to be ready
sleep 3

echo "   Container started: $CONTAINER_NAME"

# 1b. Copy required files to container (from container_files_change.md)
echo "1b. Copying required files to container..."
cd /Users/bytedance/ET_develop
docker cp -L Cactus/configs/sim/ThornList $CONTAINER_NAME:/opt/Cactus/configs/sim/ThornList
docker cp -L run_all_tests.sh $CONTAINER_NAME:/opt/Cactus/
docker cp -L test_names.txt $CONTAINER_NAME:/opt/Cactus/
docker cp -L ADMConstraints $CONTAINER_NAME:/opt/Cactus/arrangements/EinsteinAnalysis/ADMConstraints
echo "   Required files copied"
cd $TEST_DIR

# 2. Test Patches for both Misner_standard and BrillLindquist


echo ""
echo "=========================================="
echo "Testing Misner_standard Patch"
echo "=========================================="

# Copy patched code to container
echo "2. Deploying Misner_standard patched code..."
docker cp $TEST_DIR/Misner_standard_generated_simple_patch.c $CONTAINER_NAME:/opt/Cactus/arrangements/$THORN_NAME/src/Misner_standard.c

# Build
echo "3. Building Cactus..."
docker exec $CONTAINER_NAME bash -c "cd /opt/Cactus && timeout 300 ./simfactory/bin/sim build"

if [ $? -eq 0 ]; then
    echo "   ✅ Build SUCCESS"
    
    # Run test_misner
    echo "4. Running test_misner..."
    docker exec $CONTAINER_NAME bash -c "cd /opt/Cactus && timeout 120 ./exe/cactus_sim arrangements/$THORN_NAME/test/test_misner.par"
    
    if [ $? -eq 0 ]; then
        echo "   ✅ Test run SUCCESS"
        
        # Copy results  
        echo "5. Copying results..."
        docker cp $CONTAINER_NAME:/opt/Cactus/test_misner $TEST_DIR/patched_results/misner_standard_patched/ 2>/dev/null || echo "   No output directory created"
        
        # Quick numerical check
        if [ -f "$TEST_DIR/patched_results/misner_standard_patched/grr_max.tl" ] && [ -f "$TEST_DIR/benchmark_results/test_misner/grr_max.tl" ]; then
            echo "6. Quick comparison of grr_max.tl:"
            echo "   Patched:"
            head -3 $TEST_DIR/patched_results/misner_standard_patched/grr_max.tl
            echo "   Benchmark:"
            head -3 $TEST_DIR/benchmark_results/test_misner/grr_max.tl
        fi
        
    else
        echo "   ❌ Test run FAILED"
    fi
else
    echo "   ❌ Build FAILED"
fi

# recover the original code
docker cp $TEST_DIR/Misner_standard_original.c $CONTAINER_NAME:/opt/Cactus/arrangements/$THORN_NAME/src/Misner_standard.c


echo ""
echo "=========================================="
echo "Testing BrillLindquist Patch"
echo "=========================================="

# Copy patched code to container
echo "2. Deploying BrillLindquist patched code..."
docker cp $TEST_DIR/BrillLindquist_generated_simple_patch.c $CONTAINER_NAME:/opt/Cactus/arrangements/$THORN_NAME/src/BrillLindquist.c

# Build
echo "3. Building Cactus..."
docker exec $CONTAINER_NAME bash -c "cd /opt/Cactus && timeout 300 ./simfactory/bin/sim build"

if [ $? -eq 0 ]; then
    echo "   ✅ Build SUCCESS"
    
    # Run test_bl 
    echo "4. Running test_bl..."
    docker exec $CONTAINER_NAME bash -c "cd /opt/Cactus && timeout 120 ./exe/cactus_sim arrangements/$THORN_NAME/test/test_bl.par"
    
    if [ $? -eq 0 ]; then
        echo "   ✅ Test run SUCCESS"
        
        # Copy results  
        echo "5. Copying results..."
        docker cp $CONTAINER_NAME:/opt/Cactus/test_bl $TEST_DIR/patched_results/brill_patched/ 2>/dev/null || echo "   No output directory created"
        
        # Quick numerical check
        if [ -f "$TEST_DIR/patched_results/brill_patched/grr_max.tl" ] && [ -f "$TEST_DIR/benchmark_results/test_bl/grr_max.tl" ]; then
            echo "6. Quick comparison of grr_max.tl:"
            echo "   Patched:"
            head -3 $TEST_DIR/patched_results/brill_patched/grr_max.tl
            echo "   Benchmark:"
            head -3 $TEST_DIR/benchmark_results/test_bl/grr_max.tl
        fi
        
    else
        echo "   ❌ Test run FAILED"
    fi
else
    echo "   ❌ Build FAILED"
fi

# recover the original code
docker cp $TEST_DIR/BrillLindquist_original.c $CONTAINER_NAME:/opt/Cactus/arrangements/$THORN_NAME/src/BrillLindquist.c

echo ""
echo "=========================================="
echo "Patch Test Summary"
echo "=========================================="
echo "BrillLindquist patch: Check patched_results/brill_patched/ directory"
echo "Misner_standard patch: Check patched_results/misner_standard_patched/ directory"
echo ""
echo "Compare with benchmarks in benchmark_results/"
