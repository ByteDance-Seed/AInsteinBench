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
Configuration management for AInsteinBench

This module provides the ConfigManager class for loading and managing
configuration from JSON files.
"""


import os
import json
from typing import Any, Optional, Dict
from pathlib import Path


class ConfigManager:
    """
    Manage configuration loading and validation.
    
    The ConfigManager loads configuration from a JSON file and provides
    convenient access to nested configuration values using dot notation.
    It also supports environment variable substitution.
    
    Example:
        >>> config = ConfigManager('config.json')
        >>> api_url = config.get('api.base_url')
        >>> default_value = config.get('missing.key', 'default')
    
    Attributes:
        config_path (str): Path to the configuration file
        config (dict): Loaded configuration dictionary
    """
    
    # Required top-level sections in config
    REQUIRED_SECTIONS = {
        'api',
        'evaluation',
        'paths'
    }
    
    def __init__(self, config_path: str = "config.json"):
        """
        Initialize ConfigManager and load configuration.
        
        Args:
            config_path: Path to the configuration JSON file
            
        Raises:
            FileNotFoundError: If configuration file doesn't exist
            ValueError: If configuration is invalid
        """
        self.config_path = config_path
        self.config = self._load_config()
        self._validate_config()
        self._expand_env_vars()
    
    def _load_config(self) -> Dict[str, Any]:
        """
        Load configuration from JSON file.
        
        Returns:
            Dictionary containing configuration
            
        Raises:
            FileNotFoundError: If config file doesn't exist
            ValueError: If JSON is invalid
        """
        if not os.path.exists(self.config_path):
            raise FileNotFoundError(
                f"Configuration file not found: {self.config_path}"
            )
        
        try:
            with open(self.config_path, 'r') as f:
                config = json.load(f)
            return config
        except json.JSONDecodeError as e:
            raise ValueError(
                f"Invalid JSON in configuration file '{self.config_path}': {e}"
            )
        except Exception as e:
            raise ValueError(
                f"Error loading configuration file '{self.config_path}': {e}"
            )
    
    def _validate_config(self):
        """
        Validate that required configuration sections exist.
        
        Raises:
            ValueError: If required sections are missing
        """
        missing_sections = self.REQUIRED_SECTIONS - set(self.config.keys())
        if missing_sections:
            raise ValueError(
                f"Configuration missing required sections: "
                f"{', '.join(sorted(missing_sections))}"
            )
    
    def _expand_env_vars(self):
        """
        Recursively expand environment variables in config values.
        
        Supports ${VAR_NAME} syntax. Variables that don't exist are left as-is.
        """
        self.config = self._expand_dict(self.config)
    
    def _expand_dict(self, obj: Any) -> Any:
        """
        Recursively expand environment variables in nested structures.
        
        Args:
            obj: Object to expand (dict, list, str, or other)
            
        Returns:
            Object with environment variables expanded
        """
        if isinstance(obj, dict):
            return {k: self._expand_dict(v) for k, v in obj.items()}
        elif isinstance(obj, list):
            return [self._expand_dict(item) for item in obj]
        elif isinstance(obj, str):
            return self._expand_string(obj)
        else:
            return obj
    
    def _expand_string(self, value: str) -> str:
        """
        Expand environment variables in a string.
        
        Supports ${VAR_NAME} syntax. If the variable doesn't exist,
        the original ${VAR_NAME} is kept.
        
        Args:
            value: String potentially containing ${VAR_NAME}
            
        Returns:
            String with environment variables expanded
        """
        import re
        
        def replace_var(match):
            var_name = match.group(1)
            return os.environ.get(var_name, match.group(0))
        
        return re.sub(r'\$\{([^}]+)\}', replace_var, value)
    
    def get(self, key: str, default: Any = None) -> Any:
        """
        Get configuration value using dot notation.
        
        Supports nested access like 'api.base_url' or 'et.docker.image_name'.
        
        Args:
            key: Configuration key (supports dot notation)
            default: Default value if key doesn't exist
            
        Returns:
            Configuration value or default
            
        Example:
            >>> config.get('api.base_url')
            'https://api.example.com'
            >>> config.get('missing.key', 'default')
            'default'
        """
        keys = key.split('.')
        value = self.config
        
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default
        
        return value
    
    def get_section(self, section: str) -> Dict[str, Any]:
        """
        Get an entire configuration section.
        
        Args:
            section: Top-level section name
            
        Returns:
            Dictionary containing the section, or empty dict if not found
        """
        return self.config.get(section, {})
    
    def has(self, key: str) -> bool:
        """
        Check if a configuration key exists.
        
        Args:
            key: Configuration key (supports dot notation)
            
        Returns:
            True if key exists, False otherwise
        """
        return self.get(key) is not None
    
    def set(self, key: str, value: Any):
        """
        Set a configuration value using dot notation.
        
        Creates nested dictionaries as needed.
        
        Args:
            key: Configuration key (supports dot notation)
            value: Value to set
        """
        keys = key.split('.')
        current = self.config
        
        # Navigate/create nested dicts up to the last key
        for k in keys[:-1]:
            if k not in current or not isinstance(current[k], dict):
                current[k] = {}
            current = current[k]
        
        # Set the final value
        current[keys[-1]] = value
    
    def save(self, path: Optional[str] = None):
        """
        Save configuration to a JSON file.
        
        Args:
            path: Path to save to (default: original config_path)
        """
        save_path = path or self.config_path
        
        with open(save_path, 'w') as f:
            json.dump(self.config, f, indent=2)
    
    def to_dict(self) -> Dict[str, Any]:
        """
        Get the full configuration as a dictionary.
        
        Returns:
            Dictionary containing all configuration
        """
        return self.config.copy()
    
    def __repr__(self) -> str:
        """String representation for debugging."""
        return f"ConfigManager(path='{self.config_path}', sections={list(self.config.keys())})"
    
    def __str__(self) -> str:
        """Human-readable string representation."""
        return f"Config from {self.config_path} with {len(self.config)} sections"


def load_config(config_path: str = "config.json") -> ConfigManager:
    """
    Convenience function to load configuration.
    
    Args:
        config_path: Path to configuration file
        
    Returns:
        ConfigManager instance
    """
    return ConfigManager(config_path)


