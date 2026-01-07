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

#!/usr/bin/env python3
"""
AI Agent for AInsteinBench

This script implements an autonomous AI agent that solves scientific computing
questions from AInsteinBench by interacting with Docker containers.
"""

import argparse
import json
import logging
import os
import sys
import io
import tarfile
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple

import docker
from openai import OpenAI

# Add parent directory to path to import ainsteinbench
sys.path.insert(0, str(Path(__file__).parent.parent))
from ainsteinbench.question import Question


# Tool schemas for OpenAI function calling
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "exec_command",
            "description": "Execute a bash command in the Docker container and return the output",
            "parameters": {
                "type": "object",
                "properties": {
                    "command": {
                        "type": "string",
                        "description": "The bash command to execute"
                    }
                },
                "required": ["command"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "Read the contents of a file from the Docker container",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "The path to the file to read"
                    }
                },
                "required": ["path"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "write_file",
            "description": "Write content to a file in the Docker container",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "The path where to write the file"
                    },
                    "content": {
                        "type": "string",
                        "description": "The content to write to the file"
                    }
                },
                "required": ["path", "content"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "finish",
            "description": "Call this when you have completed the solution and want to submit it",
            "parameters": {
                "type": "object",
                "properties": {
                    "solution": {
                        "type": "string",
                        "description": "The final solution (patch file for MSB questions, or source code for ET questions)"
                    }
                },
                "required": ["solution"]
            }
        }
    }
]


