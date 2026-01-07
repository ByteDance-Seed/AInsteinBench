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
Simple test script for ConfigManager (without pytest dependency)
"""


import sys
import os
import json
import tempfile
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from ainsteinbench.config import ConfigManager, load_config


def test_load_valid_config():
    """Test loading a valid configuration"""
    print("Test: Load valid config... ", end='')
    
    with tempfile.TemporaryDirectory() as tmp_dir:
        config_data = {
            "api": {"base_url": "https://api.example.com", "timeout": 300},
            "evaluation": {"default_workers": 4},
            "paths": {"data_dir": "data"}
        }
        
        config_file = os.path.join(tmp_dir, "config.json")
        with open(config_file, 'w') as f:
            json.dump(config_data, f)
        
        config = ConfigManager(config_file)
        assert config.get('api.base_url') == "https://api.example.com"
        assert config.get('api.timeout') == 300
        
    print("✅ PASS")
    return True


def test_dot_notation():
    """Test dot notation access"""
    print("Test: Dot notation... ", end='')
    
    with tempfile.TemporaryDirectory() as tmp_dir:
        config_data = {
            "api": {"nested": {"deep": {"value": 42}}},
            "evaluation": {"default_workers": 4},
            "paths": {"data_dir": "data"}
        }
        
        config_file = os.path.join(tmp_dir, "config.json")
        with open(config_file, 'w') as f:
            json.dump(config_data, f)
        
        config = ConfigManager(config_file)
        assert config.get('api.nested.deep.value') == 42
        assert config.get('nonexistent.key', 'default') == 'default'
        
    print("✅ PASS")
    return True


def test_env_var_expansion():
    """Test environment variable expansion"""
    print("Test: Environment variable expansion... ", end='')
    
    os.environ['TEST_VAR'] = 'test_value'
    
    with tempfile.TemporaryDirectory() as tmp_dir:
        config_data = {
            "api": {"key": "${TEST_VAR}"},
            "evaluation": {"default_workers": 4},
            "paths": {"data_dir": "data"}
        }
        
        config_file = os.path.join(tmp_dir, "config.json")
        with open(config_file, 'w') as f:
            json.dump(config_data, f)
        
        config = ConfigManager(config_file)
        assert config.get('api.key') == 'test_value'
    
    del os.environ['TEST_VAR']
    print("✅ PASS")
    return True


def test_set_and_save():
    """Test setting values and saving"""
    print("Test: Set and save... ", end='')
    
    with tempfile.TemporaryDirectory() as tmp_dir:
        config_data = {
            "api": {"base_url": "https://api.example.com"},
            "evaluation": {"default_workers": 4},
            "paths": {"data_dir": "data"}
        }
        
        config_file = os.path.join(tmp_dir, "config.json")
        with open(config_file, 'w') as f:
            json.dump(config_data, f)
        
        config = ConfigManager(config_file)
        config.set('api.new_key', 'new_value')
        config.set('new.nested.key', 42)
        
        assert config.get('api.new_key') == 'new_value'
        assert config.get('new.nested.key') == 42
        
        # Save and reload
        config.save()
        config2 = ConfigManager(config_file)
        assert config2.get('api.new_key') == 'new_value'
        
    print("✅ PASS")
    return True


def test_has_method():
    """Test has() method"""
    print("Test: has() method... ", end='')
    
    with tempfile.TemporaryDirectory() as tmp_dir:
        config_data = {
            "api": {"base_url": "https://api.example.com"},
            "evaluation": {"default_workers": 4},
            "paths": {"data_dir": "data"}
        }
        
        config_file = os.path.join(tmp_dir, "config.json")
        with open(config_file, 'w') as f:
            json.dump(config_data, f)
        
        config = ConfigManager(config_file)
        assert config.has('api.base_url') is True
        assert config.has('nonexistent.key') is False
        
    print("✅ PASS")
    return True


def test_missing_required_section():
    """Test error on missing required section"""
    print("Test: Missing required section error... ", end='')
    
    with tempfile.TemporaryDirectory() as tmp_dir:
        config_data = {
            "api": {"base_url": "https://api.example.com"},
            # Missing 'evaluation' and 'paths'
        }
        
        config_file = os.path.join(tmp_dir, "config.json")
        with open(config_file, 'w') as f:
            json.dump(config_data, f)
        
        try:
            config = ConfigManager(config_file)
            print("❌ FAIL - Should have raised error")
            return False
        except ValueError as e:
            if "missing required sections" in str(e):
                print("✅ PASS")
                return True
            else:
                print(f"❌ FAIL - Wrong error: {e}")
                return False


def test_real_config():
    """Test loading the actual config.json"""
    print("Test: Load real config.json... ", end='')
    
    # Get path to real config
    script_dir = os.path.dirname(os.path.abspath(__file__))
    config_file = os.path.join(script_dir, '..', 'config.json')
    
    if not os.path.exists(config_file):
        print("⚠️  SKIP - config.json not found")
        return True
    
    try:
        config = ConfigManager(config_file)
        
        # Check some expected values
        assert config.has('api')
        assert config.has('evaluation')
        assert config.has('paths')
        assert config.has('et')
        assert config.has('msb')
        assert config.has('logging')
        
        # Check specific values
        assert config.get('evaluation.default_workers') == 4
        assert config.get('et.scoring.build_points') == 40
        
        print("✅ PASS")
        return True
    except Exception as e:
        print(f"❌ FAIL - {e}")
        return False


def main():
    """Run all tests"""
    print("\n" + "="*60)
    print("ConfigManager Tests")
    print("="*60 + "\n")
    
    tests = [
        test_load_valid_config,
        test_dot_notation,
        test_env_var_expansion,
        test_set_and_save,
        test_has_method,
        test_missing_required_section,
        test_real_config,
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


