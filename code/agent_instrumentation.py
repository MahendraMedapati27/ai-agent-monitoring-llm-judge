"""
Example of instrumenting an AI agent with OpenTelemetry.

This module shows how to add tracing to your AI agent code.
"""

from opentelemetry import trace
from code.telemetry_setup import AgentInstrumentation, setup_telemetry
import json
import time
import os
from typing import Dict, Optional

# Load environment variables from .env file
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    # dotenv not installed, will use system environment variables
    pass


class GroqAgentClient:
    """Groq LLM client for agent operations."""
    
    def __init__(self, model_name: str = "llama-3.3-70b-versatile", api_key: Optional[str] = None):
        """
        Initialize Groq client for agent.
        
        Args:
            model_name: Groq model name
            api_key: Groq API key (or set GROQ_API_KEY environment variable)
        """
        try:
            from groq import Groq
        except ImportError:
            raise ImportError("groq package not installed. Install it with: pip install groq")
        
        self.api_key = api_key or os.getenv("GROQ_API_KEY")
        if not self.api_key:
            raise ValueError(
                "Groq API key required. Set GROQ_API_KEY in .env file or environment variable, "
                "or pass api_key parameter. Get your key from: https://console.groq.com/"
            )
        
        self.client = Groq(api_key=self.api_key)
        self.model_name = model_name
    
    def generate(self, prompt: str, temperature: float = 0.7, max_tokens: int = 2000) -> str:
        """
        Generate a response from Groq LLM.
        
        Args:
            prompt: Input prompt
            temperature: Sampling temperature
            max_tokens: Maximum tokens to generate
            
        Returns:
            Generated response text (JSON string)
        """
        try:
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=[
                    {"role": "system", "content": "You are an AI agent that generates data monitoring recommendations. Always respond with valid JSON."},
                    {"role": "user", "content": prompt}
                ],
                temperature=temperature,
                max_tokens=max_tokens,
                response_format={"type": "json_object"}
            )
            return response.choices[0].message.content
        except Exception as e:
            raise RuntimeError(f"Groq API error: {str(e)}")


class MonitoringAgent:
    """
    AI agent that generates monitoring recommendations.
    
    This is an example of how to instrument an agent with OpenTelemetry.
    """
    
    def __init__(self, llm_client, instrumentation: Optional[AgentInstrumentation] = None):
        """
        Initialize the monitoring agent.
        
        Args:
            llm_client: LLM client instance
            instrumentation: OpenTelemetry instrumentation helper
        """
        self.llm_client = llm_client
        self.instrumentation = instrumentation or AgentInstrumentation(trace.get_tracer(__name__))
    
    def generate_recommendation(self, task: Dict) -> Dict:
        """
        Generate a monitoring recommendation with tracing.
        
        Args:
            task: Task dictionary with type and description
            
        Returns:
            Recommendation dictionary
        """
        operation_name = f"generate_{task.get('type', 'recommendation')}"
        prompt = self._build_prompt(task)
        
        with self.instrumentation.trace_agent_call(
            operation_name,
            prompt=prompt,
            model_name=self.llm_client.model_name,
            task_type=task.get("type"),
            task_description=task.get("description", "")[:200]
        ) as span:
            try:
                # Add event: prompt built
                self.instrumentation.add_event(span, "prompt_built", {
                    "prompt_length": len(prompt)
                })
                
                # Generate recommendation
                response_text = self.llm_client.generate(prompt)
                
                # Parse JSON response
                try:
                    response = json.loads(response_text)
                except json.JSONDecodeError:
                    # Try to extract JSON from text if not pure JSON
                    import re
                    json_match = re.search(r'\{.*\}', response_text, re.DOTALL)
                    if json_match:
                        response = json.loads(json_match.group())
                    else:
                        raise ValueError(f"Could not parse JSON from response: {response_text[:200]}")
                
                # Add event: response received
                self.instrumentation.add_event(span, "response_received", {
                    "response_type": response.get("rule_type", "unknown")
                })
                
                # Parse and validate
                recommendation = self._parse_response(response, task)
                
                # Validate recommendation matches task
                is_valid = self._validate_recommendation(recommendation, task)
                
                # Set result
                self.instrumentation.set_result(
                    span,
                    recommendation,
                    success=is_valid,
                    error=None if is_valid else "Recommendation does not match task requirements"
                )
                
                # Add validation result
                span.set_attribute("recommendation_valid", is_valid)
                span.set_attribute("recommendation_type", recommendation.get("rule_type"))
                
                return recommendation
                
            except Exception as e:
                # Set error
                self.instrumentation.set_result(
                    span,
                    None,
                    success=False,
                    error=str(e)
                )
                raise
    
    def _build_prompt(self, task: Dict) -> str:
        """Build prompt from task description."""
        task_type = task.get("type", "general")
        description = task.get("description", "")
        
        if task_type == "cross_field_rule":
            return f"""Generate a cross-field validation rule for the following scenario:
{description}

Provide the rule in JSON format with:
- rule_type: "cross_field"
- description: Clear description of the rule
- fields: List of fields involved
- validation: Validation logic"""
        else:
            return f"""Generate a monitoring recommendation:
{description}

Provide the recommendation in JSON format."""
    
    def _parse_response(self, response: Dict, task: Dict) -> Dict:
        """Parse and validate response."""
        # In production, you'd have more robust parsing
        return response
    
    def _validate_recommendation(self, recommendation: Dict, task: Dict) -> bool:
        """Validate that recommendation matches task requirements."""
        task_type = task.get("type")
        rec_type = recommendation.get("rule_type")
        
        # Check if cross-field task produced cross-field rule
        if task_type == "cross_field_rule":
            return rec_type == "cross_field"
        
        return True


def main():
    """Example usage of instrumented agent."""
    # Set up telemetry
    tracer = setup_telemetry(
        service_name="monitoring-agent",
        s3_bucket="my-traces-bucket",
        console_export=True
    )
    
    # Create instrumentation
    instrumentation = AgentInstrumentation(tracer)
    
    # Create agent with Groq
    try:
        llm_client = GroqAgentClient(model_name="llama-3.3-70b-versatile")
        agent = MonitoringAgent(llm_client, instrumentation)
    except ValueError as e:
        print(f"Error: {e}")
        print("Please set GROQ_API_KEY environment variable")
        return
    
    # Example tasks
    tasks = [
        {
            "type": "cross_field_rule",
            "description": "Field 1: order_timestamp, Field 2: delivery_timestamp. Orders must be delivered after they are placed."
        },
        {
            "type": "single_field_rule",
            "description": "Alert when customer_id is null"
        }
    ]
    
    # Generate recommendations
    for task in tasks:
        print(f"\n{'='*60}")
        print(f"Task: {task['type']}")
        print(f"Description: {task['description']}")
        print(f"{'='*60}")
        
        try:
            recommendation = agent.generate_recommendation(task)
            print(f"\nRecommendation:")
            print(json.dumps(recommendation, indent=2))
        except Exception as e:
            print(f"\nError: {e}")


if __name__ == "__main__":
    main()
