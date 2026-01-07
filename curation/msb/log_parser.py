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
Log Parser for Multi-SWE-bench

This module dynamically loads parse_log functions from repo-specific modules
under the curation/msb directory.
"""
import os
import importlib.util
from typing import Optional, Any
from pathlib import Path


class LogParser:
    """
    Dynamically loads and manages parse_log functions from repo-specific modules.
    """
    
    def __init__(self, msb_dir: Optional[str] = None):
        """
        Initialize the log parser.
        
        Args:
            msb_dir: Directory containing repo-specific modules (defaults to this file's directory)
        """
        if msb_dir is None:
            msb_dir = os.path.dirname(__file__)
        
        self.msb_dir = Path(msb_dir)
        self._parsers = {}
        self._load_parsers()
    
    def _load_parsers(self):
        """
        Load parse_log functions from all repo-specific subdirectories.
        """
        # Look for subdirectories (excluding __pycache__)
        for item in self.msb_dir.iterdir():
            if item.is_dir() and not item.name.startswith('_') and not item.name.startswith('.'):
                repo_name = item.name
                self._load_parser_for_repo(repo_name, item)
    
    def _load_parser_for_repo(self, repo_name: str, repo_dir: Path):
        """
        Load parse_log function from a specific repo directory.
        
        Args:
            repo_name: Name of the repository (e.g., 'AMReXCodes')
            repo_dir: Path to the repo's directory
        """
        # Look for Python files in the directory
        for py_file in repo_dir.glob('*.py'):
            if py_file.name.startswith('_'):
                continue
            
            try:
                # Dynamically import the module
                spec = importlib.util.spec_from_file_location(
                    f"msb.{repo_name}.{py_file.stem}",
                    py_file
                )
                if spec and spec.loader:
                    module = importlib.util.module_from_spec(spec)
                    spec.loader.exec_module(module)
                    
                    # Look for classes with parse_log method
                    for attr_name in dir(module):
                        attr = getattr(module, attr_name)
                        if isinstance(attr, type) and hasattr(attr, 'parse_log'):
                            # Skip the base Instance class itself
                            if attr_name == 'Instance':
                                continue
                            # Found a class with parse_log method
                            # Try to create a wrapper that can call parse_log
                            try:
                                # Try to instantiate without arguments
                                instance = attr()
                                self._parsers[repo_name.lower()] = instance.parse_log
                                print(f"Loaded parse_log from {repo_name}/{py_file.name}::{attr_name}")
                                break  # Use the first class found
                            except TypeError:
                                # If instantiation fails, extract the parse_log as an unbound method
                                # and create a wrapper that calls it
                                parse_log_method = attr.parse_log
                                def make_parser(method, cls_type):
                                    def parser_wrapper(log):
                                        # Create a minimal mock self object
                                        class MockSelf:
                                            pass
                                        mock_self = MockSelf()
                                        # Call the method with the mock self
                                        return method(mock_self, log)
                                    return parser_wrapper
                                self._parsers[repo_name.lower()] = make_parser(parse_log_method, attr)
                                print(f"Loaded parse_log (static) from {repo_name}/{py_file.name}::{attr_name}")
                                break
            except Exception as e:
                print(f"Warning: Could not load parser from {py_file}: {e}")
    
    def parse_log(self, repo_org: str, repo_name: str, log_content: str) -> Any:
        """
        Parse log content using the appropriate repo-specific parser.
        
        Args:
            repo_org: Repository organization (e.g., 'AMReX-Codes')
            repo_name: Repository name (e.g., 'amrex')
            log_content: Test log content to parse
            
        Returns:
            TestResult object or dict with parsing results
        """
        # Try different key combinations
        # Format org name for lookup (e.g., 'AMReX-Codes' -> 'amrexcodes')
        org_key = repo_org.replace('-', '').replace('_', '').lower()
        
        # Try org-based lookup first
        if org_key in self._parsers:
            return self._parsers[org_key](log_content)
        
        # Try repo name
        repo_key = repo_name.lower()
        if repo_key in self._parsers:
            return self._parsers[repo_key](log_content)
        
        # Fallback: return a basic parsed result
        print(f"Warning: No specific parser found for {repo_org}/{repo_name}, using default parser")
        return self._default_parse(log_content)
    
    def _default_parse(self, log_content: str) -> dict:
        """
        Default log parser when no repo-specific parser is found.
        
        Args:
            log_content: Test log content
            
        Returns:
            Basic TestResult-like dict
        """
        # Simple heuristic: look for common test pass/fail patterns
        passed_tests = set()
        failed_tests = set()
        
        for line in log_content.splitlines():
            line_lower = line.lower()
            if 'pass' in line_lower or 'success' in line_lower:
                passed_tests.add('default_test')
            if 'fail' in line_lower or 'error' in line_lower:
                failed_tests.add('default_test')
        
        # If we found failures, clear passed tests
        if failed_tests:
            passed_tests.clear()
        
        # If neither passed nor failed, assume passed if no errors
        if not passed_tests and not failed_tests:
            passed_tests.add('default_test')
        
        return {
            'passed_count': len(passed_tests),
            'failed_count': len(failed_tests),
            'skipped_count': 0,
            'passed_tests': passed_tests,
            'failed_tests': failed_tests,
            'skipped_tests': set(),
        }
    
    def list_available_parsers(self) -> list:
        """List all available parsers."""
        return list(self._parsers.keys())


# Create a global instance
_global_parser = None

def get_parser() -> LogParser:
    """Get or create the global LogParser instance."""
    global _global_parser
    if _global_parser is None:
        _global_parser = LogParser()
    return _global_parser


def parse_log(repo_org: str, repo_name: str, log_content: str) -> Any:
    """
    Convenience function to parse log content.
    
    Args:
        repo_org: Repository organization (e.g., 'AMReX-Codes')
        repo_name: Repository name (e.g., 'amrex')
        log_content: Test log content to parse
        
    Returns:
        TestResult object or dict with parsing results
    """
    parser = get_parser()
    return parser.parse_log(repo_org, repo_name, log_content)


if __name__ == '__main__':
    # Test the parser
    parser = LogParser()
    print(f"Available parsers: {parser.list_available_parsers()}")

