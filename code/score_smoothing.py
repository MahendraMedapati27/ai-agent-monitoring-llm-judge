"""
Score smoothing utilities to handle evaluation noise and hallucinations.

This module implements techniques to reduce random fluctuations in LLM-as-judge
evaluation scores, including moving averages and re-evaluation strategies.
"""

import numpy as np
from collections import deque
from typing import List, Optional, Dict
from dataclasses import dataclass


@dataclass
class EvaluationResult:
    """Structure for evaluation results."""
    score: float
    reasoning: str
    timestamp: Optional[float] = None
    evaluation_type: Optional[str] = None


class ScoreSmoother:
    """
    Smooth evaluation scores to reduce noise from evaluation hallucinations.
    
    Uses a moving average window to reduce random fluctuations while still
    capturing real changes in agent performance.
    """
    
    def __init__(self, window_size: int = 5):
        """
        Initialize the score smoother.
        
        Args:
            window_size: Number of recent scores to include in moving average
        """
        self.window_size = window_size
        self.score_history = deque(maxlen=window_size)
    
    def add_score(self, score: float) -> float:
        """
        Add a new score and return the smoothed value.
        
        Args:
            score: New evaluation score to add
            
        Returns:
            Smoothed score (moving average)
        """
        self.score_history.append(score)
        return self.get_smoothed_score()
    
    def get_smoothed_score(self) -> float:
        """
        Calculate the moving average of recent scores.
        
        Returns:
            Average of scores in the window, or 0.0 if no scores
        """
        if len(self.score_history) == 0:
            return 0.0
        if len(self.score_history) < 2:
            return self.score_history[0]
        return np.mean(list(self.score_history))
    
    def get_score_std(self) -> float:
        """
        Get the standard deviation of recent scores.
        
        Returns:
            Standard deviation, or 0.0 if insufficient data
        """
        if len(self.score_history) < 2:
            return 0.0
        return np.std(list(self.score_history))
    
    def should_alert(self, threshold: float = 3.0) -> bool:
        """
        Check if smoothed score is below threshold.
        
        Args:
            threshold: Score threshold for alerting
            
        Returns:
            True if smoothed score is below threshold
        """
        return self.get_smoothed_score() < threshold
    
    def is_stable(self, max_std: float = 0.5) -> bool:
        """
        Check if scores are stable (low variance).
        
        Args:
            max_std: Maximum standard deviation for stability
            
        Returns:
            True if scores are stable
        """
        return self.get_score_std() < max_std
    
    def reset(self):
        """Clear the score history."""
        self.score_history.clear()


class ReEvaluationHandler:
    """
    Handle re-evaluation of borderline scores.
    
    When scores fall in a "soft failure" zone (not clearly good or bad),
    automatically re-run the evaluation to reduce false positives/negatives.
    """
    
    def __init__(self, lower_threshold: float = 2.5, upper_threshold: float = 3.5):
        """
        Initialize the re-evaluation handler.
        
        Args:
            lower_threshold: Lower bound of soft failure zone
            upper_threshold: Upper bound of soft failure zone
        """
        self.lower_threshold = lower_threshold
        self.upper_threshold = upper_threshold
    
    def should_reevaluate(self, score: float) -> bool:
        """
        Determine if a score is in the 'soft failure' zone.
        
        Args:
            score: Evaluation score to check
            
        Returns:
            True if score is in the borderline zone
        """
        return self.lower_threshold <= score <= self.upper_threshold
    
    def evaluate_with_retry(
        self, 
        evaluator, 
        input_data: dict, 
        max_retries: int = 2
    ) -> Dict:
        """
        Evaluate and retry if score is borderline.
        
        Args:
            evaluator: Evaluation function that takes input_data and returns EvaluationResult
            input_data: Input data for evaluation
            max_retries: Maximum number of re-evaluation attempts
            
        Returns:
            Dictionary with final score, reasoning, and retry count
        """
        results = []
        
        for attempt in range(max_retries):
            result = evaluator(input_data)
            results.append(result)
            
            # If score is clearly good or bad, no need to retry
            if not self.should_reevaluate(result.score):
                break
        
        # If we have multiple results, use the most consistent one
        if len(results) > 1:
            scores = [r.score for r in results]
            # Use the median score as it's more robust to outliers
            final_score = float(np.median(scores))
            
            # Use the reasoning from the evaluation closest to the median
            closest_idx = int(np.argmin([abs(r.score - final_score) for r in results]))
            
            return {
                'score': final_score,
                'reasoning': results[closest_idx].reasoning,
                'retries': len(results),
                'all_scores': scores,
                'score_std': float(np.std(scores))
            }
        
        return {
            'score': results[0].score,
            'reasoning': results[0].reasoning,
            'retries': 1,
            'all_scores': [results[0].score],
            'score_std': 0.0
        }


