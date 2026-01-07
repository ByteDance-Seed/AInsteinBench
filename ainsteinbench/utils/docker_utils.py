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
Docker utilities for AInsteinBench

This module provides utilities for managing Docker containers used in evaluation.
"""


import subprocess
import time
import logging
from typing import Tuple, Optional, List


class DockerManager:
    """
    Manage Docker container operations.
    
    This class provides a unified interface for Docker operations including
    starting containers, executing commands, copying files, and cleanup.
    
    Example:
        >>> docker = DockerManager('test-container', 'ubuntu:20.04')
        >>> docker.start_container()
        >>> returncode, stdout, stderr = docker.execute('ls -la')
        >>> docker.stop_container()
    
    Attributes:
        container_name (str): Name of the Docker container
        image_name (str): Docker image to use
        working_dir (str): Working directory inside container
        container_running (bool): Whether container is currently running
    """
    
    def __init__(
        self,
        container_name: str,
        image_name: str,
        working_dir: str = "/",
        worker_id: Optional[int] = None
    ):
        """
        Initialize DockerManager.
        
        Args:
            container_name: Name for the container
            image_name: Docker image name
            working_dir: Working directory inside container
            worker_id: Optional worker ID for logging
        """
        self.container_name = container_name
        self.image_name = image_name
        self.working_dir = working_dir
        self.worker_id = worker_id
        self.container_running = False
        self.logger = logging.getLogger('ainsteinbench.docker')
    
    def _log(self, message: str, level: str = "info"):
        """Log message with optional worker prefix."""
        if self.worker_id is not None:
            message = f"[Worker {self.worker_id}] {message}"
        
        log_func = getattr(self.logger, level.lower(), self.logger.info)
        log_func(message)
    
    def run_command(
        self,
        command: str,
        capture_output: bool = True,
        timeout: int = 300
    ) -> Tuple[int, str, str]:
        """
        Run a shell command.
        
        Args:
            command: Command to execute
            capture_output: Whether to capture stdout/stderr
            timeout: Command timeout in seconds
            
        Returns:
            Tuple of (return_code, stdout, stderr)
        """
        try:
            if capture_output:
                result = subprocess.run(
                    command,
                    shell=True,
                    capture_output=True,
                    text=True,
                    timeout=timeout
                )
                return result.returncode, result.stdout, result.stderr
            else:
                result = subprocess.run(command, shell=True, timeout=timeout)
                return result.returncode, "", ""
        except subprocess.TimeoutExpired:
            return -1, "", f"Command timed out after {timeout} seconds"
        except Exception as e:
            return -1, "", str(e)
    
    def start_container(self, remove_existing: bool = True) -> bool:
        """
        Start Docker container.
        
        Args:
            remove_existing: Whether to remove existing container with same name
            
        Returns:
            True if successful, False otherwise
        """
        self._log(f"Starting Docker container: {self.container_name}")
        
        # Remove existing container if requested
        if remove_existing:
            self.run_command(f"docker rm -f {self.container_name}", capture_output=False)
        
        # Start new container
        cmd = f"docker run -d --name {self.container_name} {self.image_name} tail -f /dev/null"
        returncode, stdout, stderr = self.run_command(cmd)
        
        if returncode == 0:
            self.container_running = True
            time.sleep(2)  # Wait for container to be ready
            self._log("Container started successfully")
            return True
        else:
            self._log(f"Failed to start container: {stderr}", "error")
            return False
    
    def stop_container(self):
        """Stop and remove container."""
        if self.container_running:
            self._log(f"Stopping container: {self.container_name}")
            self.run_command(f"docker rm -f {self.container_name}", capture_output=False)
            self.container_running = False
    
    def execute(
        self,
        command: str,
        working_dir: Optional[str] = None,
        timeout: int = 300
    ) -> Tuple[int, str, str]:
        """
        Execute command in container.
        
        Args:
            command: Command to execute
            working_dir: Working directory (None to use default)
            timeout: Command timeout in seconds
            
        Returns:
            Tuple of (return_code, stdout, stderr)
        """
        work_dir = working_dir or self.working_dir
        full_cmd = f"docker exec {self.container_name} bash -c 'cd {work_dir} && {command}'"
        return self.run_command(full_cmd, timeout=timeout)
    
    def copy_to_container(self, src_path: str, dst_path: str) -> bool:
        """
        Copy file from host to container.
        
        Args:
            src_path: Source path on host
            dst_path: Destination path in container
            
        Returns:
            True if successful, False otherwise
        """
        cmd = f"docker cp -L {src_path} {self.container_name}:{dst_path}"
        returncode, stdout, stderr = self.run_command(cmd)
        
        if returncode == 0:
            self._log(f"Copied {src_path} to container:{dst_path}")
            return True
        else:
            self._log(f"Failed to copy file: {stderr}", "error")
            return False
    
    def copy_from_container(self, src_path: str, dst_path: str) -> bool:
        """
        Copy file from container to host.
        
        Args:
            src_path: Source path in container
            dst_path: Destination path on host
            
        Returns:
            True if successful, False otherwise
        """
        cmd = f"docker cp {self.container_name}:{src_path} {dst_path}"
        returncode, stdout, stderr = self.run_command(cmd)
        
        if returncode == 0:
            self._log(f"Copied container:{src_path} to {dst_path}")
            return True
        else:
            self._log(f"Failed to copy file: {stderr}", "error")
            return False
    
    def file_exists(self, path: str) -> bool:
        """
        Check if file exists in container.
        
        Args:
            path: Path to check in container
            
        Returns:
            True if file exists, False otherwise
        """
        returncode, stdout, stderr = self.execute(f"test -f {path} && echo EXISTS || echo MISSING")
        return 'EXISTS' in stdout
    
    def dir_exists(self, path: str) -> bool:
        """
        Check if directory exists in container.
        
        Args:
            path: Path to check in container
            
        Returns:
            True if directory exists, False otherwise
        """
        returncode, stdout, stderr = self.execute(f"test -d {path} && echo EXISTS || echo MISSING")
        return 'EXISTS' in stdout
    
    def create_dir(self, path: str) -> bool:
        """
        Create directory in container.
        
        Args:
            path: Directory path to create
            
        Returns:
            True if successful, False otherwise
        """
        returncode, stdout, stderr = self.execute(f"mkdir -p {path}")
        return returncode == 0
    
    def __enter__(self):
        """Context manager entry."""
        self.start_container()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.stop_container()
    
    def __del__(self):
        """Cleanup when object is destroyed."""
        self.stop_container()


