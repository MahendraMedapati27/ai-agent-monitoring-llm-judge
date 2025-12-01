"""
Continuous evaluation pipeline for monitoring agent outputs in real-time.

This module implements a continuous evaluation loop that periodically
checks for new traces and evaluates them.
"""

import time
import os
from datetime import datetime, timedelta
from typing import List, Optional
from code.evaluation_engine import EvaluationEngine
import logging

# Load environment variables from .env file
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    # dotenv not installed, will use system environment variables
    pass

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ContinuousEvaluator:
    """
    Continuously evaluate new traces.
    
    This class runs in a loop, periodically checking for new traces
    that haven't been evaluated yet and running evaluations on them.
    """
    
    def __init__(
        self, 
        evaluation_engine: EvaluationEngine, 
        check_interval: int = 300,
        batch_size: int = 10
    ):
        """
        Initialize continuous evaluator.
        
        Args:
            evaluation_engine: EvaluationEngine instance
            check_interval: Seconds between checks for new traces
            batch_size: Number of traces to evaluate per batch
        """
        self.evaluation_engine = evaluation_engine
        self.check_interval = check_interval
        self.batch_size = batch_size
        self.last_check_time = datetime.now() - timedelta(hours=1)
        self.running = False
        self.evaluated_traces = set()
    
    def run(self):
        """Run continuous evaluation loop."""
        self.running = True
        logger.info("Starting continuous evaluator...")
        
        while self.running:
            try:
                # Get new traces since last check
                new_traces = self._get_new_traces()
                
                if new_traces:
                    logger.info(f"Found {len(new_traces)} new traces to evaluate")
                    
                    # Evaluate in batches
                    for i in range(0, len(new_traces), self.batch_size):
                        batch = new_traces[i:i + self.batch_size]
                        self._evaluate_batch(batch)
                
                self.last_check_time = datetime.now()
                
                # Wait before next check
                logger.info(f"Waiting {self.check_interval} seconds before next check...")
                time.sleep(self.check_interval)
                
            except KeyboardInterrupt:
                logger.info("Received interrupt signal, stopping...")
                self.running = False
                break
            except Exception as e:
                logger.error(f"Error in evaluation loop: {e}", exc_info=True)
                # Wait a bit before retrying
                time.sleep(60)
    
    def stop(self):
        """Stop the continuous evaluator."""
        self.running = False
        logger.info("Stopping continuous evaluator...")
    
    def _get_new_traces(self) -> List[str]:
        """
        Get trace IDs that haven't been evaluated yet.
        
        In production, this would query Snowflake for traces created
        since last_check_time that don't have evaluation results.
        
        Returns:
            List of trace IDs to evaluate
        """
        # Mock implementation - replace with actual Snowflake query
        # Example query:
        # SELECT trace_id
        # FROM traces_table
        # WHERE created_at > :last_check_time
        #   AND trace_id NOT IN (
        #       SELECT DISTINCT trace_id FROM evaluation_results
        #   )
        # LIMIT :batch_size
        
        # For demo, return empty list
        return []
    
    def _evaluate_batch(self, trace_ids: List[str]):
        """
        Evaluate a batch of traces.
        
        Args:
            trace_ids: List of trace IDs to evaluate
        """
        for trace_id in trace_ids:
            if trace_id in self.evaluated_traces:
                continue
            
            try:
                logger.info(f"Evaluating trace {trace_id}...")
                results = self.evaluation_engine.evaluate_trace(trace_id)
                
                # Log results
                for eval_type, result in results.items():
                    logger.info(
                        f"  {eval_type}: {result.score}/5 - {result.reasoning[:100]}"
                    )
                
                self.evaluated_traces.add(trace_id)
                
            except Exception as e:
                logger.error(f"Error evaluating trace {trace_id}: {e}")
                continue


def main():
    """Example usage of continuous evaluator."""
    from code.evaluation_engine import EvaluationEngine, GroqLLMClient
    
    # Initialize components with Groq
    try:
        llm_client = GroqLLMClient(model_name="llama-3.3-70b-versatile")
        engine = EvaluationEngine(llm_client)
    except ValueError as e:
        logger.error(f"Failed to initialize Groq client: {e}")
        logger.error("Please set GROQ_API_KEY environment variable")
        return
    
    # Create continuous evaluator
    evaluator = ContinuousEvaluator(
        evaluation_engine=engine,
        check_interval=300,  # Check every 5 minutes
        batch_size=10
    )
    
    # Run (this will run indefinitely until interrupted)
    try:
        evaluator.run()
    except KeyboardInterrupt:
        evaluator.stop()


if __name__ == "__main__":
    main()