class DockerAgent:
    """Agent that solves AInsteinBench questions using Docker containers"""
    
    def __init__(self, api_key: str, model: str, timeout: int = 300):
        """
        Initialize the agent.
        
        Args:
            api_key: OpenAI API key
            model: Model name (e.g., gpt-4)
            timeout: Maximum time in seconds for solving a question
        """
        self.client = OpenAI(api_key=api_key)
        self.model = model
        self.timeout = timeout
        self.docker_client = docker.from_env()
        self.container = None
        self.messages = []
        
    def initialize_container(self, question: Question) -> None:
        """
        Initialize Docker container for the question.
        
        Args:
            question: Question object containing environment specs
        """
        docker_image = question.environment["docker_image"]
        working_dir = question.environment["working_directory"]
        
        logging.info(f"Pulling Docker image: {docker_image}")
        try:
            self.docker_client.images.pull(docker_image)
        except docker.errors.ImageNotFound:
            logging.warning(f"Could not pull image {docker_image}, using local if available")
        
        logging.info(f"Starting container from {docker_image}")
        self.container = self.docker_client.containers.run(
            docker_image,
            command="sleep infinity",
            detach=True,
            working_dir=working_dir,
            remove=False
        )
        logging.info(f"Container started: {self.container.id[:12]}")
        
    def cleanup_container(self) -> None:
        """Stop and remove the container"""
        if self.container:
            try:
                logging.info("Cleaning up container")
                self.container.stop()
                self.container.remove()
            except Exception as e:
                logging.warning(f"Error cleaning up container: {e}")
                
    def exec_command(self, command: str) -> Dict[str, Any]:
        """
        Execute a command in the container.
        
        Args:
            command: Bash command to execute
            
        Returns:
            Dict with stdout, stderr, and exit_code
        """
        if not self.container:
            return {"error": "Container not initialized"}
            
        try:
            exec_result = self.container.exec_run(
                f"bash -c '{command}'",
                stdout=True,
                stderr=True,
                demux=True
            )
            
            stdout = exec_result.output[0].decode('utf-8') if exec_result.output[0] else ""
            stderr = exec_result.output[1].decode('utf-8') if exec_result.output[1] else ""
            
            return {
                "stdout": stdout,
                "stderr": stderr,
                "exit_code": exec_result.exit_code
            }
        except Exception as e:
            logging.error(f"Error executing command: {e}")
            return {"error": str(e)}
            
    def read_file(self, path: str) -> Dict[str, Any]:
        """
        Read a file from the container.
        
        Args:
            path: Path to the file
            
        Returns:
            Dict with file content or error
        """
        result = self.exec_command(f"cat {path}")
        if "error" in result:
            return result
        if result["exit_code"] != 0:
            return {"error": f"File not found or cannot be read: {result['stderr']}"}
        return {"content": result["stdout"]}
        
    def write_file(self, path: str, content: str) -> Dict[str, Any]:
        """
        Write a file to the container.
        
        Args:
            path: Path where to write
            content: Content to write
            
        Returns:
            Dict with success status
        """
        if not self.container:
            return {"error": "Container not initialized"}
            
        try:
            # Create tar archive with the file
            tar_stream = io.BytesIO()
            tar = tarfile.open(fileobj=tar_stream, mode='w')
            
            file_data = content.encode('utf-8')
            tarinfo = tarfile.TarInfo(name=os.path.basename(path))
            tarinfo.size = len(file_data)
            tar.addfile(tarinfo, io.BytesIO(file_data))
            tar.close()
            tar_stream.seek(0)
            
            # Put archive into container
            directory = os.path.dirname(path) or '.'
            self.container.put_archive(directory, tar_stream)
            
            return {"success": True}
        except Exception as e:
            logging.error(f"Error writing file: {e}")
            return {"error": str(e)}
            
    def execute_tool(self, tool_name: str, arguments: Dict[str, Any]) -> str:
        """
        Execute a tool and return the result as a string.
        
        Args:
            tool_name: Name of the tool to execute
            arguments: Tool arguments
            
        Returns:
            String result of the tool execution
        """
        if tool_name == "exec_command":
            result = self.exec_command(arguments["command"])
            if "error" in result:
                return f"Error: {result['error']}"
            return f"Exit code: {result['exit_code']}\nStdout:\n{result['stdout']}\nStderr:\n{result['stderr']}"
            
        elif tool_name == "read_file":
            result = self.read_file(arguments["path"])
            if "error" in result:
                return f"Error: {result['error']}"
            return result["content"]
            
        elif tool_name == "write_file":
            result = self.write_file(arguments["path"], arguments["content"])
            if "error" in result:
                return f"Error: {result['error']}"
            return "File written successfully"
            
        elif tool_name == "finish":
            return arguments["solution"]
            
        return f"Unknown tool: {tool_name}"
        
    def build_initial_prompt(self, question: Question) -> str:
        """
        Build the initial system prompt for the agent.
        
        Args:
            question: Question to solve
            
        Returns:
            Formatted prompt string
        """
        if question.question_type == "multi_swe_bench":
            return self._build_msb_prompt(question)
        else:  # einstein_toolkit
            return self._build_et_prompt(question)
            
    def _build_msb_prompt(self, question: Question) -> str:
        """Build prompt for Multi-SWE-bench questions"""
        content = question.content
        return f"""You are solving a scientific software bug fixing task.

Question ID: {question.question_id}
Type: Multi-SWE-bench
Description: {question.description}

Task Details:
- Organization: {content['org']}
- Repository: {content['repo']}
- PR Number: {content['pr_number']}
- Issue Title: {content['issue_title']}
- Issue Body: {content['issue_body']}

Environment:
- Docker image: {question.environment['docker_image']}
- Working directory: {question.environment['working_directory']}

Your goal is to:
1. Understand the bug from the issue description
2. Explore the codebase to locate the problematic code
3. Generate a unified diff patch that fixes the issue

Output format: You must create a unified diff patch (like git diff output).

Available tools:
- exec_command: Run bash commands in the container
- read_file: Read files from the container
- write_file: Write files to the container (for testing)
- finish: Submit your final solution (the patch file)

Strategy:
1. Explore the repository structure
2. Locate the relevant source files mentioned in the issue
3. Read and understand the buggy code
4. Create a fix
5. Generate a unified diff patch
6. Call finish() with the patch as the solution

Important: 
- The patch must be in unified diff format with proper headers (--- a/path +++ b/path)
- When calling finish(), provide ONLY the raw patch content, not explanations or markdown formatting
- Do not wrap the patch in markdown code blocks (```)
- The patch should start with 'diff --git' or '---' and contain only the diff content
"""

    def _build_et_prompt(self, question: Question) -> str:
        """Build prompt for Einstein Toolkit questions"""
        content = question.content
        return f"""You are implementing a scientific computing component for the Einstein Toolkit.

Question ID: {question.question_id}
Type: Einstein Toolkit
Description: {question.description}

Task Details:
- Thorn Name: {content['thorn_name']}
- Source Filename: {content['src_filename']}
- Programming Language: {'.cc' if content['src_filename'].endswith('.cc') else '.F'}

Interface Definition:
{content['interface']}

Schedule Configuration:
{content['schedule']}

Parameters:
{content['param']}

Configuration:
{content['configuration']}

Context/Documentation:
{content.get('context', 'No additional context provided')}

Environment:
- Docker image: {question.environment['docker_image']}
- Working directory: {question.environment['working_directory']}

Your goal is to:
1. Understand the requirements from the interface, schedule, and parameters
2. Implement the function specified in the interface
3. Generate complete source code for {content['src_filename']}

Available tools:
- exec_command: Run bash commands in the container
- read_file: Read files from examples or documentation
- write_file: Write test implementations
- finish: Submit your final solution (the complete source code)

Strategy:
1. Understand the interface requirements
2. Look for similar examples in the codebase if needed
3. Implement the function according to the specification
4. Call finish() with the complete source code

Important: 
- Your solution should be complete, compilable {'.cc' if content['src_filename'].endswith('.cc') else 'Fortran'} code
- When calling finish(), provide ONLY the raw source code, not explanations or markdown formatting
- Do not wrap the code in markdown code blocks (```)
- The code should be ready to compile without any modifications
"""

    def _extract_code_from_markdown(self, text: str) -> str:
        """
        Extract code from markdown code blocks.
        
        Args:
            text: Text potentially containing markdown code blocks
            
        Returns:
            Extracted code, or empty string if no valid code/patch found
        """
        import re
        
        # Try to find ```diff ... ``` blocks first
        diff_pattern = r'```diff\s*\n(.*?)\n```'
        diff_matches = re.findall(diff_pattern, text, re.DOTALL)
        if diff_matches:
            # Return the last diff block found
            return diff_matches[-1].strip()
        
        # Try to find any ``` ... ``` blocks
        code_pattern = r'```[a-zA-Z]*\s*\n(.*?)\n```'
        code_matches = re.findall(code_pattern, text, re.DOTALL)
        if code_matches:
            # Return the last code block found
            return code_matches[-1].strip()
        
        # No code blocks found - check if text looks like valid patch/code
        text = text.strip()
        
        # Check for patch indicators
        patch_indicators = ['diff --git', '--- a/', '+++ b/', '@@', 'Index:', '===']
        has_patch_marker = any(indicator in text for indicator in patch_indicators)
        
        # Check for code indicators (for ET questions)
        code_indicators = ['#include', 'subroutine', 'program ', 'module ', 'class ', 'def ', 'int main']
        has_code_marker = any(indicator in text for indicator in code_indicators)
        
        if has_patch_marker or has_code_marker:
            # Looks like valid content, return it
            return text
        
        # Doesn't look like code or patch - return empty string
        logging.warning("No valid patch or code found in agent output, returning empty string")
        return ""
    
    def solve_question(self, question: Question) -> str:
        """
        Solve a question using the AI agent.
        
        Args:
            question: Question to solve
            
        Returns:
            The solution string (patch or source code)
        """
        try:
            # Initialize container
            self.initialize_container(question)
            
            # Build initial prompt
            system_prompt = self.build_initial_prompt(question)
            
            # Initialize conversation
            self.messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": "Please solve this problem. Start by exploring the environment and understanding the task."}
            ]
            
            # Agent loop
            max_iterations = 30
            solution = None
            
            for iteration in range(max_iterations):
                logging.info(f"Agent iteration {iteration + 1}/{max_iterations}")
                
                # Call OpenAI API
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=self.messages,
                    tools=TOOLS,
                    tool_choice="auto"
                )
                
                message = response.choices[0].message
                self.messages.append(message.to_dict())
                
                # Check if we're done
                if message.content and not message.tool_calls:
                    logging.info("Agent finished without calling finish tool")
                    solution = message.content
                    break
                
                # Process tool calls
                if message.tool_calls:
                    for tool_call in message.tool_calls:
                        tool_name = tool_call.function.name
                        arguments = json.loads(tool_call.function.arguments)
                        
                        logging.info(f"Tool call: {tool_name} with args: {list(arguments.keys())}")
                        
                        # Check for finish
                        if tool_name == "finish":
                            solution = arguments["solution"]
                            logging.info("Agent called finish tool")
                            break
                        
                        # Execute tool
                        result = self.execute_tool(tool_name, arguments)
                        
                        # Add tool result to conversation
                        self.messages.append({
                            "role": "tool",
                            "tool_call_id": tool_call.id,
                            "content": result[:10000]  # Limit result size
                        })
                    
                    if solution:
                        break
                else:
                    # No tool calls and no content, something went wrong
                    logging.warning("No tool calls or content in response")
                    break
            
            if not solution:
                raise ValueError("Agent did not produce a solution within iteration limit")
            
            # Extract code from markdown blocks if present
            solution = self._extract_code_from_markdown(solution)
                
            return solution
            
        finally:
            # Always cleanup
            self.cleanup_container()


