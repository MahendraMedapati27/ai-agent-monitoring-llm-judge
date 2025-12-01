"""
LLM-as-Judge Evaluation System

A comprehensive system for evaluating AI agent outputs using LLM-as-judge
methodology with OpenTelemetry integration.
"""

__version__ = "1.0.0"

# Use relative imports to avoid circular import issues
from .evaluation_engine import EvaluationEngine, GroqLLMClient
from .evaluation_templates import (
    COMPLETION_SCORE_TEMPLATE,
    PROMPT_ADHERENCE_TEMPLATE,
    ANSWER_RELEVANCE_TEMPLATE,
    CLARITY_TEMPLATE,
    COMPLETENESS_TEMPLATE
)
from .score_smoothing import (
    ScoreSmoother,
    ReEvaluationHandler,
    AdaptiveThreshold,
    EnsembleEvaluator
)
from .telemetry_setup import setup_telemetry, AgentInstrumentation

__all__ = [
    "EvaluationEngine",
    "GroqLLMClient",
    "COMPLETION_SCORE_TEMPLATE",
    "PROMPT_ADHERENCE_TEMPLATE",
    "ANSWER_RELEVANCE_TEMPLATE",
    "CLARITY_TEMPLATE",
    "COMPLETENESS_TEMPLATE",
    "ScoreSmoother",
    "ReEvaluationHandler",
    "AdaptiveThreshold",
    "EnsembleEvaluator",
    "setup_telemetry",
    "AgentInstrumentation",
]
