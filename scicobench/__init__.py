"""
SciCoBench: A Unified Scientific Computing Benchmark

This package provides a unified framework for evaluating LLMs on scientific
computing tasks, including Einstein Toolkit code generation and Multi-SWE-bench
issue resolution.
"""

__version__ = "0.1.0"
__author__ = "SciCoBench Team"

from .question import Question

__all__ = ["Question"]