class AdaptiveThreshold:
    """
    Adaptive threshold that adjusts based on historical performance.
    
    Instead of using a fixed threshold, this class learns what "normal"
    performance looks like and adjusts alert thresholds accordingly.
    """
    
    def __init__(self, initial_threshold: float = 3.0, learning_rate: float = 0.1):
        """
        Initialize adaptive threshold.
        
        Args:
            initial_threshold: Starting threshold value
            learning_rate: How quickly to adjust (0-1)
        """
        self.threshold = initial_threshold
        self.learning_rate = learning_rate
        self.score_history = []
    
    def update(self, score: float, was_alert: bool, was_false_positive: bool = False):
        """
        Update threshold based on new score and alert outcome.
        
        Args:
            score: New evaluation score
            was_alert: Whether an alert was triggered
            was_false_positive: Whether the alert was a false positive
        """
        self.score_history.append(score)
        
        # If false positive, raise threshold slightly
        if was_alert and was_false_positive:
            self.threshold += self.learning_rate * 0.1
        
        # If we missed a real issue, lower threshold slightly
        # (This would require manual feedback)
        # For now, we just track the mean
        if len(self.score_history) > 10:
            mean_score = np.mean(self.score_history[-10:])
            # Adjust threshold toward mean (with constraints)
            self.threshold = (
                self.threshold * (1 - self.learning_rate) + 
                mean_score * self.learning_rate
            )
            # Keep threshold in reasonable bounds
            self.threshold = max(2.0, min(4.5, self.threshold))
    
    def should_alert(self, score: float) -> bool:
        """
        Check if score should trigger an alert.
        
        Args:
            score: Evaluation score to check
            
        Returns:
            True if score is below threshold
        """
        return score < self.threshold
    
    def get_threshold(self) -> float:
        """Get current threshold value."""
        return self.threshold


class EnsembleEvaluator:
    """
    Combine multiple evaluation results for more robust scoring.
    
    Uses multiple evaluation strategies or models and aggregates their results.
    """
    
    def __init__(self, evaluators: List, aggregation_method: str = 'median'):
        """
        Initialize ensemble evaluator.
        
        Args:
            evaluators: List of evaluator functions
            aggregation_method: How to combine scores ('mean', 'median', 'mode')
        """
        self.evaluators = evaluators
        self.aggregation_method = aggregation_method
    
    def evaluate(self, input_data: dict) -> Dict:
        """
        Run all evaluators and aggregate results.
        
        Args:
            input_data: Input data for evaluation
            
        Returns:
            Aggregated evaluation result
        """
        results = []
        for evaluator in self.evaluators:
            try:
                result = evaluator(input_data)
                results.append(result)
            except Exception as e:
                print(f"Evaluator failed: {e}")
                continue
        
        if not results:
            raise ValueError("All evaluators failed")
        
        scores = [r.score for r in results]
        
        # Aggregate scores
        if self.aggregation_method == 'median':
            final_score = float(np.median(scores))
        elif self.aggregation_method == 'mean':
            final_score = float(np.mean(scores))
        elif self.aggregation_method == 'mode':
            # Round to nearest integer for mode
            rounded_scores = [round(s) for s in scores]
            final_score = float(max(set(rounded_scores), key=rounded_scores.count))
        else:
            final_score = float(np.median(scores))
        
        # Combine reasoning from all evaluators
        reasoning_parts = [f"Evaluator {i+1}: {r.reasoning}" for i, r in enumerate(results)]
        combined_reasoning = "\n\n".join(reasoning_parts)
        
        return {
            'score': final_score,
            'reasoning': combined_reasoning,
            'individual_scores': scores,
            'score_std': float(np.std(scores)),
            'num_evaluators': len(results)
        }
