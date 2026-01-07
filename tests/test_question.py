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
Unit tests for the Question class
"""


import pytest
import json
from ainsteinbench.question import Question


class TestQuestionBasic:
    """Test basic Question functionality"""
    
    def test_valid_et_question(self):
        """Test creating a valid Einstein Toolkit question"""
        data = {
            "question_id": "ET_TEST_001",
            "question_type": "einstein_toolkit",
            "description": "Test ET question",
            "content": {
                "thorn_name": "TestThorn/Test",
                "src_filename": "test.c",
                "interface": "interface content",
                "schedule": "schedule content",
                "param": "param content",
                "configuration": "config content",
                "context": "context content"
            },
            "environment": {
                "env_type": "docker",
                "docker_image": "test/image",
                "working_directory": "/test"
            },
            "answer": {
                "src_code": "test code"
            },
            "test": {
                "test_names": ["test1", "test2"],
                "benchmark_base": "/benchmarks"
            },
            "scoring_config": {
                "build_points": 40,
                "test_run_points": 10,
                "test_accuracy_points": 50,
                "tolerances": {
                    "rtol": 1e-6,
                    "atol": 1e-12
                }
            }
        }
        
        q = Question(data)
        assert q.question_id == "ET_TEST_001"
        assert q.question_type == "einstein_toolkit"
        assert q.description == "Test ET question"
        
        is_valid, errors = q.validate()
        assert is_valid, f"Validation errors: {errors}"
    
    def test_valid_msb_question(self):
        """Test creating a valid Multi-SWE-bench question"""
        data = {
            "question_id": "MSB_TEST_001",
            "question_type": "multi_swe_bench",
            "description": "Test MSB question",
            "content": {
                "org": "testorg",
                "repo": "testrepo",
                "pr_number": 123,
                "issue_title": "Test issue",
                "issue_body": "Test body",
                "base_commit": "abc123"
            },
            "environment": {
                "env_type": "docker",
                "docker_image": "test/image",
                "working_directory": "/test"
            },
            "answer": {
                "fix_patch": "patch content"
            },
            "test": {
                "test_patch": "test patch content",
                "pass_criteria": "all_tests_pass"
            },
            "scoring_config": {
                "scoring_method": "binary",
                "resolve_points": 100
            }
        }
        
        q = Question(data)
        assert q.question_id == "MSB_TEST_001"
        assert q.question_type == "multi_swe_bench"
        
        is_valid, errors = q.validate()
        assert is_valid, f"Validation errors: {errors}"
    
    def test_from_dict(self):
        """Test Question.from_dict() class method"""
        data = self._get_minimal_et_question()
        q = Question.from_dict(data)
        assert isinstance(q, Question)
        assert q.question_id == data["question_id"]
    
    def test_from_json(self):
        """Test Question.from_json() class method"""
        data = self._get_minimal_et_question()
        json_str = json.dumps(data)
        q = Question.from_json(json_str)
        assert isinstance(q, Question)
        assert q.question_id == data["question_id"]
    
    def test_to_dict(self):
        """Test Question.to_dict() method"""
        data = self._get_minimal_et_question()
        q = Question(data)
        result = q.to_dict()
        
        assert isinstance(result, dict)
        assert result["question_id"] == data["question_id"]
        assert result["question_type"] == data["question_type"]
    
    def test_to_json(self):
        """Test Question.to_json() method"""
        data = self._get_minimal_et_question()
        q = Question(data)
        json_str = q.to_json()
        
        # Should be valid JSON
        parsed = json.loads(json_str)
        assert isinstance(parsed, dict)
        assert parsed["question_id"] == data["question_id"]
    
    def test_round_trip(self):
        """Test that to_dict() -> from_dict() preserves data"""
        data = self._get_minimal_et_question()
        q1 = Question(data)
        dict_repr = q1.to_dict()
        q2 = Question.from_dict(dict_repr)
        
        assert q1.question_id == q2.question_id
        assert q1.question_type == q2.question_type
        assert q1.description == q2.description
    
    def _get_minimal_et_question(self):
        """Helper to get minimal valid ET question data"""
        return {
            "question_id": "ET_MIN_001",
            "question_type": "einstein_toolkit",
            "description": "Minimal ET question",
            "content": {
                "thorn_name": "Test/Thorn",
                "src_filename": "test.c",
                "interface": "",
                "schedule": "",
                "param": "",
                "configuration": ""
            },
            "environment": {
                "env_type": "docker",
                "docker_image": "test/image",
                "working_directory": "/test"
            },
            "answer": {
                "src_code": ""
            },
            "test": {
                "test_names": []
            },
            "scoring_config": {
                "build_points": 40,
                "test_run_points": 10,
                "test_accuracy_points": 50
            }
        }


class TestQuestionValidation:
    """Test Question validation"""
    
    def test_missing_required_field(self):
        """Test that missing required fields are caught"""
        data = {
            "question_id": "TEST_001",
            "question_type": "einstein_toolkit",
            # Missing description and other fields
        }
        
        with pytest.raises(ValueError, match="Missing required field"):
            Question(data)
    
    def test_invalid_question_type(self):
        """Test that invalid question type is caught"""
        data = self._get_minimal_question()
        data["question_type"] = "invalid_type"
        
        with pytest.raises(ValueError, match="Invalid question_type"):
            Question(data)
    
    def test_missing_environment_field(self):
        """Test that missing environment fields are caught"""
        data = self._get_minimal_question()
        del data["environment"]["docker_image"]
        
        with pytest.raises(ValueError, match="missing required field"):
            Question(data)
    
    def test_invalid_env_type(self):
        """Test that invalid env_type is caught"""
        data = self._get_minimal_question()
        data["environment"]["env_type"] = "kubernetes"
        
        with pytest.raises(ValueError, match="only docker env_type is supported"):
            Question(data)
    
    def test_et_missing_content_field(self):
        """Test that missing ET content fields are caught"""
        data = self._get_minimal_question()
        data["question_type"] = "einstein_toolkit"
        del data["content"]["thorn_name"]
        
        with pytest.raises(ValueError, match="content missing required field: thorn_name"):
            Question(data)
    
    def test_et_missing_answer_field(self):
        """Test that missing ET answer field is caught"""
        data = self._get_minimal_question()
        data["question_type"] = "einstein_toolkit"
        data["answer"] = {}
        
        with pytest.raises(ValueError, match="answer missing required field: src_code"):
            Question(data)
    
    def test_et_missing_test_field(self):
        """Test that missing ET test field is caught"""
        data = self._get_minimal_question()
        data["question_type"] = "einstein_toolkit"
        data["test"] = {}
        
        with pytest.raises(ValueError, match="test missing required field: test_names"):
            Question(data)
    
    def test_et_invalid_test_names_type(self):
        """Test that non-list test_names is caught"""
        data = self._get_minimal_question()
        data["question_type"] = "einstein_toolkit"
        data["test"]["test_names"] = "not a list"
        
        with pytest.raises(ValueError, match="test.test_names must be a list"):
            Question(data)
    
    def test_et_missing_scoring_field(self):
        """Test that missing ET scoring fields are caught"""
        data = self._get_minimal_question()
        data["question_type"] = "einstein_toolkit"
        del data["scoring_config"]["build_points"]
        
        with pytest.raises(ValueError, match="scoring_config missing required field: build_points"):
            Question(data)
    
    def test_msb_missing_content_field(self):
        """Test that missing MSB content fields are caught"""
        data = self._get_minimal_question()
        data["question_type"] = "multi_swe_bench"
        data["content"] = {
            "org": "test",
            "repo": "test"
            # Missing pr_number, etc.
        }
        
        with pytest.raises(ValueError, match="content missing required field"):
            Question(data)
    
    def test_msb_invalid_pr_number_type(self):
        """Test that non-integer pr_number is caught"""
        data = self._get_minimal_question()
        data["question_type"] = "multi_swe_bench"
        data["content"] = {
            "org": "test",
            "repo": "test",
            "pr_number": "123",  # Should be int
            "issue_title": "title",
            "issue_body": "body"
        }
        
        with pytest.raises(ValueError, match="pr_number must be an integer"):
            Question(data)
    
    def _get_minimal_question(self):
        """Helper to get minimal valid question structure"""
        return {
            "question_id": "TEST_001",
            "question_type": "einstein_toolkit",
            "description": "Test",
            "content": {
                "thorn_name": "Test/Thorn",
                "src_filename": "test.c",
                "interface": "",
                "schedule": "",
                "param": "",
                "configuration": ""
            },
            "environment": {
                "env_type": "docker",
                "docker_image": "test/image",
                "working_directory": "/test"
            },
            "answer": {
                "src_code": ""
            },
            "test": {
                "test_names": []
            },
            "scoring_config": {
                "build_points": 40,
                "test_run_points": 10,
                "test_accuracy_points": 50
            }
        }


class TestQuestionSpecialMethods:
    """Test special methods like __repr__, __eq__, etc."""
    
    def test_repr(self):
        """Test __repr__ method"""
        data = self._get_test_question()
        q = Question(data)
        repr_str = repr(q)
        
        assert "TEST_001" in repr_str
        assert "einstein_toolkit" in repr_str
    
    def test_str(self):
        """Test __str__ method"""
        data = self._get_test_question()
        q = Question(data)
        str_repr = str(q)
        
        assert "TEST_001" in str_repr
        assert data["description"] in str_repr
    
    def test_equality(self):
        """Test __eq__ method"""
        data = self._get_test_question()
        q1 = Question(data)
        q2 = Question(data)
        
        assert q1 == q2
    
    def test_inequality(self):
        """Test that questions with different IDs are not equal"""
        data1 = self._get_test_question()
        data2 = self._get_test_question()
        data2["question_id"] = "TEST_002"
        
        q1 = Question(data1)
        q2 = Question(data2)
        
        assert q1 != q2
    
    def test_hash(self):
        """Test __hash__ method"""
        data = self._get_test_question()
        q1 = Question(data)
        q2 = Question(data)
        
        # Same question should have same hash
        assert hash(q1) == hash(q2)
        
        # Should be usable in sets and dicts
        question_set = {q1, q2}
        assert len(question_set) == 1
    
    def _get_test_question(self):
        """Helper to get test question data"""
        return {
            "question_id": "TEST_001",
            "question_type": "einstein_toolkit",
            "description": "Test question for special methods",
            "content": {
                "thorn_name": "Test/Thorn",
                "src_filename": "test.c",
                "interface": "",
                "schedule": "",
                "param": "",
                "configuration": ""
            },
            "environment": {
                "env_type": "docker",
                "docker_image": "test/image",
                "working_directory": "/test"
            },
            "answer": {
                "src_code": ""
            },
            "test": {
                "test_names": []
            },
            "scoring_config": {
                "build_points": 40,
                "test_run_points": 10,
                "test_accuracy_points": 50
            }
        }


if __name__ == "__main__":
    pytest.main([__file__, "-v"])


