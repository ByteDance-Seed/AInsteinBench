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
"""
Unit tests for ConfigManager
"""



import pytest
import json
import os
import tempfile
from pathlib import Path
from ainsteinbench.config import ConfigManager, load_config


class TestConfigManagerBasic:
    """Test basic ConfigManager functionality"""
    
    def test_load_valid_config(self, tmp_path):
        """Test loading a valid configuration file"""
        config_data = {
            "api": {"base_url": "https://api.example.com"},
            "evaluation": {"default_workers": 4},
            "paths": {"data_dir": "data"}
        }
        
        config_file = tmp_path / "config.json"
        with open(config_file, 'w') as f:
            json.dump(config_data, f)
        
        config = ConfigManager(str(config_file))
        assert config.config == config_data
    
    def test_load_nonexistent_file(self):
        """Test that loading nonexistent file raises error"""
        with pytest.raises(FileNotFoundError, match="Configuration file not found"):
            ConfigManager("nonexistent_config.json")
    
    def test_load_invalid_json(self, tmp_path):
        """Test that invalid JSON raises error"""
        config_file = tmp_path / "invalid.json"
        with open(config_file, 'w') as f:
            f.write("{invalid json")
        
        with pytest.raises(ValueError, match="Invalid JSON"):
            ConfigManager(str(config_file))
    
    def test_missing_required_section(self, tmp_path):
        """Test that missing required sections are caught"""
        config_data = {
            "api": {"base_url": "https://api.example.com"},
            # Missing 'evaluation' and 'paths'
        }
        
        config_file = tmp_path / "config.json"
        with open(config_file, 'w') as f:
            json.dump(config_data, f)
        
        with pytest.raises(ValueError, match="missing required sections"):
            ConfigManager(str(config_file))


class TestConfigManagerGetters:
    """Test ConfigManager getter methods"""
    
    @pytest.fixture
    def config(self, tmp_path):
        """Create a test configuration"""
        config_data = {
            "api": {
                "base_url": "https://api.example.com",
                "timeout": 300,
                "nested": {
                    "deep": {
                        "value": 42
                    }
                }
            },
            "evaluation": {"default_workers": 4},
            "paths": {"data_dir": "data"}
        }
        
        config_file = tmp_path / "config.json"
        with open(config_file, 'w') as f:
            json.dump(config_data, f)
        
        return ConfigManager(str(config_file))
    
    def test_get_top_level(self, config):
        """Test getting top-level values"""
        api_section = config.get('api')
        assert isinstance(api_section, dict)
        assert 'base_url' in api_section
    
    def test_get_nested_dot_notation(self, config):
        """Test getting nested values with dot notation"""
        url = config.get('api.base_url')
        assert url == "https://api.example.com"
        
        timeout = config.get('api.timeout')
        assert timeout == 300
    
    def test_get_deeply_nested(self, config):
        """Test getting deeply nested values"""
        value = config.get('api.nested.deep.value')
        assert value == 42
    
    def test_get_nonexistent_with_default(self, config):
        """Test getting nonexistent key returns default"""
        result = config.get('nonexistent.key', 'default')
        assert result == 'default'
    
    def test_get_nonexistent_without_default(self, config):
        """Test getting nonexistent key without default returns None"""
        result = config.get('nonexistent.key')
        assert result is None
    
    def test_get_section(self, config):
        """Test get_section method"""
        api_section = config.get_section('api')
        assert isinstance(api_section, dict)
        assert 'base_url' in api_section
        
        missing_section = config.get_section('nonexistent')
        assert missing_section == {}
    
    def test_has_existing_key(self, config):
        """Test has() method with existing key"""
        assert config.has('api.base_url') is True
        assert config.has('api.nested.deep.value') is True
    
    def test_has_nonexistent_key(self, config):
        """Test has() method with nonexistent key"""
        assert config.has('nonexistent.key') is False


class TestConfigManagerSetters:
    """Test ConfigManager setter methods"""
    
    @pytest.fixture
    def config(self, tmp_path):
        """Create a test configuration"""
        config_data = {
            "api": {"base_url": "https://api.example.com"},
            "evaluation": {"default_workers": 4},
            "paths": {"data_dir": "data"}
        }
        
        config_file = tmp_path / "config.json"
        with open(config_file, 'w') as f:
            json.dump(config_data, f)
        
        return ConfigManager(str(config_file))
    
    def test_set_top_level(self, config):
        """Test setting top-level value"""
        config.set('new_section', {'key': 'value'})
        assert config.get('new_section') == {'key': 'value'}
    
    def test_set_nested_existing(self, config):
        """Test setting nested value in existing section"""
        config.set('api.new_key', 'new_value')
        assert config.get('api.new_key') == 'new_value'
    
    def test_set_nested_new_section(self, config):
        """Test setting nested value creating new sections"""
        config.set('new.nested.key', 'value')
        assert config.get('new.nested.key') == 'value'
    
    def test_set_deeply_nested(self, config):
        """Test setting deeply nested value"""
        config.set('a.b.c.d.e', 'deep_value')
        assert config.get('a.b.c.d.e') == 'deep_value'


