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
QPM (Queries Per Minute) and TPM (Tokens Per Minute) Test for Einstein Toolkit API

This script tests the API performance by measuring:
- QPM: Number of API queries completed per minute
- TPM: Number of tokens processed per minute (input + output)
"""



import os
import sys
import json
import time
import logging
import argparse
import threading
from datetime import datetime
from typing import Dict, List, Any, Optional, Tuple
from statistics import mean, median, stdev
from concurrent.futures import ThreadPoolExecutor, as_completed
import queue

# Third-party imports
import openai

# Import config and API client from ET_evaluator
try:
    from ET_evaluator import ConfigManager, APIClient
except ImportError:
    print("Error: Could not import ConfigManager and APIClient from ET_evaluator.py")
    print("Make sure ET_evaluator.py is in the same directory.")
    sys.exit(1)


class QPMTPMTester:
    """Test API performance measuring QPM and TPM with parallel requests to find limits"""
    
    def __init__(self, config_path: str = "config.json"):
        self.config = ConfigManager(config_path)
        self.results = []
        self.results_lock = threading.Lock()
        
        # Test configurations
        self.test_prompts = [
            "Write a simple C function that adds two integers.",
            "Implement a basic sorting algorithm in C.",
            "Create a function to calculate the factorial of a number.",
            "Write a C function to find the maximum element in an array.",
            "Implement a function to reverse a string in C.",
            "Create a simple linked list node structure in C.",
            "Write a function to check if a number is prime.",
            "Implement binary search in C.",
            "Create a function to calculate Fibonacci numbers.",
            "Write a C function to count vowels in a string."
        ]
        
        # Rate limiting detection
        self.rate_limit_errors = [
            "rate limit", "too many requests", "quota exceeded", 
            "throttle", "429", "502", "503", "504"
        ]
    
    def setup_logging(self):
        """Setup logging for the test"""
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.StreamHandler(sys.stdout),
                logging.FileHandler(f'qpm_tpm_test_{datetime.now().strftime("%Y%m%d_%H%M%S")}.log')
            ]
        )
    
    def count_tokens_estimate(self, text: str) -> int:
        """
        Rough estimation of tokens in text.
        OpenAI typically uses ~4 characters per token on average.
        This is an approximation since we don't have access to the exact tokenizer.
        """
        return len(text) // 4
    
    def create_api_client(self) -> APIClient:
        """Create a new API client instance for thread safety"""
        return APIClient(self.config)
    
    def is_rate_limit_error(self, error_msg: str) -> bool:
        """Check if error message indicates rate limiting"""
        error_lower = str(error_msg).lower()
        return any(keyword in error_lower for keyword in self.rate_limit_errors)
    
    def run_single_query(self, prompt: str, query_id: int, thread_id: int = 0) -> Dict[str, Any]:
        """Run a single API query and measure performance"""
        start_time = time.time()
        
        try:
            # Create thread-local API client for safety
            api_client = self.create_api_client()
            
            # Generate code using the API client
            response = api_client.generate_code(prompt)
            
            end_time = time.time()
            duration = end_time - start_time
            
            if response:
                # Estimate tokens
                input_tokens = self.count_tokens_estimate(prompt)
                output_tokens = self.count_tokens_estimate(response)
                total_tokens = input_tokens + output_tokens
                
                result = {
                    'query_id': query_id,
                    'thread_id': thread_id,
                    'success': True,
                    'duration': duration,
                    'prompt': prompt[:100] + "..." if len(prompt) > 100 else prompt,
                    'response_length': len(response),
                    'input_tokens_est': input_tokens,
                    'output_tokens_est': output_tokens,
                    'total_tokens_est': total_tokens,
                    'tokens_per_second': total_tokens / duration if duration > 0 else 0,
                    'timestamp': datetime.now().isoformat(),
                    'rate_limited': False
                }
                
                logging.info(f"Query {query_id}: Success - {duration:.2f}s, ~{total_tokens} tokens")
                return result
            else:
                end_time = time.time()
                duration = end_time - start_time
                
                result = {
                    'query_id': query_id,
                    'thread_id': thread_id,
                    'success': False,
                    'duration': duration,
                    'prompt': prompt[:100] + "..." if len(prompt) > 100 else prompt,
                    'error': 'No response received',
                    'timestamp': datetime.now().isoformat(),
                    'rate_limited': False
                }
                
                logging.error(f"Query {query_id}: Failed - {duration:.2f}s")
                return result
                
        except Exception as e:
            end_time = time.time()
            duration = end_time - start_time
            
            is_rate_limited = self.is_rate_limit_error(str(e))
            
            result = {
                'query_id': query_id,
                'thread_id': thread_id,
                'success': False,
                'duration': duration,
                'prompt': prompt[:100] + "..." if len(prompt) > 100 else prompt,
                'error': str(e),
                'timestamp': datetime.now().isoformat(),
                'rate_limited': is_rate_limited
            }
            
            logging.error(f"Query {query_id}: Exception - {duration:.2f}s, Error: {e}")
            return result
    
    def run_parallel_worker(self, worker_id: int, prompts_queue: queue.Queue, results_queue: queue.Queue, stop_event: threading.Event):
        """Worker thread that sends API requests"""
        query_count = 0
        while not stop_event.is_set():
            try:
                prompt = prompts_queue.get(timeout=0.1)
                query_count += 1
                
                result = self.run_single_query(prompt, 
                                              query_count + worker_id * 10000,  # Unique ID per worker
                                              worker_id)
                
                results_queue.put(result)
                
                # Add small delay to prevent overwhelming
                time.sleep(0.05)
                
            except queue.Empty:
                continue
            except Exception as e:
                logging.error(f"Worker {worker_id} error: {e}")
                continue
    
    def find_rate_limits(self, max_workers: int = 20, test_duration: int = 300) -> Dict[str, Any]:
        """
        Find API rate limits by gradually increasing parallel requests
        
        Args:
            max_workers: Maximum number of parallel workers to try
            test_duration: Total test duration in seconds
        """
        logging.info(f"Starting rate limit discovery test")
        logging.info(f"Max workers: {max_workers}, Test duration: {test_duration}s")
        
        results_by_worker_count = {}
        
        # Test with increasing number of workers
        for num_workers in range(1, max_workers + 1):
            logging.info(f"\n--- Testing with {num_workers} parallel workers ---")
            
            result = self.run_parallel_test(num_workers, test_duration // max_workers)
            results_by_worker_count[num_workers] = result
            
            # Check if we hit rate limits
            rate_limited_queries = sum(1 for r in result['individual_results'] if r.get('rate_limited', False))
            rate_limit_percentage = rate_limited_queries / len(result['individual_results']) if result['individual_results'] else 0
            
            logging.info(f"Workers: {num_workers}, QPM: {result['qpm_successful']:.1f}, Rate limited: {rate_limit_percentage:.1%}")
            
            # If we hit significant rate limiting (>10%), we've found the limit
            if rate_limit_percentage > 0.1:
                logging.info(f"Rate limit threshold reached at {num_workers} workers")
                break
            
            # Brief pause between tests
            time.sleep(2)
        
        return self.analyze_rate_limit_results(results_by_worker_count)
    
    def run_parallel_test(self, num_workers: int, duration_seconds: int) -> Dict[str, Any]:
        """
        Run parallel test with specified number of workers
        """
        start_time = time.time()
        end_time = start_time + duration_seconds
        
        # Create queues
        prompts_queue = queue.Queue()
        results_queue = queue.Queue()
        stop_event = threading.Event()
        
        # Fill prompts queue
        prompt_count = 0
        while time.time() < end_time:
            prompt = self.test_prompts[prompt_count % len(self.test_prompts)]
            prompts_queue.put(prompt)
            prompt_count += 1
            if prompt_count > 1000:  # Reasonable upper limit
                break
        
        # Start worker threads
        threads = []
        for i in range(num_workers):
            thread = threading.Thread(target=self.run_parallel_worker, 
                                    args=(i, prompts_queue, results_queue, stop_event))
            thread.start()
            threads.append(thread)
        
        # Let workers run for specified duration
        time.sleep(duration_seconds)
        
        # Stop all workers
        stop_event.set()
        for thread in threads:
            thread.join(timeout=2)
        
        # Collect results
        individual_results = []
        while not results_queue.empty():
            try:
                result = results_queue.get_nowait()
                individual_results.append(result)
            except queue.Empty:
                break
        
        actual_duration = time.time() - start_time
        
        return self.calculate_metrics(individual_results, actual_duration, num_workers)
    
    def calculate_metrics(self, individual_results: List[Dict], duration: float, num_workers: int) -> Dict[str, Any]:
        """Calculate performance metrics from results"""
        successful_results = [r for r in individual_results if r['success']]
        rate_limited_results = [r for r in individual_results if r.get('rate_limited', False)]
        
        total_queries = len(individual_results)
        successful_queries = len(successful_results)
        rate_limited_queries = len(rate_limited_results)
        failed_queries = total_queries - successful_queries
        
        # Calculate rates
        qpm_total = (total_queries / duration) * 60 if duration > 0 else 0
        qpm_successful = (successful_queries / duration) * 60 if duration > 0 else 0
        
        # Calculate tokens
        total_tokens = sum(r.get('total_tokens_est', 0) for r in successful_results)
        tpm = (total_tokens / duration) * 60 if duration > 0 else 0
        
        # Response time stats
        response_times = [r['duration'] for r in successful_results]
        
        return {
            'num_workers': num_workers,
            'duration': duration,
            'total_queries': total_queries,
            'successful_queries': successful_queries,
            'failed_queries': failed_queries,
            'rate_limited_queries': rate_limited_queries,
            'success_rate': successful_queries / total_queries if total_queries > 0 else 0,
            'rate_limit_percentage': rate_limited_queries / total_queries if total_queries > 0 else 0,
            'qpm_total': qpm_total,
            'qpm_successful': qpm_successful,
            'tpm_estimated': tpm,
            'total_tokens_estimated': total_tokens,
            'response_time_stats': {
                'mean': mean(response_times) if response_times else 0,
                'median': median(response_times) if response_times else 0,
                'min': min(response_times) if response_times else 0,
                'max': max(response_times) if response_times else 0,
                'std_dev': stdev(response_times) if len(response_times) > 1 else 0
            },
            'individual_results': individual_results
        }
    
    def analyze_rate_limit_results(self, results_by_worker_count: Dict[int, Dict]) -> Dict[str, Any]:
        """Analyze results to find optimal operating parameters"""
        # Find the sweet spot - highest performance before significant rate limiting
        optimal_workers = 1
        max_sustainable_qpm = 0
        max_sustainable_tpm = 0
        
        performance_data = []
        
        for num_workers, result in results_by_worker_count.items():
            rate_limit_pct = result['rate_limit_percentage']
            qpm = result['qpm_successful']
            tpm = result['tpm_estimated']
            
            performance_data.append({
                'workers': num_workers,
                'qpm': qpm,
                'tpm': tpm,
                'rate_limit_percentage': rate_limit_pct,
                'success_rate': result['success_rate']
            })
            
            # Consider it sustainable if rate limiting is under 5%
            if rate_limit_pct < 0.05 and qpm > max_sustainable_qpm:
                optimal_workers = num_workers
                max_sustainable_qpm = qpm
                max_sustainable_tpm = tpm
        
        # Find absolute maximum (even with rate limiting)
        max_observed_qpm = max(r['qpm_successful'] for r in results_by_worker_count.values())
        max_observed_tpm = max(r['tpm_estimated'] for r in results_by_worker_count.values())
        
        return {
            'optimal_workers': optimal_workers,
            'max_sustainable_qpm': max_sustainable_qpm,
            'max_sustainable_tpm': max_sustainable_tpm,
            'max_observed_qpm': max_observed_qpm,
            'max_observed_tpm': max_observed_tpm,
            'performance_data': performance_data,
            'detailed_results': results_by_worker_count,
            'test_timestamp': datetime.now().isoformat(),
            'config': {
                'model': self.config.get('api.model_name'),
                'max_tokens': self.config.get('api.max_tokens'),
                'base_url': self.config.get('api.base_url')
            }
        }
    
    def run_qpm_test(self, duration_minutes: float = 5.0, max_queries: int = 100) -> Dict[str, Any]:
        """
        Run QPM test for specified duration or until max_queries reached
        
        Args:
            duration_minutes: Maximum duration to run test (minutes)
            max_queries: Maximum number of queries to run
        """
        logging.info(f"Starting QPM/TPM test for {duration_minutes} minutes or {max_queries} queries")
        logging.info(f"API Base URL: {self.config.get('api.base_url')}")
        logging.info(f"Model: {self.config.get('api.model_name')}")
        
        start_time = time.time()
        end_time = start_time + (duration_minutes * 60)
        
        query_count = 0
        successful_queries = 0
        failed_queries = 0
        total_tokens = 0
        
        while time.time() < end_time and query_count < max_queries:
            # Select prompt (cycle through test prompts)
            prompt = self.test_prompts[query_count % len(self.test_prompts)]
            
            # Run query
            result = self.run_single_query(prompt, query_count + 1)
            self.results.append(result)
            
            # Update counters
            query_count += 1
            if result['success']:
                successful_queries += 1
                total_tokens += result.get('total_tokens_est', 0)
            else:
                failed_queries += 1
            
            # Brief pause to avoid overwhelming the API (only in simple mode)
            if query_count < max_queries:
                time.sleep(0.1)
        
        actual_duration = time.time() - start_time
        
        # Calculate metrics
        qpm = (query_count / actual_duration) * 60 if actual_duration > 0 else 0
        successful_qpm = (successful_queries / actual_duration) * 60 if actual_duration > 0 else 0
        tpm = (total_tokens / actual_duration) * 60 if actual_duration > 0 else 0
        
        # Calculate response time statistics for successful queries
        successful_results = [r for r in self.results if r['success']]
        response_times = [r['duration'] for r in successful_results]
        
        summary = {
            'test_duration_seconds': actual_duration,
            'test_duration_minutes': actual_duration / 60,
            'total_queries': query_count,
            'successful_queries': successful_queries,
            'failed_queries': failed_queries,
            'success_rate': successful_queries / query_count if query_count > 0 else 0,
            'qpm_total': qpm,
            'qpm_successful': successful_qpm,
            'total_tokens_estimated': total_tokens,
            'tpm_estimated': tpm,
            'response_time_stats': {
                'mean': mean(response_times) if response_times else 0,
                'median': median(response_times) if response_times else 0,
                'min': min(response_times) if response_times else 0,
                'max': max(response_times) if response_times else 0,
                'std_dev': stdev(response_times) if len(response_times) > 1 else 0
            },
            'test_timestamp': datetime.now().isoformat(),
            'config': {
                'model': self.config.get('api.model_name'),
                'max_tokens': self.config.get('api.max_tokens'),
                'base_url': self.config.get('api.base_url')
            }
        }
        
        return summary
    
    def print_rate_limit_results(self, analysis: Dict[str, Any]):
        """Print rate limit discovery results"""
        print(f"\n{'='*80}")
        print("API RATE LIMIT DISCOVERY RESULTS")
        print(f"{'='*80}")
        print(f"Model: {analysis['config']['model']}")
        print(f"Max Tokens: {analysis['config']['max_tokens']}")
        print()
        
        print("🚀 OPTIMAL PERFORMANCE (Sustainable):")
        print(f"  Optimal Workers: {analysis['optimal_workers']}")
        print(f"  Max Sustainable QPM: {analysis['max_sustainable_qpm']:.1f}")
        print(f"  Max Sustainable TPM: {analysis['max_sustainable_tpm']:.0f}")
        print()
        
        print("🔥 ABSOLUTE MAXIMUM (With Rate Limiting):")
        print(f"  Max Observed QPM: {analysis['max_observed_qpm']:.1f}")
        print(f"  Max Observed TPM: {analysis['max_observed_tpm']:.0f}")
        print()
        
        print("📊 PERFORMANCE BY WORKER COUNT:")
        print(f"{'Workers':>8} {'QPM':>8} {'TPM':>8} {'Success%':>8} {'RateLimit%':>10}")
        print("-" * 50)
        
        for data in analysis['performance_data']:
            print(f"{data['workers']:>8} {data['qpm']:>8.1f} {data['tpm']:>8.0f} "
                  f"{data['success_rate']:>7.1%} {data['rate_limit_percentage']:>9.1%}")
        
        print(f"\n{'='*80}")
        
        # Print recommendations
        print("\n💡 RECOMMENDATIONS:")
        print(f"  • Use {analysis['optimal_workers']} parallel workers for sustained load")
        print(f"  • Expected sustainable throughput: {analysis['max_sustainable_qpm']:.0f} QPM")
        print(f"  • Token processing capacity: {analysis['max_sustainable_tpm']:.0f} TPM")
        
        if analysis['max_observed_qpm'] > analysis['max_sustainable_qpm'] * 1.2:
            print(f"  • Short bursts up to {analysis['max_observed_qpm']:.0f} QPM may be possible")
            print("  • Monitor for rate limiting if exceeding sustainable limits")
    
    def print_results(self, summary: Dict[str, Any]):
        """Print test results in a formatted way"""
        print(f"\n{'='*80}")
        print("QPM/TPM TEST RESULTS")
        print(f"{'='*80}")
        print(f"Test Duration: {summary['test_duration_minutes']:.2f} minutes ({summary['test_duration_seconds']:.1f} seconds)")
        print(f"Model: {summary['config']['model']}")
        print(f"Max Tokens: {summary['config']['max_tokens']}")
        print()
        
        print("QUERY PERFORMANCE:")
        print(f"  Total Queries: {summary['total_queries']}")
        print(f"  Successful: {summary['successful_queries']}")
        print(f"  Failed: {summary['failed_queries']}")
        print(f"  Success Rate: {summary['success_rate']:.1%}")
        print()
        
        print("QUERIES PER MINUTE (QPM):")
        print(f"  Total QPM: {summary['qpm_total']:.2f}")
        print(f"  Successful QPM: {summary['qpm_successful']:.2f}")
        print()
        
        print("TOKENS PER MINUTE (TPM):")
        print(f"  Estimated TPM: {summary['tpm_estimated']:.0f}")
        print(f"  Total Tokens Processed: {summary['total_tokens_estimated']:,}")
        print()
        
        print("RESPONSE TIME STATISTICS (seconds):")
        stats = summary['response_time_stats']
        print(f"  Mean: {stats['mean']:.3f}")
        print(f"  Median: {stats['median']:.3f}")
        print(f"  Min: {stats['min']:.3f}")
        print(f"  Max: {stats['max']:.3f}")
        print(f"  Std Dev: {stats['std_dev']:.3f}")
        print(f"{'='*80}")
    
    def save_results(self, summary: Dict[str, Any], output_file: Optional[str] = None):
        """Save detailed results to JSON file"""
        if not output_file:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            output_file = f'qpm_tpm_results_{timestamp}.json'
        
        detailed_results = {
            'summary': summary,
            'individual_queries': self.results
        }
        
        with open(output_file, 'w') as f:
            json.dump(detailed_results, f, indent=2)
        
        logging.info(f"Detailed results saved to: {output_file}")
        return output_file


def main():
    """Main function"""
    parser = argparse.ArgumentParser(description='QPM/TPM Test for Einstein Toolkit API')
    parser.add_argument('--config', default='config.json', help='Configuration file path')
    parser.add_argument('--mode', choices=['simple', 'limits'], default='limits', 
                       help='Test mode: simple (basic test) or limits (find rate limits)')
    parser.add_argument('--duration', type=float, default=5.0, help='Test duration in minutes (simple mode)')
    parser.add_argument('--max-queries', type=int, default=100, help='Maximum number of queries (simple mode)')
    parser.add_argument('--max-workers', type=int, default=20, help='Maximum parallel workers (limits mode)')
    parser.add_argument('--test-duration', type=int, default=300, help='Total test duration in seconds (limits mode)')
    parser.add_argument('--output', help='Output file for detailed results')
    
    args = parser.parse_args()
    
    try:
        # Initialize tester
        tester = QPMTPMTester(args.config)
        tester.setup_logging()
        
        logging.info("QPM/TPM Tester initialized")
        
        if args.mode == 'simple':
            # Run simple test
            logging.info("Running simple QPM/TPM test")
            summary = tester.run_qpm_test(args.duration, args.max_queries)
            tester.print_results(summary)
            output_file = tester.save_results(summary, args.output)
            
        else:
            # Run rate limit discovery
            logging.info("Running rate limit discovery test")
            analysis = tester.find_rate_limits(args.max_workers, args.test_duration)
            tester.print_rate_limit_results(analysis)
            
            # Save results
            if not args.output:
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                args.output = f'rate_limit_analysis_{timestamp}.json'
            
            with open(args.output, 'w') as f:
                json.dump(analysis, f, indent=2)
            
            output_file = args.output
        
        print(f"\nTest completed. Results saved to: {output_file}")
        return 0
        
    except Exception as e:
        logging.error(f"Test failed: {e}")
        print(f"Error: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
