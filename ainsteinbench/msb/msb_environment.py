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
Multi-SWE-bench specific environment setup
"""


import os
import tempfile
from typing import Optional

from ainsteinbench.environment import Environment


class MSBEnvironment(Environment):
    """
    Environment setup for Multi-SWE-bench questions.
    
    This class handles the specific setup needed for MSB evaluation,
    including setting up the repository, applying patches, and preparing
    the test environment.
    """
    
    def _type_specific_setup(self) -> bool:
        """
        Perform MSB-specific environment setup.
        
        Returns:
            True if successful, False otherwise
        """
        self._log("Setting up Multi-SWE-bench environment")
        
        # Get MSB configuration
        msb_config = self.config.get_section('msb')
        
        # Setup working directory
        if not self._setup_workdir():
            return False
        
        # Additional setup can be done here (e.g., clone repo if needed)
        # For now, we assume the Docker image has the repo pre-setup
        
        self._log("MSB environment setup complete")
        return True
    
    def _setup_workdir(self) -> bool:
        """
        Ensure working directory exists and is accessible.
        
        Returns:
            True if successful, False otherwise
        """
        working_dir = self.question.environment.get('working_directory', '/testbed')
        
        if not self.docker_manager.dir_exists(working_dir):
            if not self.docker_manager.create_dir(working_dir):
                self._log(f"Failed to create working directory: {working_dir}", "error")
                return False
        
        return True
    
    def apply_patch(self, patch_content: str, patch_type: str = "test") -> bool:
        """
        Apply a patch to the repository.
        
        Args:
            patch_content: Content of the patch
            patch_type: Type of patch ("test" or "fix")
            
        Returns:
            True if successful, False otherwise
        """
        # Create temporary patch file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.patch', delete=False) as tmp_file:
            tmp_file.write(patch_content)
            tmp_path = tmp_file.name
        
        try:
            # Copy patch to container
            container_patch_path = f"/home/{patch_type}.patch"
            if not self.docker_manager.copy_to_container(tmp_path, container_patch_path):
                self._log(f"Failed to copy {patch_type} patch to container", "error")
                return False
            
            # Apply patch using git apply or patch command
            working_dir = self.question.environment.get('working_directory', '/testbed')
            
            # Try git apply first
            returncode, stdout, stderr = self.docker_manager.execute(
                f"cd {working_dir} && git apply {container_patch_path}",
                timeout=60
            )
            
            if returncode != 0:
                # Fallback to patch command
                self._log(f"git apply failed, trying patch command", "warning")
                returncode, stdout, stderr = self.docker_manager.execute(
                    f"cd {working_dir} && patch --batch --fuzz=5 -p1 -i {container_patch_path}",
                    timeout=60
                )
                
                if returncode != 0:
                    self._log(f"Failed to apply {patch_type} patch: {stderr}", "error")
                    return False
            
            self._log(f"Successfully applied {patch_type} patch")
            return True
            
        finally:
            # Clean up temporary file
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)
    
    def apply_test_patch(self) -> bool:
        """
        Apply the test patch from the question.
        
        Returns:
            True if successful, False otherwise
        """
        test_patch = self.question.test.get('test_patch', '')
        if not test_patch:
            self._log("No test patch to apply", "warning")
            return True
        
        return self.apply_patch(test_patch, "test")
    
    def apply_fix_patch(self, fix_patch: Optional[str] = None) -> bool:
        """
        Apply a fix patch (either provided or from the question answer).
        
        Args:
            fix_patch: Optional fix patch content (if None, use question answer)
            
        Returns:
            True if successful, False otherwise
        """
        if fix_patch is None:
            fix_patch = self.question.answer.get('fix_patch', '')
        
        if not fix_patch:
            self._log("No fix patch to apply", "error")
            return False
        
        return self.apply_patch(fix_patch, "fix")
    
    def run_tests(self) -> tuple:
        """
        Run tests in the container.
        
        Returns:
            Tuple of (success, output)
        """
        # Get test command from question or use default
        test_command = self.question.test.get('test_command')
        
        if not test_command:
            # Try common test commands
            test_commands = [
                'pytest -xvs',
                'python -m pytest -xvs',
                'make test',
                './run_tests.sh'
            ]
            
            for cmd in test_commands:
                returncode, stdout, stderr = self.docker_manager.execute(
                    f"command -v {cmd.split()[0]}",
                    timeout=10
                )
                if returncode == 0:
                    test_command = cmd
                    break
        
        if not test_command:
            test_command = 'pytest'  # Default fallback
        
        self._log(f"Running tests with command: {test_command}")
        
        # Run tests
        working_dir = self.question.environment.get('working_directory', '/testbed')
        returncode, stdout, stderr = self.docker_manager.execute(
            f"cd {working_dir} && {test_command}",
            timeout=600  # 10 minutes timeout
        )
        
        success = returncode == 0
        output = stdout + "\n" + stderr
        
        if success:
            self._log("Tests passed")
        else:
            self._log(f"Tests failed with return code {returncode}", "error")
        
        return success, output


