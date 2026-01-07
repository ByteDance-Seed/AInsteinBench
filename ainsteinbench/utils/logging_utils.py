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
Logging utilities for AInsteinBench

This module provides utilities for setting up and managing logging
across the AInsteinBench evaluation system.
"""


import logging
import sys
from pathlib import Path
from typing import Optional
from datetime import datetime


def setup_logging(
    level: str = "INFO",
    log_format: str = "%(asctime)s - %(levelname)s - %(message)s",
    log_file: Optional[str] = None,
    console_enabled: bool = True,
    file_enabled: bool = True
) -> logging.Logger:
    """
    Setup logging configuration.
    
    Args:
        level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        log_format: Format string for log messages
        log_file: Path to log file (None to auto-generate)
        console_enabled: Whether to log to console
        file_enabled: Whether to log to file
        
    Returns:
        Configured logger instance
    """
    # Get log level
    log_level = getattr(logging, level.upper(), logging.INFO)
    
    # Create logger
    logger = logging.getLogger('ainsteinbench')
    logger.setLevel(log_level)
    
    # Clear any existing handlers
    logger.handlers.clear()
    
    # Create formatter
    formatter = logging.Formatter(log_format)
    
    # Console handler
    if console_enabled:
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(log_level)
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)
    
    # File handler
    if file_enabled:
        if log_file is None:
            # Auto-generate log file name with timestamp
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            log_file = f"logs/ainsteinbench_{timestamp}.log"
        
        # Ensure log directory exists
        log_path = Path(log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        
        file_handler = logging.FileHandler(log_file)
        file_handler.setLevel(log_level)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    
    return logger


def get_logger(name: Optional[str] = None) -> logging.Logger:
    """
    Get a logger instance.
    
    Args:
        name: Logger name (None for root ainsteinbench logger)
        
    Returns:
        Logger instance
    """
    if name:
        return logging.getLogger(f'ainsteinbench.{name}')
    return logging.getLogger('ainsteinbench')


class WorkerLogger:
    """
    Logger wrapper that adds worker ID prefix to messages.
    
    This is useful for parallel evaluation where multiple workers
    are running simultaneously.
    
    Example:
        >>> logger = WorkerLogger(worker_id=5)
        >>> logger.info("Processing example")
        # Output: [Worker 5] Processing example
    """
    
    def __init__(self, worker_id: Optional[int] = None, logger: Optional[logging.Logger] = None):
        """
        Initialize WorkerLogger.
        
        Args:
            worker_id: Worker ID number (None to disable prefix)
            logger: Base logger to use (None for default)
        """
        self.worker_id = worker_id
        self.logger = logger or get_logger()
    
    def _format_message(self, message: str) -> str:
        """Add worker prefix to message if worker_id is set."""
        if self.worker_id is not None:
            return f"[Worker {self.worker_id}] {message}"
        return message
    
    def debug(self, message: str, *args, **kwargs):
        """Log debug message with worker prefix."""
        self.logger.debug(self._format_message(message), *args, **kwargs)
    
    def info(self, message: str, *args, **kwargs):
        """Log info message with worker prefix."""
        self.logger.info(self._format_message(message), *args, **kwargs)
    
    def warning(self, message: str, *args, **kwargs):
        """Log warning message with worker prefix."""
        self.logger.warning(self._format_message(message), *args, **kwargs)
    
    def error(self, message: str, *args, **kwargs):
        """Log error message with worker prefix."""
        self.logger.error(self._format_message(message), *args, **kwargs)
    
    def critical(self, message: str, *args, **kwargs):
        """Log critical message with worker prefix."""
        self.logger.critical(self._format_message(message), *args, **kwargs)
    
    def exception(self, message: str, *args, **kwargs):
        """Log exception with worker prefix."""
        self.logger.exception(self._format_message(message), *args, **kwargs)


def setup_logging_from_config(config_manager) -> logging.Logger:
    """
    Setup logging using ConfigManager.
    
    Args:
        config_manager: ConfigManager instance
        
    Returns:
        Configured logger instance
    """
    level = config_manager.get('logging.level', 'INFO')
    log_format = config_manager.get('logging.format', '%(asctime)s - %(levelname)s - %(message)s')
    console_enabled = config_manager.get('logging.console_enabled', True)
    file_enabled = config_manager.get('logging.file_enabled', True)
    
    # Get log file path
    log_file = None
    if file_enabled:
        logs_dir = config_manager.get('paths.logs_dir', 'logs')
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        log_file = f"{logs_dir}/ainsteinbench_{timestamp}.log"
    
    return setup_logging(
        level=level,
        log_format=log_format,
        log_file=log_file,
        console_enabled=console_enabled,
        file_enabled=file_enabled
    )


