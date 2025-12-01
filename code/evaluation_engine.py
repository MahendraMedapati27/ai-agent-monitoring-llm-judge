"""
Evaluation engine for running LLM-as-judge evaluations on agent outputs.

This module implements the core evaluation logic, including trace retrieval,
evaluation execution, and result storage.
"""

from typing import Dict, List, Optional
import json
from datetime import datetime
import re
from dataclasses import dataclass, asdict
import os

# Load environment variables from .env file
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    # dotenv not installed, will use system environment variables
    pass

# Note: These imports would need to be configured based on your setup
# import boto3
# import snowflake.connector
# from opentelemetry import trace


@dataclass
class EvaluationResult:
    """Structure for evaluation results."""
    trace_id: str
    evaluation_type: str
    score: float
    reasoning: str
    timestamp: datetime
    metadata: Optional[Dict] = None


class GroqLLMClient:
    """
    Groq LLM client for fast inference.
    
    Uses Groq API for high-speed LLM inference, perfect for evaluation tasks.
    """
    
    def __init__(self, model_name: str = "llama-3.3-70b-versatile", api_key: Optional[str] = None):
        """
        Initialize Groq client.
        
        Args:
            model_name: Groq model name (e.g., "llama-3.3-70b-versatile", "mixtral-8x7b-32768")
            api_key: Groq API key (or set GROQ_API_KEY environment variable)
        """
        try:
            from groq import Groq
        except ImportError:
            raise ImportError(
                "groq package not installed. Install it with: pip install groq"
            )
        
        self.api_key = api_key or os.getenv("GROQ_API_KEY")
        if not self.api_key:
            raise ValueError(
                "Groq API key required. Set GROQ_API_KEY in .env file or environment variable, "
                "or pass api_key parameter. Get your key from: https://console.groq.com/"
            )
        
        self.client = Groq(api_key=self.api_key)
        self.model_name = model_name
    
    def generate(self, prompt: str, temperature: float = 0.0, max_tokens: int = 2000) -> str:
        """
        Generate a response from Groq LLM.
        
        Args:
            prompt: Input prompt
            temperature: Sampling temperature (0.0 for deterministic)
            max_tokens: Maximum tokens to generate
            
        Returns:
            Generated response text
        """
        try:
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=[
                    {"role": "system", "content": "You are an expert evaluator. Provide accurate, detailed evaluations."},
                    {"role": "user", "content": prompt}
                ],
                temperature=temperature,
                max_tokens=max_tokens
            )
            return response.choices[0].message.content
        except Exception as e:
            raise RuntimeError(f"Groq API error: {str(e)}")


