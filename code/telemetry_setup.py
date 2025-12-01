"""
OpenTelemetry setup for collecting traces from AI agents.

This module sets up OpenTelemetry instrumentation to collect traces,
spans, and metadata from AI agent operations.
"""

from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.sdk.resources import Resource
from opentelemetry.trace import Status, StatusCode
import json
from typing import Optional, Dict, Any
import time

# Note: In production, you would use actual exporters
# from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
# import boto3


# Note: In production, use OpenTelemetry Collector to handle export to S3,
# rather than writing a custom exporter. This is illustrative code.
from opentelemetry.sdk.trace.export import SpanExporter, SpanExportResult

class S3TraceExporter(SpanExporter):
    """
    Export traces to S3 for later processing.
    
    This is a simplified example. In production, use OpenTelemetry Collector
    with an S3 exporter or OTLP exporter to a collector that handles S3.
    """
    
    def __init__(self, bucket_name: str, prefix: str = "traces/"):
        """
        Initialize S3 trace exporter.
        
        Args:
            bucket_name: S3 bucket name
            prefix: S3 key prefix for traces
        """
        self.bucket_name = bucket_name
        self.prefix = prefix
        # In production: self.s3_client = boto3.client('s3')
    
    def export(self, spans):
        """
        Export spans to S3.
        
        Args:
            spans: List of span objects to export
            
        Returns:
            SpanExportResult indicating success or failure
        """
        try:
            for span in spans:
                trace_data = {
                    'trace_id': format(span.context.trace_id, '032x'),
                    'span_id': format(span.context.span_id, '016x'),
                    'name': span.name,
                    'start_time': span.start_time,
                    'end_time': span.end_time,
                    'duration_ns': span.end_time - span.start_time,
                    'attributes': dict(span.attributes) if span.attributes else {},
                    'events': [
                        {
                            'name': e.name,
                            'timestamp': e.timestamp,
                            'attributes': dict(e.attributes) if e.attributes else {}
                        }
                        for e in span.events
                    ],
                    'status': {
                        'status_code': span.status.status_code.name if span.status else None,
                        'description': span.status.description if span.status else None
                    }
                }
                
                # In production, actually write to S3:
                # key = f"{self.prefix}{trace_data['trace_id']}/{trace_data['span_id']}.json"
                # self.s3_client.put_object(
                #     Bucket=self.bucket_name,
                #     Key=key,
                #     Body=json.dumps(trace_data, default=str)
                # )
                
                # For demo purposes, just print
                print(f"Would export trace to s3://{self.bucket_name}/{self.prefix}{trace_data['trace_id']}/{trace_data['span_id']}.json")
            
            return SpanExportResult.SUCCESS
        except Exception as e:
            # In production, log this properly
            print(f"Failed to export spans to S3: {e}")
            return SpanExportResult.FAILURE
    
    def shutdown(self):
        """Shutdown the exporter."""
        pass


class ConsoleTraceExporter:
    """Export traces to console for debugging."""
    
    def export(self, spans):
        """Export spans to console."""
        for span in spans:
            print(f"Trace: {span.name}")
            print(f"  Trace ID: {format(span.context.trace_id, '032x')}")
            print(f"  Span ID: {format(span.context.span_id, '016x')}")
            print(f"  Duration: {(span.end_time - span.start_time) / 1e9:.3f}s")
            if span.attributes:
                print(f"  Attributes: {dict(span.attributes)}")
            print()


