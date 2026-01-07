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
Einstein Toolkit specific environment setup
"""


import os
from typing import Optional

from ainsteinbench.environment import Environment


class ETEnvironment(Environment):
    """
    Environment setup for Einstein Toolkit questions.
    
    This class handles the specific setup needed for ET evaluation,
    including copying thornlists, setting up directories, and preparing
    the Cactus build environment.
    """
    
    def _type_specific_setup(self) -> bool:
        """
        Perform ET-specific environment setup.
        
        Returns:
            True if successful, False otherwise
        """
        self._log("Setting up Einstein Toolkit environment")
        
        # Get ET configuration
        et_config = self.config.get_section('et')
        
        # Setup directories
        if not self._setup_directories():
            return False
        
        # Copy necessary files (if specified in question environment)
        env_config = self.question.environment
        if 'file_mappings' in env_config:
            if not self._copy_files(env_config['file_mappings']):
                return False
        
        # Set permissions for scripts
        if not self._setup_permissions():
            return False
        
        self._log("ET environment setup complete")
        return True
    
    def _setup_directories(self) -> bool:
        """
        Create necessary directories in the container.
        
        Returns:
            True if successful, False otherwise
        """
        directories = [
            '/opt/Cactus/log_files',
            '/opt/Cactus/configs/sim'
        ]
        
        for directory in directories:
            if not self.docker_manager.create_dir(directory):
                self._log(f"Failed to create directory: {directory}", "error")
                return False
        
        return True
    
    def _copy_files(self, file_mappings: list) -> bool:
        """
        Copy files specified in the question to the container.
        
        Args:
            file_mappings: List of [host_path, container_path] pairs
            
        Returns:
            True if successful, False otherwise
        """
        for host_path, container_path in file_mappings:
            if os.path.exists(host_path):
                if not self.docker_manager.copy_to_container(host_path, container_path):
                    self._log(f"Failed to copy {host_path}", "warning")
                    # Continue anyway
            else:
                self._log(f"File not found: {host_path}", "warning")
        
        return True
    
    def _setup_permissions(self) -> bool:
        """
        Set up file permissions for scripts.
        
        Returns:
            True if successful, False otherwise
        """
        # Make run_all_tests.sh executable if it exists
        if self.docker_manager.file_exists('/opt/Cactus/run_all_tests.sh'):
            returncode, stdout, stderr = self.docker_manager.execute(
                'chmod +x /opt/Cactus/run_all_tests.sh'
            )
            if returncode != 0:
                self._log("Failed to set permissions on run_all_tests.sh", "warning")
        
        return True
    
    def deploy_code(self, thorn_name: str, src_filename: str, code: str) -> bool:
        """
        Deploy generated code to the container.
        
        Args:
            thorn_name: Name of the thorn (e.g., "EinsteinAnalysis/ADMConstraints")
            src_filename: Source file name (e.g., "InitSymBound.F")
            code: Generated source code
            
        Returns:
            True if successful, False otherwise
        """
        import tempfile
        
        # Create temporary file with the code
        with tempfile.NamedTemporaryFile(mode='w', suffix='.src', delete=False) as tmp_file:
            tmp_file.write(code)
            tmp_path = tmp_file.name
        
        try:
            # Construct target path in container
            target_path = f"/opt/Cactus/arrangements/{thorn_name}/src/{src_filename}"
            
            # Backup original if it exists
            if self.docker_manager.file_exists(target_path):
                backup_path = f"{target_path}.backup_original"
                returncode, stdout, stderr = self.docker_manager.execute(
                    f"cp {target_path} {backup_path}"
                )
                if returncode == 0:
                    self._log(f"Backed up original {target_path}")
            
            # Copy new code to container
            if not self.docker_manager.copy_to_container(tmp_path, target_path):
                self._log(f"Failed to deploy code to {target_path}", "error")
                return False
            
            self._log(f"Deployed code to {target_path}")
            return True
            
        finally:
            # Clean up temporary file
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)
    
    def restore_original_code(self, thorn_name: str, src_filename: str) -> bool:
        """
        Restore original code from backup.
        
        Args:
            thorn_name: Name of the thorn
            src_filename: Source file name
            
        Returns:
            True if successful, False otherwise
        """
        target_path = f"/opt/Cactus/arrangements/{thorn_name}/src/{src_filename}"
        backup_path = f"{target_path}.backup_original"
        
        if self.docker_manager.file_exists(backup_path):
            returncode, stdout, stderr = self.docker_manager.execute(
                f"cp {backup_path} {target_path}"
            )
            if returncode == 0:
                self._log(f"Restored original {target_path}")
                return True
        
        return False


