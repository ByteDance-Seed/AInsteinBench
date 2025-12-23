"""
AInsteinBench: A Coding Agent Benchmark for Scientific Tasks

This package provides a unified framework for evaluating LLMs on scientific
computing tasks, including Einstein Toolkit code generation and Multi-SWE-bench
issue resolution.
"""

__version__ = "0.1.0"
__author__ = "AInsteinBench Team"

from .question import Question

__all__ = ["Question"]


