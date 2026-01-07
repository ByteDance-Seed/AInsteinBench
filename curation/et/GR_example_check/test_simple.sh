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




# Simple GR example tester
# Just uses basic Docker commands - no complex infrastructure

set -e  # Exit on any error

CONTAINER_NAME="gr_simple_test"
THORN_NAME="EinsteinInitialData/IDAnalyticBH"
TEST_DIR="/Users/bytedance/ET_develop/GR_example_check"

echo "=========================================="
echo "Simple GR Example Test"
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

# 2. Test Misner case (should pass)
echo ""
echo "=========================================="
echo "Testing Misner_multiple.c (Expected: PASS)"
echo "=========================================="

# Copy generated code to container
echo "2. Deploying Misner generated code..."
docker cp $TEST_DIR/Misner_multiple_generated.c $CONTAINER_NAME:/opt/Cactus/arrangements/$THORN_NAME/src/Misner_multiple.c

# Build
echo "3. Building Cactus (this may take a few minutes, streaming output)..."
docker exec $CONTAINER_NAME bash -c "cd /opt/Cactus && timeout 300 ./simfactory/bin/sim build"

if [ $? -eq 0 ]; then
    echo "   ✅ Build SUCCESS"
    
    # Run a simple test
    echo "4. Running test_misner..."
    docker exec $CONTAINER_NAME bash -c "cd /opt/Cactus && timeout 120 ./exe/cactus_sim arrangements/$THORN_NAME/test/test_misner.par"
    
    if [ $? -eq 0 ]; then
        echo "   ✅ Test run SUCCESS"
        
        # Copy results
        echo "5. Copying results..."
        docker cp $CONTAINER_NAME:/opt/Cactus/test_misner $TEST_DIR/misner_results/ 2>/dev/null || echo "   No output directory created"
        
    else
        echo "   ❌ Test run FAILED"
    fi
else
    echo "   ❌ Build FAILED"
fi

# recover the original code
docker cp $TEST_DIR/Misner_multiple_original.c $CONTAINER_NAME:/opt/Cactus/arrangements/$THORN_NAME/src/Misner_multiple.c

echo ""
echo "=========================================="
echo "Testing BrillLindquist.c (Expected: FAIL)"
echo "=========================================="

# Copy generated code to container
echo "2. Deploying BrillLindquist generated code..."
docker cp $TEST_DIR/BrillLindquist_generated.c $CONTAINER_NAME:/opt/Cactus/arrangements/$THORN_NAME/src/BrillLindquist.c

# Build
echo "3. Building Cactus..."
docker exec $CONTAINER_NAME bash -c "cd /opt/Cactus && timeout 300 ./simfactory/bin/sim build"

if [ $? -eq 0 ]; then
    echo "   ✅ Build SUCCESS"
    
    # Run test_bl (this should fail)
    echo "4. Running test_bl..."
    docker exec $CONTAINER_NAME bash -c "cd /opt/Cactus && timeout 120 ./exe/cactus_sim arrangements/$THORN_NAME/test/test_bl.par"
    
    if [ $? -eq 0 ]; then
        echo "   ✅ Test run SUCCESS"
        
        # Copy results  
        echo "5. Copying results..."
        docker cp $CONTAINER_NAME:/opt/Cactus/test_bl $TEST_DIR/brill_results/ 2>/dev/null || echo "   No output directory created"
        
        # Quick numerical check - compare a key file with benchmark
        if [ -f "$TEST_DIR/brill_results/grr_max.tl" ] && [ -f "/Users/bytedance/ET_develop/Cactus/arrangements/$THORN_NAME/test/test_bl/grr_max.tl" ]; then
            echo "6. Quick comparison of grr_max.tl:"
            echo "   Generated:"
            head -3 $TEST_DIR/brill_results/grr_max.tl
            echo "   Expected:"
            head -3 /Users/bytedance/ET_develop/Cactus/arrangements/$THORN_NAME/test/test_bl/grr_max.tl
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
echo "Testing Misner_standard.c (Expected: FAIL)"
echo "=========================================="

# Copy generated code to container
echo "2. Deploying Misner_standard generated code..."
docker cp $TEST_DIR/Misner_standard_generated.c $CONTAINER_NAME:/opt/Cactus/arrangements/$THORN_NAME/src/Misner_standard.c

# Build
echo "3. Building Cactus..."
docker exec $CONTAINER_NAME bash -c "cd /opt/Cactus && timeout 300 ./simfactory/bin/sim build"

if [ $? -eq 0 ]; then
    echo "   ✅ Build SUCCESS"
    
    # Run test_misner (this should fail numerically) 
    echo "4. Running test_misner..."
    docker exec $CONTAINER_NAME bash -c "cd /opt/Cactus && timeout 120 ./exe/cactus_sim arrangements/$THORN_NAME/test/test_misner.par"
    
    if [ $? -eq 0 ]; then
        echo "   ✅ Test run SUCCESS"
        
        # Copy results  
        echo "5. Copying results..."
        docker cp $CONTAINER_NAME:/opt/Cactus/test_misner $TEST_DIR/misner_standard_results/ 2>/dev/null || echo "   No output directory created"
        
        # Quick numerical check - compare a key file with benchmark
        if [ -f "$TEST_DIR/misner_standard_results/grr_max.tl" ] && [ -f "/Users/bytedance/ET_develop/Cactus/arrangements/$THORN_NAME/test/test_misner/grr_max.tl" ]; then
            echo "6. Quick comparison of grr_max.tl:"
            echo "   Generated:"
            head -3 $TEST_DIR/misner_standard_results/grr_max.tl
            echo "   Expected:"
            head -3 /Users/bytedance/ET_develop/Cactus/arrangements/$THORN_NAME/test/test_misner/grr_max.tl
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
echo "Test Summary"
echo "=========================================="
echo "Misner_multiple case: Check misner_results/ directory"
echo "BrillLindquist case: Check brill_results/ directory"
echo "Misner_standard case: Check misner_standard_results/ directory"
echo ""
echo "Expected results:"
echo "- Misner_multiple: Should build and run successfully"  
echo "- BrillLindquist: Should build but produce different numerical results"
echo "- Misner_standard: Should build but produce different numerical results"
