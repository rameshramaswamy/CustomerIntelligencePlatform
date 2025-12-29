# Create a custom callback for LiteLLM
from litellm.integrations.custom_logger import CustomLogger
import structlog

logger = structlog.get_logger()

class BillingLogger(CustomLogger):
    def log_success_event(self, kwargs, response_obj, start_time, end_time):
        try:
            # Extract metadata passed in completion()
            metadata = kwargs.get("litellm_params", {}).get("metadata", {})
            tenant_id = metadata.get("tenant_id", "unknown")
            
            # Calculate cost
            # In real impl, use litellm.completion_cost(response_obj)
            
            # Log structured event for Datadog/Splunk to pick up
            logger.info(
                "billing_event",
                tenant_id=tenant_id,
                tokens_prompt=response_obj.usage.prompt_tokens,
                tokens_completion=response_obj.usage.completion_tokens,
                model=response_obj.model
            )
        except Exception:
            pass

# Register logic in gateway __init__
