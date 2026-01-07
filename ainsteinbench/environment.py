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
Environment management for AInsteinBench

This module provides classes for setting up and managing evaluation environments.
"""


import os
import logging
from typing import Dict, Any, Optional, List
from pathlib import Path

from .utils.docker_utils import DockerManager


class Environment:
    """
    Base class for managing evaluation environments.
    
    This class handles setting up Docker containers and preparing the
    environment for question evaluation.
    
    Attributes:
        question: The Question object
        config_manager: ConfigManager instance
        docker_manager: DockerManager instance
        worker_id: Optional worker ID
    """
    
    def __init__(
        self,
        question,
        config_manager,
        worker_id: Optional[int] = None
    ):
        """
        Initialize Environment.
        
        Args:
            question: Question object to evaluate
            config_manager: ConfigManager instance
            worker_id: Optional worker ID for parallel execution
        """
        self.question = question
        self.config = config_manager
        self.worker_id = worker_id
        self.docker_manager = None
        self.logger = logging.getLogger('ainsteinbench.environment')
        self._setup_complete = False
    
    def _log(self, message: str, level: str = "info"):
        """Log message with optional worker prefix."""
        if self.worker_id is not None:
            message = f"[Worker {self.worker_id}] {message}"
        
        log_func = getattr(self.logger, level.lower(), self.logger.info)
        log_func(message)
    
    def setup(self) -> bool:
        """
        Setup the evaluation environment.
        
        This method should be overridden by subclasses to implement
        type-specific environment setup.
        
        Returns:
            True if setup successful, False otherwise
        """
        # Create Docker manager
        env_config = self.question.environment
        
        # Generate container name
        container_name = self._generate_container_name()
        
        # Create Docker manager
        self.docker_manager = DockerManager(
            container_name=container_name,
            image_name=env_config['docker_image'],
            working_dir=env_config['working_directory'],
            worker_id=self.worker_id
        )
        
        # Start container
        if not self.docker_manager.start_container():
            self._log("Failed to start Docker container", "error")
            return False
        
        # Run setup commands
        setup_commands = env_config.get('setup_commands', [])
        for cmd in setup_commands:
            self._log(f"Running setup command: {cmd}")
            returncode, stdout, stderr = self.docker_manager.execute(cmd)
            if returncode != 0:
                self._log(f"Setup command failed: {stderr}", "error")
                return False
        
        # Type-specific setup
        if not self._type_specific_setup():
            return False
        
        self._setup_complete = True
        return True
    
    def _generate_container_name(self) -> str:
        """
        Generate container name.
        
        Returns:
            Container name string
        """
        question_id = self.question.question_id.replace('/', '_').replace(' ', '_')
        if self.worker_id is not None:
            return f"ainsteinbench_{question_id}_worker_{self.worker_id}"
        return f"ainsteinbench_{question_id}"
    
    def _type_specific_setup(self) -> bool:
        """
        Perform type-specific setup.
        
        This method should be overridden by subclasses.
        
        Returns:
            True if successful, False otherwise
        """
        # Default: no additional setup
        return True
    
    def cleanup(self):
        """Clean up the environment."""
        if self.docker_manager:
            self.docker_manager.stop_container()
        self._setup_complete = False
    
    def is_ready(self) -> bool:
        """
        Check if environment is ready for evaluation.
        
        Returns:
            True if ready, False otherwise
        """
        return self._setup_complete and self.docker_manager is not None
    
    def __enter__(self):
        """Context manager entry."""
        self.setup()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.cleanup()