class EvaluationEngine:
    """Engine for running LLM-as-judge evaluations."""
    
    def __init__(self, llm_client: 'GroqLLMClient', snowflake_config: Optional[Dict] = None):
        """
        Initialize the evaluation engine.
        
        Args:
            llm_client: GroqLLMClient instance
            snowflake_config: Configuration for Snowflake connection
        """
        self.llm_client = llm_client
        self.snowflake_config = snowflake_config
        self.evaluators = self._load_evaluators()
        self.alert_thresholds = {
            'completion_score': 3.0,
            'prompt_adherence': 3.0,
            'answer_relevance': 3.0,
            'clarity': 3.0,
            'completeness': 3.0
        }
    
    def _load_evaluators(self) -> Dict:
        """Load evaluation templates."""
        try:
            from code.evaluation_templates import (
                COMPLETION_SCORE_TEMPLATE,
                PROMPT_ADHERENCE_TEMPLATE,
                ANSWER_RELEVANCE_TEMPLATE,
                CLARITY_TEMPLATE,
                COMPLETENESS_TEMPLATE
            )
            return {
                'completion_score': COMPLETION_SCORE_TEMPLATE,
                'prompt_adherence': PROMPT_ADHERENCE_TEMPLATE,
                'answer_relevance': ANSWER_RELEVANCE_TEMPLATE,
                'clarity': CLARITY_TEMPLATE,
                'completeness': COMPLETENESS_TEMPLATE
            }
        except ImportError:
            # Fallback if templates can't be imported
            return {
                'completion_score': "Evaluate task completion: {{prompts}} -> {{completions}}",
                'prompt_adherence': "Evaluate prompt adherence: {{prompt}} -> {{output}}"
            }
    
    def evaluate_trace(self, trace_id: str) -> Dict[str, EvaluationResult]:
        """
        Evaluate a specific trace.
        
        Args:
            trace_id: Unique identifier for the trace
            
        Returns:
            Dictionary mapping evaluation types to results
        """
        # Query trace data
        trace_data = self._get_trace_data(trace_id)
        
        if not trace_data:
            raise ValueError(f"Trace {trace_id} not found")
        
        # Extract prompt and completion
        prompt = trace_data.get('prompt', '')
        completion = trace_data.get('completion', {})
        
        # Run all evaluations
        results = {}
        for eval_type, template in self.evaluators.items():
            try:
                result = self._run_evaluation(
                    template, 
                    prompt, 
                    completion, 
                    trace_id, 
                    eval_type
                )
                results[eval_type] = result
            except Exception as e:
                print(f"Error evaluating {eval_type} for trace {trace_id}: {e}")
                continue
        
        # Store results
        self._store_evaluation_results(list(results.values()))
        
        # Check for alerts
        alerts = self._check_alerts(results)
        
        return results
    
    def _run_evaluation(
        self, 
        template: str, 
        prompt: str, 
        completion: any, 
        trace_id: str,
        eval_type: str
    ) -> EvaluationResult:
        """
        Run a single evaluation.
        
        Args:
            template: Evaluation template
            prompt: Input prompt
            completion: Agent output
            trace_id: Trace identifier
            eval_type: Type of evaluation
            
        Returns:
            EvaluationResult object
        """
        # Fill template with actual values
        filled_template = self._fill_template(template, prompt, completion)
        
        # Call LLM
        response = self.llm_client.generate(filled_template)
        
        # Parse response
        parsed = self._parse_evaluation_response(response)
        
        return EvaluationResult(
            trace_id=trace_id,
            evaluation_type=eval_type,
            score=parsed.get('score', 0.0),
            reasoning=parsed.get('reasoning', ''),
            timestamp=datetime.now(),
            metadata=parsed.get('metadata', {})
        )
    
    def _fill_template(self, template: str, prompt: str, completion: any) -> str:
        """Fill template with actual values."""
        filled = template
        
        # Handle different template variable formats
        if isinstance(completion, dict):
            completion_str = json.dumps(completion, indent=2)
        else:
            completion_str = str(completion)
        
        # Replace template variables
        filled = filled.replace("{{prompts}}", prompt)
        filled = filled.replace("{{prompt}}", prompt)
        filled = filled.replace("{{completions}}", completion_str)
        filled = filled.replace("{{completion}}", completion_str)
        filled = filled.replace("{{output}}", completion_str)
        filled = filled.replace("{{response}}", completion_str)
        filled = filled.replace("{{user_question}}", prompt)
        filled = filled.replace("{{agent_response}}", completion_str)
        filled = filled.replace("{{question}}", prompt)
        
        return filled
    
    def _parse_evaluation_response(self, response: str) -> Dict:
        """
        Parse evaluation response (handles both JSON and text formats).
        
        Args:
            response: Raw LLM response
            
        Returns:
            Parsed evaluation with score and reasoning
        """
        # Try to extract JSON first
        try:
            json_start = response.find('{')
            json_end = response.rfind('}') + 1
            if json_start != -1 and json_end > json_start:
                json_str = response[json_start:json_end]
                parsed = json.loads(json_str)
                
                # Extract score (handle different field names)
                score = (
                    parsed.get('score') or 
                    parsed.get('Score') or 
                    parsed.get('final_score')
                )
                
                # Extract reasoning
                reasoning = (
                    parsed.get('reasoning') or 
                    parsed.get('Reasoning') or 
                    parsed.get('explanation') or
                    response
                )
                
                return {
                    'score': float(score) if score else None,
                    'reasoning': str(reasoning),
                    'metadata': {k: v for k, v in parsed.items() if k not in ['score', 'reasoning', 'Reasoning', 'explanation']}
                }
        except (json.JSONDecodeError, ValueError) as e:
            pass
        
        # Fallback: extract score from text using regex
        score_match = re.search(r'score[:\s]+(\d+(?:\.\d+)?)', response, re.IGNORECASE)
        reasoning_match = re.search(
            r'reasoning[:\s]+(.+?)(?:\n\n|\n[A-Z]|$)', 
            response, 
            re.IGNORECASE | re.DOTALL
        )
        
        score = float(score_match.group(1)) if score_match else None
        reasoning = reasoning_match.group(1).strip() if reasoning_match else response
        
        return {
            'score': score,
            'reasoning': reasoning,
            'metadata': {}
        }
    
    def _get_trace_data(self, trace_id: str) -> Optional[Dict]:
        """
        Get trace data from storage.
        
        In production, this would query Snowflake or your trace storage.
        For now, returns mock data.
        """
        # Mock implementation - replace with actual Snowflake query
        return {
            'trace_id': trace_id,
            'prompt': 'Generate a cross-field validation rule for timestamp fields',
            'completion': {
                'rule_type': 'single_field',
                'description': 'Alert when id field is null',
                'field': 'id'
            },
            'task_type': 'cross_field_rule'
        }
    
    def _store_evaluation_results(self, results: List[EvaluationResult]):
        """
        Store evaluation results.
        
        In production, this would write to Snowflake or your database.
        """
        # Mock implementation - replace with actual storage logic
        for result in results:
            print(f"Storing evaluation: {result.evaluation_type} = {result.score} for trace {result.trace_id}")
    
    def _check_alerts(self, results: Dict[str, EvaluationResult]) -> List[Dict]:
        """
        Check if any scores trigger alerts.
        
        Args:
            results: Dictionary of evaluation results
            
        Returns:
            List of alert dictionaries
        """
        alerts = []
        
        for eval_type, result in results.items():
            threshold = self.alert_thresholds.get(eval_type)
            
            if threshold and result.score < threshold:
                alert = {
                    'trace_id': result.trace_id,
                    'evaluation_type': eval_type,
                    'score': result.score,
                    'threshold': threshold,
                    'reasoning': result.reasoning,
                    'timestamp': result.timestamp.isoformat()
                }
                alerts.append(alert)
                self._send_alert(alert)
        
        return alerts
    
    def _send_alert(self, alert: Dict):
        """
        Send alert notification.
        
        In production, this would integrate with your alerting system
        (email, Slack, PagerDuty, etc.)
        """
        print(f"\n{'='*60}")
        print(f"ALERT: {alert['evaluation_type']} score {alert['score']} below threshold {alert['threshold']}")
        print(f"Trace ID: {alert['trace_id']}")
        print(f"Reasoning: {alert['reasoning']}")
        print(f"{'='*60}\n")
    
    def set_alert_threshold(self, eval_type: str, threshold: float):
        """Set alert threshold for an evaluation type."""
        self.alert_thresholds[eval_type] = threshold
    
    def get_evaluation_summary(self, trace_id: str) -> Dict:
        """
        Get summary of all evaluations for a trace.
        
        Args:
            trace_id: Trace identifier
            
        Returns:
            Summary dictionary
        """
        results = self.evaluate_trace(trace_id)
        
        summary = {
            'trace_id': trace_id,
            'evaluations': {},
            'overall_score': 0.0,
            'has_alerts': False
        }
        
        scores = []
        for eval_type, result in results.items():
            summary['evaluations'][eval_type] = {
                'score': result.score,
                'reasoning': result.reasoning,
                'below_threshold': result.score < self.alert_thresholds.get(eval_type, 3.0)
            }
            scores.append(result.score)
            if summary['evaluations'][eval_type]['below_threshold']:
                summary['has_alerts'] = True
        
        if scores:
            summary['overall_score'] = sum(scores) / len(scores)
        
        return summary
