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
"""
Test script for Docker utilities (basic validation)
"""


import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from ainsteinbench.utils.docker_utils import DockerManager


def test_docker_manager_creation():
    """Test creating DockerManager instance"""
    print("Test: Create DockerManager... ", end='')
    
    docker = DockerManager(
        container_name='test-container',
        image_name='ubuntu:20.04',
        working_dir='/test',
        worker_id=1
    )
    
    assert docker.container_name == 'test-container'
    assert docker.image_name == 'ubuntu:20.04'
    assert docker.working_dir == '/test'
    assert docker.worker_id == 1
    assert docker.container_running == False
    
    print("✅ PASS")
    return True


def test_docker_manager_attributes():
    """Test DockerManager attributes"""
    print("Test: DockerManager attributes... ", end='')
    
    docker = DockerManager('test', 'ubuntu:20.04')
    
    # Check attributes exist
    assert hasattr(docker, 'container_name')
    assert hasattr(docker, 'image_name')
    assert hasattr(docker, 'working_dir')
    assert hasattr(docker, 'container_running')
    assert hasattr(docker, 'logger')
    
    # Check methods exist
    assert hasattr(docker, 'start_container')
    assert hasattr(docker, 'stop_container')
    assert hasattr(docker, 'execute')
    assert hasattr(docker, 'copy_to_container')
    assert hasattr(docker, 'copy_from_container')
    assert hasattr(docker, 'file_exists')
    assert hasattr(docker, 'dir_exists')
    assert hasattr(docker, 'create_dir')
    
    print("✅ PASS")
    return True


def test_environment_import():
    """Test importing Environment class"""
    print("Test: Import Environment... ", end='')
    
    try:
        from ainsteinbench.environment import Environment
        assert Environment is not None
        print("✅ PASS")
        return True
    except ImportError as e:
        print(f"❌ FAIL: {e}")
        return False


def test_environment_creation():
    """Test creating Environment instance (without setup)"""
    print("Test: Create Environment... ", end='')
    
    try:
        from ainsteinbench.environment import Environment
        from ainsteinbench.question import Question
        from ainsteinbench.config import ConfigManager
        import tempfile
        import json
        
        # Create temp config
        with tempfile.TemporaryDirectory() as tmp_dir:
            config_data = {
                "api": {"base_url": "test"},
                "evaluation": {"default_workers": 1},
                "paths": {"data_dir": "data"}
            }
            
            config_file = os.path.join(tmp_dir, "config.json")
            with open(config_file, 'w') as f:
                json.dump(config_data, f)
            
            config = ConfigManager(config_file)
            
            # Create sample question
            question_data = {
                "question_id": "TEST_001",
                "question_type": "einstein_toolkit",
                "description": "Test",
                "content": {
                    "thorn_name": "Test/Thorn",
                    "src_filename": "test.c",
                    "interface": "",
                    "schedule": "",
                    "param": "",
                    "configuration": ""
                },
                "environment": {
                    "env_type": "docker",
                    "docker_image": "test/image",
                    "working_directory": "/test"
                },
                "answer": {"src_code": ""},
                "test": {"test_names": []},
                "scoring_config": {
                    "build_points": 40,
                    "test_run_points": 10,
                    "test_accuracy_points": 50
                }
            }
            
            question = Question.from_dict(question_data)
            
            # Create environment (don't call setup)
            env = Environment(question, config, worker_id=1)
            
            assert env.question == question
            assert env.config == config
            assert env.worker_id == 1
            assert env.docker_manager is None  # Not set up yet
            assert env.is_ready() == False
        
        print("✅ PASS")
        return True
    except Exception as e:
        print(f"❌ FAIL: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_context_manager_interface():
    """Test that DockerManager has context manager interface"""
    print("Test: Context manager interface... ", end='')
    
    docker = DockerManager('test', 'ubuntu:20.04')
    
    # Check __enter__ and __exit__ exist
    assert hasattr(docker, '__enter__')
    assert hasattr(docker, '__exit__')
    
    print("✅ PASS")
    return True


def main():
    """Run all tests"""
    print("\n" + "="*60)
    print("Docker & Environment Utilities Tests")
    print("="*60 + "\n")
    
    tests = [
        test_docker_manager_creation,
        test_docker_manager_attributes,
        test_context_manager_interface,
        test_environment_import,
        test_environment_creation,
    ]
    
    results = []
    for test in tests:
        try:
            result = test()
            results.append(result)
        except Exception as e:
            print(f"❌ FAIL - Exception: {e}")
            import traceback
            traceback.print_exc()
            results.append(False)
    
    print("\n" + "="*60)
    print("SUMMARY")
    print("="*60)
    
    passed = sum(results)
    total = len(results)
    
    print(f"Passed: {passed}/{total}")
    
    if passed == total:
        print("\n🎉 All tests passed!")
        return 0
    else:
        print(f"\n⚠️  {total - passed} test(s) failed")
        return 1


if __name__ == "__main__":
    sys.exit(main())

