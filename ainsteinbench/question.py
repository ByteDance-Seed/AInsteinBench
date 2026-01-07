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
Question class for AInsteinBench unified format

This module provides the Question class which represents a unified question
format that can accommodate different types of scientific computing tasks.
"""


from typing import Dict, List, Tuple, Any, Optional
import json


class Question:
    """
    Represents a question in AInsteinBench unified format.
    
    A Question contains all information needed to evaluate an LLM's ability
    to solve a scientific computing task, including:
    - Question metadata (id, type, description)
    - Type-specific content
    - Environment specification
    - Reference answer
    - Test specification
    - Scoring configuration
    
    Attributes:
        question_id (str): Unique identifier for the question
        question_type (str): Type of question ("einstein_toolkit" or "multi_swe_bench")
        description (str): Human-readable description
        content (dict): Type-specific content fields
        environment (dict): Environment setup specification
        answer (dict): Reference solution
        test (dict): Test specification
        scoring_config (dict): Scoring parameters
        difficulty (str): Optional difficulty level
    """
    
    # Supported question types
    SUPPORTED_TYPES = {"einstein_toolkit", "multi_swe_bench"}
    
    # Required fields for all questions
    REQUIRED_FIELDS = {
        "question_id",
        "question_type",
        "description",
        "content",
        "environment",
        "answer",
        "test",
        "scoring_config"
    }
    
    # Required environment fields
    REQUIRED_ENV_FIELDS = {
        "env_type",
        "docker_image",
        "working_directory"
    }
    
    def __init__(self, data: Dict[str, Any]):
        """
        Initialize a Question from a dictionary.
        
        Args:
            data: Dictionary containing question data
            
        Raises:
            ValueError: If validation fails
        """
        # Store raw data
        self._data = data
        
        # Extract fields
        self.question_id = data.get("question_id", "")
        self.question_type = data.get("question_type", "")
        self.description = data.get("description", "")
        self.content = data.get("content", {})
        self.environment = data.get("environment", {})
        self.answer = data.get("answer", {})
        self.test = data.get("test", {})
        self.scoring_config = data.get("scoring_config", {})
        self.difficulty = data.get("difficulty", "")
        
        # Validate on construction
        is_valid, errors = self.validate()
        if not is_valid:
            raise ValueError(f"Invalid question data: {'; '.join(errors)}")
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Question':
        """
        Create a Question instance from a dictionary.
        
        Args:
            data: Dictionary containing question data
            
        Returns:
            Question instance
            
        Raises:
            ValueError: If validation fails
        """
        return cls(data)
    
    @classmethod
    def from_json(cls, json_str: str) -> 'Question':
        """
        Create a Question instance from a JSON string.
        
        Args:
            json_str: JSON string containing question data
            
        Returns:
            Question instance
            
        Raises:
            ValueError: If JSON parsing or validation fails
        """
        try:
            data = json.loads(json_str)
            return cls.from_dict(data)
        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid JSON: {e}")
    
    def to_dict(self) -> Dict[str, Any]:
        """
        Convert Question to dictionary.
        
        Returns:
            Dictionary representation of the question
        """
        result = {
            "question_id": self.question_id,
            "question_type": self.question_type,
            "description": self.description,
            "content": self.content,
            "environment": self.environment,
            "answer": self.answer,
            "test": self.test,
            "scoring_config": self.scoring_config,
        }
        
        if self.difficulty:
            result["difficulty"] = self.difficulty
        
        return result
    
    def to_json(self, indent: Optional[int] = 2) -> str:
        """
        Convert Question to JSON string.
        
        Args:
            indent: Number of spaces for indentation (None for compact)
            
        Returns:
            JSON string representation
        """
        return json.dumps(self.to_dict(), indent=indent)
    
    def validate(self) -> Tuple[bool, List[str]]:
        """
        Validate the question data.
        
        Returns:
            Tuple of (is_valid, error_messages)
            - is_valid: True if validation passes
            - error_messages: List of validation error messages
        """
        errors = []
        
        # Check required fields in original data
        for field in self.REQUIRED_FIELDS:
            if field not in self._data:
                errors.append(f"Missing required field: {field}")
        
        # If we're missing required fields, no point in further validation
        if errors:
            return False, errors
        
        # Validate question_type
        if self.question_type not in self.SUPPORTED_TYPES:
            errors.append(
                f"Invalid question_type: {self.question_type}. "
                f"Must be one of: {', '.join(self.SUPPORTED_TYPES)}"
            )
        
        # Validate question_id format
        if not self.question_id or not isinstance(self.question_id, str):
            errors.append("question_id must be a non-empty string")
        
        # Validate description
        if not isinstance(self.description, str):
            errors.append("description must be a string")
        
        # Validate nested dict fields
        for field_name in ["content", "environment", "answer", "test", "scoring_config"]:
            field_value = getattr(self, field_name)
            if not isinstance(field_value, dict):
                errors.append(f"{field_name} must be a dictionary")
        
        # Validate environment structure
        env_errors = self._validate_environment()
        errors.extend(env_errors)
        
        # Type-specific validation
        if self.question_type == "einstein_toolkit":
            type_errors = self._validate_einstein_toolkit()
            errors.extend(type_errors)
        elif self.question_type == "multi_swe_bench":
            type_errors = self._validate_multi_swe_bench()
            errors.extend(type_errors)
        
        return len(errors) == 0, errors
    
    def _validate_environment(self) -> List[str]:
        """
        Validate environment structure.
        
        Returns:
            List of validation error messages
        """
        errors = []
        
        if not isinstance(self.environment, dict):
            return ["environment must be a dictionary"]
        
        # Check required environment fields
        for field in self.REQUIRED_ENV_FIELDS:
            if field not in self.environment:
                errors.append(f"environment missing required field: {field}")
        
        # Validate env_type
        if self.environment.get("env_type") != "docker":
            errors.append("Currently only docker env_type is supported")
        
        # Validate docker_image
        if not isinstance(self.environment.get("docker_image"), str):
            errors.append("environment.docker_image must be a string")
        
        # Validate working_directory
        if not isinstance(self.environment.get("working_directory"), str):
            errors.append("environment.working_directory must be a string")
        
        return errors
    
    def _validate_einstein_toolkit(self) -> List[str]:
        """
        Validate Einstein Toolkit specific fields.
        
        Returns:
            List of validation error messages
        """
        errors = []
        
        # Required content fields for ET
        required_content = [
            "thorn_name",
            "src_filename",
            "interface",
            "schedule",
            "param",
            "configuration"
        ]
        
        for field in required_content:
            if field not in self.content:
                errors.append(f"content missing required field: {field}")
            elif not isinstance(self.content[field], str):
                errors.append(f"content.{field} must be a string")
        
        # Required answer fields for ET
        if "src_code" not in self.answer:
            errors.append("answer missing required field: src_code")
        
        # Required test fields for ET
        if "test_names" not in self.test:
            errors.append("test missing required field: test_names")
        elif not isinstance(self.test["test_names"], list):
            errors.append("test.test_names must be a list")
        
        # Required scoring fields for ET
        required_scoring = ["build_points", "test_run_points", "test_accuracy_points"]
        for field in required_scoring:
            if field not in self.scoring_config:
                errors.append(f"scoring_config missing required field: {field}")
            elif not isinstance(self.scoring_config[field], (int, float)):
                errors.append(f"scoring_config.{field} must be a number")
        
        # Validate tolerances if present
        if "tolerances" in self.scoring_config:
            tolerances = self.scoring_config["tolerances"]
            if not isinstance(tolerances, dict):
                errors.append("scoring_config.tolerances must be a dict")
            else:
                for tol in ["rtol", "atol"]:
                    if tol in tolerances and not isinstance(tolerances[tol], (int, float)):
                        errors.append(f"scoring_config.tolerances.{tol} must be a number")
        
        return errors
    
    def _validate_multi_swe_bench(self) -> List[str]:
        """
        Validate Multi-SWE-bench specific fields.
        
        Returns:
            List of validation error messages
        """
        errors = []
        
        # Required content fields for MSB
        required_content = [
            "org",
            "repo",
            "pr_number",
            "issue_title",
            "issue_body"
        ]
        
        for field in required_content:
            if field not in self.content:
                errors.append(f"MSB question content missing required field: {field}")
        
        # Validate pr_number is int
        if "pr_number" in self.content and not isinstance(self.content["pr_number"], int):
            errors.append("MSB question content.pr_number must be an integer")
        
        # Required answer fields for MSB
        if "fix_patch" not in self.answer:
            errors.append("MSB question answer missing required field: fix_patch")
        
        # Required test fields for MSB
        if "test_patch" not in self.test:
            errors.append("MSB question test missing required field: test_patch")
        
        # Required scoring fields for MSB
        if "scoring_method" not in self.scoring_config:
            errors.append("MSB question scoring_config missing required field: scoring_method")
        
        return errors
    
    def __repr__(self) -> str:
        """String representation for debugging."""
        return (
            f"Question(id={self.question_id}, "
            f"type={self.question_type}, "
            f"desc='{self.description[:50]}...')"
        )
    
    def __str__(self) -> str:
        """Human-readable string representation."""
        return f"{self.question_id}: {self.description}"
    
    def __eq__(self, other) -> bool:
        """Equality comparison based on question_id."""
        if not isinstance(other, Question):
            return False
        return self.question_id == other.question_id
    
    def __hash__(self) -> int:
        """Hash based on question_id for use in sets/dicts."""
        return hash(self.question_id)