class TestConfigManagerEnvVars:
    """Test environment variable expansion"""
    
    def test_env_var_expansion(self, tmp_path):
        """Test that environment variables are expanded"""
        os.environ['TEST_VAR'] = 'test_value'
        
        config_data = {
            "api": {
                "key": "${TEST_VAR}",
                "url": "https://${TEST_VAR}.example.com"
            },
            "evaluation": {"default_workers": 4},
            "paths": {"data_dir": "data"}
        }
        
        config_file = tmp_path / "config.json"
        with open(config_file, 'w') as f:
            json.dump(config_data, f)
        
        config = ConfigManager(str(config_file))
        
        assert config.get('api.key') == 'test_value'
        assert config.get('api.url') == 'https://test_value.example.com'
        
        # Cleanup
        del os.environ['TEST_VAR']
    
    def test_missing_env_var_kept(self, tmp_path):
        """Test that missing env vars are kept as-is"""
        config_data = {
            "api": {"key": "${NONEXISTENT_VAR}"},
            "evaluation": {"default_workers": 4},
            "paths": {"data_dir": "data"}
        }
        
        config_file = tmp_path / "config.json"
        with open(config_file, 'w') as f:
            json.dump(config_data, f)
        
        config = ConfigManager(str(config_file))
        
        # Should keep original ${NONEXISTENT_VAR}
        assert config.get('api.key') == '${NONEXISTENT_VAR}'
    
    def test_env_var_in_nested_dict(self, tmp_path):
        """Test env var expansion in nested structures"""
        os.environ['TEST_NESTED'] = 'nested_value'
        
        config_data = {
            "api": {
                "nested": {
                    "key": "${TEST_NESTED}"
                }
            },
            "evaluation": {"default_workers": 4},
            "paths": {"data_dir": "data"}
        }
        
        config_file = tmp_path / "config.json"
        with open(config_file, 'w') as f:
            json.dump(config_data, f)
        
        config = ConfigManager(str(config_file))
        
        assert config.get('api.nested.key') == 'nested_value'
        
        # Cleanup
        del os.environ['TEST_NESTED']


class TestConfigManagerSave:
    """Test ConfigManager save functionality"""
    
    def test_save_to_original_path(self, tmp_path):
        """Test saving to original config path"""
        config_data = {
            "api": {"base_url": "https://api.example.com"},
            "evaluation": {"default_workers": 4},
            "paths": {"data_dir": "data"}
        }
        
        config_file = tmp_path / "config.json"
        with open(config_file, 'w') as f:
            json.dump(config_data, f)
        
        config = ConfigManager(str(config_file))
        config.set('api.new_key', 'new_value')
        config.save()
        
        # Reload and verify
        with open(config_file, 'r') as f:
            saved_data = json.load(f)
        
        assert saved_data['api']['new_key'] == 'new_value'
    
    def test_save_to_new_path(self, tmp_path):
        """Test saving to a new path"""
        config_data = {
            "api": {"base_url": "https://api.example.com"},
            "evaluation": {"default_workers": 4},
            "paths": {"data_dir": "data"}
        }
        
        config_file = tmp_path / "config.json"
        new_file = tmp_path / "new_config.json"
        
        with open(config_file, 'w') as f:
            json.dump(config_data, f)
        
        config = ConfigManager(str(config_file))
        config.set('api.new_key', 'new_value')
        config.save(str(new_file))
        
        # Verify new file exists and has correct data
        assert new_file.exists()
        
        with open(new_file, 'r') as f:
            saved_data = json.load(f)
        
        assert saved_data['api']['new_key'] == 'new_value'


class TestConfigManagerMisc:
    """Test miscellaneous ConfigManager functionality"""
    
    @pytest.fixture
    def config(self, tmp_path):
        """Create a test configuration"""
        config_data = {
            "api": {"base_url": "https://api.example.com"},
            "evaluation": {"default_workers": 4},
            "paths": {"data_dir": "data"}
        }
        
        config_file = tmp_path / "config.json"
        with open(config_file, 'w') as f:
            json.dump(config_data, f)
        
        return ConfigManager(str(config_file))
    
    def test_to_dict(self, config):
        """Test to_dict() method"""
        config_dict = config.to_dict()
        assert isinstance(config_dict, dict)
        assert 'api' in config_dict
        assert 'evaluation' in config_dict
        assert 'paths' in config_dict
    
    def test_repr(self, config):
        """Test __repr__ method"""
        repr_str = repr(config)
        assert 'ConfigManager' in repr_str
        assert 'api' in repr_str
    
    def test_str(self, config):
        """Test __str__ method"""
        str_repr = str(config)
        assert 'Config' in str_repr
        assert '3 sections' in str_repr


class TestLoadConfigFunction:
    """Test load_config convenience function"""
    
    def test_load_config_function(self, tmp_path):
        """Test load_config convenience function"""
        config_data = {
            "api": {"base_url": "https://api.example.com"},
            "evaluation": {"default_workers": 4},
            "paths": {"data_dir": "data"}
        }
        
        config_file = tmp_path / "config.json"
        with open(config_file, 'w') as f:
            json.dump(config_data, f)
        
        config = load_config(str(config_file))
        
        assert isinstance(config, ConfigManager)
        assert config.get('api.base_url') == "https://api.example.com"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])


