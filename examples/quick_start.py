"""
Quick start example demonstrating LLM-as-judge evaluation.

This script shows a complete example of:
1. Setting up telemetry
2. Instrumenting an agent
3. Running evaluations
4. Handling alerts
"""

import os

# Load environment variables from .env file
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    # dotenv not installed, will use system environment variables
    pass

from code.telemetry_setup import setup_telemetry, AgentInstrumentation
from code.agent_instrumentation import MonitoringAgent, GroqAgentClient
from code.evaluation_engine import EvaluationEngine, GroqLLMClient
from code.score_smoothing import ScoreSmoother, ReEvaluationHandler
import json


def main():
    """Run a complete example workflow."""
    print("=" * 60)
    print("LLM-as-Judge Evaluation - Quick Start Example")
    print("=" * 60)
    
    # Step 1: Set up telemetry
    print("\n1. Setting up OpenTelemetry...")
    tracer = setup_telemetry(
        service_name="monitoring-agent-demo",
        console_export=True
    )
    instrumentation = AgentInstrumentation(tracer)
    print("✓ Telemetry configured")
    
    # Step 2: Create and instrument agent
    print("\n2. Creating monitoring agent with Groq...")
    try:
        llm_client = GroqAgentClient(model_name="llama-3.3-70b-versatile")
        agent = MonitoringAgent(llm_client, instrumentation)
        print("✓ Agent created and instrumented with Groq")
    except ValueError as e:
        print(f"✗ Error: {e}")
        print("   Please set GROQ_API_KEY environment variable")
        return
    
    # Step 3: Generate a recommendation
    print("\n3. Generating recommendation...")
    task = {
        "type": "cross_field_rule",
        "description": "Field 1: order_timestamp, Field 2: delivery_timestamp. Orders must be delivered after they are placed."
    }
    
    recommendation = agent.generate_recommendation(task)
    print(f"✓ Recommendation generated:")
    print(json.dumps(recommendation, indent=2))
    
    # Step 4: Set up evaluation engine
    print("\n4. Setting up evaluation engine with Groq...")
    try:
        eval_llm_client = GroqLLMClient(model_name="llama-3.3-70b-versatile")
        evaluation_engine = EvaluationEngine(eval_llm_client)
        print("✓ Evaluation engine ready with Groq")
    except ValueError as e:
        print(f"✗ Error: {e}")
        print("   Please set GROQ_API_KEY environment variable")
        return
    
    # Step 5: Run evaluation (mock - would use actual trace)
    print("\n5. Running evaluation...")
    print("   (In production, this would query traces from Snowflake)")
    
    # Simulate evaluation
    prompt = f"Generate a cross-field validation rule: {task['description']}"
    completion = recommendation
    
    # Create a mock trace evaluation
    from code.evaluation_templates import COMPLETION_SCORE_TEMPLATE
    filled_template = COMPLETION_SCORE_TEMPLATE.replace("{{prompts}}", prompt)
    filled_template = filled_template.replace("{{completions}}", json.dumps(completion))
    
    # In production, this would call the LLM
    print("   Evaluation would check:")
    print("   - Does the output match the task type?")
    print("   - Are all required fields present?")
    print("   - Is the validation logic correct?")
    
    # Step 6: Score smoothing example
    print("\n6. Demonstrating score smoothing...")
    smoother = ScoreSmoother(window_size=5)
    
    # Simulate some scores
    scores = [4.2, 4.0, 3.8, 2.1, 4.3]  # One low score (potential false positive)
    print("   Raw scores:", scores)
    
    smoothed_scores = []
    for score in scores:
        smoothed = smoother.add_score(score)
        smoothed_scores.append(smoothed)
        print(f"   Score: {score:.1f} → Smoothed: {smoothed:.2f}")
    
    print(f"   Final smoothed score: {smoothed_scores[-1]:.2f}")
    
    # Step 7: Re-evaluation handler example
    print("\n7. Demonstrating re-evaluation for borderline scores...")
    re_eval_handler = ReEvaluationHandler(lower_threshold=2.5, upper_threshold=3.5)
    
    borderline_score = 2.8
    should_retry = re_eval_handler.should_reevaluate(borderline_score)
    print(f"   Score: {borderline_score}")
    print(f"   Should re-evaluate: {should_retry}")
    print("   (In production, this would automatically re-run the evaluation)")
    
    # Step 8: Alert example
    print("\n8. Alert handling...")
    threshold = 3.0
    final_score = smoothed_scores[-1]
    
    if final_score < threshold:
        print(f"   ⚠️  ALERT: Score {final_score:.2f} below threshold {threshold}")
        print("   Action: Investigate agent output and prompt")
    else:
        print(f"   ✓ Score {final_score:.2f} above threshold {threshold}")
    
    print("\n" + "=" * 60)
    print("Example complete!")
    print("=" * 60)
    print("\nNext steps:")
    print("1. Configure S3 and Snowflake connections")
    print("2. Run the Streamlit dashboard: streamlit run streamlit_app/app.py")
    print("3. Set up continuous evaluation pipeline")
    print("4. Monitor your agent performance using Groq for fast inference")


if __name__ == "__main__":
    main()