def setup_telemetry(
    service_name: str = "monitoring-agent",
    s3_bucket: Optional[str] = None,
    s3_prefix: str = "traces/",
    console_export: bool = False
):
    """
    Set up OpenTelemetry tracing.
    
    Args:
        service_name: Name of the service being instrumented
        s3_bucket: S3 bucket name for trace export (optional)
        s3_prefix: S3 key prefix for traces
        console_export: Whether to also export to console
    """
    # Create resource
    resource = Resource.create({
        "service.name": service_name,
        "service.version": "1.0.0"
    })
    
    # Set up tracer provider
    trace.set_tracer_provider(TracerProvider(resource=resource))
    tracer_provider = trace.get_tracer_provider()
    
    # Add exporters
    if s3_bucket:
        s3_exporter = S3TraceExporter(s3_bucket, s3_prefix)
        span_processor = BatchSpanProcessor(s3_exporter)
        tracer_provider.add_span_processor(span_processor)
    
    if console_export:
        console_exporter = ConsoleTraceExporter()
        console_processor = BatchSpanProcessor(console_exporter)
        tracer_provider.add_span_processor(console_processor)
    
    return trace.get_tracer(__name__)


def get_tracer(name: Optional[str] = None):
    """Get a tracer instance."""
    return trace.get_tracer(name or __name__)


class AgentInstrumentation:
    """
    Helper class for instrumenting AI agent operations.
    
    Provides convenient methods for adding tracing to agent code.
    """
    
    def __init__(self, tracer):
        """
        Initialize instrumentation.
        
        Args:
            tracer: OpenTelemetry tracer instance
        """
        self.tracer = tracer
    
    def trace_agent_call(
        self,
        operation_name: str,
        prompt: str,
        model_name: Optional[str] = None,
        **attributes
    ):
        """
        Context manager for tracing agent calls.
        
        Usage:
            with instrumentation.trace_agent_call("generate_recommendation", prompt) as span:
                result = agent.generate(prompt)
                span.set_attribute("result_type", result.get("type"))
        
        Args:
            operation_name: Name of the operation
            prompt: Input prompt
            model_name: LLM model name
            **attributes: Additional attributes to set on the span
        """
        return self.tracer.start_as_current_span(
            operation_name,
            attributes={
                "operation": operation_name,
                "prompt": prompt[:500],  # Truncate long prompts
                "model": model_name,
                **attributes
            }
        )
    
    def add_event(self, span, event_name: str, attributes: Optional[Dict[str, Any]] = None):
        """
        Add an event to the current span.
        
        Args:
            span: Current span
            event_name: Name of the event
            attributes: Event attributes
        """
        span.add_event(event_name, attributes or {})
    
    def set_result(self, span, result: Any, success: bool = True, error: Optional[str] = None):
        """
        Set result attributes on a span.
        
        Args:
            span: Current span
            result: Agent result/output
            success: Whether the operation succeeded
            error: Error message if failed
        """
        if isinstance(result, dict):
            # Extract key information
            span.set_attribute("result_type", result.get("type", "unknown"))
            span.set_attribute("result_keys", list(result.keys()))
            
            # Store full result (truncated if too long)
            result_str = json.dumps(result)
            if len(result_str) > 1000:
                result_str = result_str[:1000] + "..."
            span.set_attribute("result", result_str)
        else:
            span.set_attribute("result", str(result)[:500])
        
        span.set_attribute("success", success)
        if error:
            span.set_attribute("error", error)
            span.set_status(Status(StatusCode.ERROR, error))
        else:
            span.set_status(Status(StatusCode.OK))


# Example usage
if __name__ == "__main__":
    # Set up telemetry
    tracer = setup_telemetry(
        service_name="monitoring-agent",
        s3_bucket="my-traces-bucket",
        console_export=True
    )
    
    # Create instrumentation helper
    instrumentation = AgentInstrumentation(tracer)
    
    # Example: Trace an agent operation
    with instrumentation.trace_agent_call(
        "generate_recommendation",
        prompt="Generate a cross-field validation rule",
        model_name="gpt-4"
    ) as span:
        # Simulate agent work
        time.sleep(0.1)
        
        # Add events
        instrumentation.add_event(span, "prompt_processed")
        
        # Simulate result
        result = {
            "rule_type": "cross_field",
            "description": "start_time < end_time",
            "fields": ["start_time", "end_time"]
        }
        
        # Set result
        instrumentation.set_result(span, result, success=True)
        
        print("Trace completed!")