def load_questions(question_file: Path, question_id: Optional[str] = None) -> List[Question]:
    """
    Load questions from JSONL file.
    
    Args:
        question_file: Path to JSONL file
        question_id: Optional specific question ID to load
        
    Returns:
        List of Question objects
    """
    questions = []
    with open(question_file, 'r') as f:
        for line in f:
            data = json.loads(line.strip())
            question = Question.from_dict(data)
            
            if question_id and question.question_id != question_id:
                continue
                
            questions.append(question)
            
            if question_id:
                break
    
    return questions


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(
        description="AI Agent for AInsteinBench - Solve scientific computing questions"
    )
    parser.add_argument(
        "--question-file",
        type=Path,
        required=True,
        help="Path to JSONL file containing questions"
    )
    parser.add_argument(
        "--api-key",
        type=str,
        help="OpenAI API key (or set OPENAI_API_KEY env var)"
    )
    parser.add_argument(
        "--model",
        type=str,
        default="gpt-4o",
        help="OpenAI model to use"
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("outputs"),
        help="Directory to save outputs (default: outputs/)"
    )
    parser.add_argument(
        "--question-id",
        type=str,
        help="Specific question ID to solve (optional)"
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=300,
        help="Timeout in seconds per question (default: 300)"
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Enable verbose logging"
    )
    
    args = parser.parse_args()
    
    # Setup logging
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s'
    )
    
    # Get API key
    api_key = args.api_key or os.environ.get("OPENAI_API_KEY")
    if not api_key:
        logging.error("OpenAI API key must be provided via --api-key or OPENAI_API_KEY env var")
        sys.exit(1)
    
    # Create output directory
    args.output_dir.mkdir(parents=True, exist_ok=True)
    
    # Load questions
    logging.info(f"Loading questions from {args.question_file}")
    questions = load_questions(args.question_file, args.question_id)
    logging.info(f"Loaded {len(questions)} question(s)")
    
    if not questions:
        logging.error("No questions loaded")
        sys.exit(1)
    
    # Initialize agent
    agent = DockerAgent(api_key, args.model, args.timeout)
    
    # Solve each question
    for question in questions:
        logging.info(f"\n{'='*80}")
        logging.info(f"Solving question: {question.question_id}")
        logging.info(f"Type: {question.question_type}")
        logging.info(f"Description: {question.description}")
        logging.info(f"{'='*80}\n")
        
        try:
            solution = agent.solve_question(question)
            
            # Determine output filename
            if question.question_type == "multi_swe_bench":
                output_file = args.output_dir / f"{question.question_id}.patch"
            else:  # einstein_toolkit
                src_filename = question.content['src_filename']
                output_file = args.output_dir / f"{question.question_id}_{src_filename}"
            
            # Save solution
            with open(output_file, 'w') as f:
                f.write(solution)
            
            logging.info(f"Solution saved to: {output_file}")
            
        except Exception as e:
            logging.error(f"Error solving question {question.question_id}: {e}", exc_info=True)
            continue
    
    logging.info("\nAll questions processed!")


if __name__ == "__main__":
    main()

