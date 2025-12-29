from customer_intel_platform.backend.app.core.intelligence.callbacks import BillingLogger
import litellm
from litellm import completion, embedding, Router
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
from app.core.config import settings
from app.core.intelligence.prompts import prompts
import structlog
import hashlib

logger = structlog.get_logger()

# 1. Configure LiteLLM
litellm.telemetry = False # Disable default callbacks
litellm.enable_cache = True # Uses local memory by default, can configure Redis

class EnterpriseLLMGateway:
    def __init__(self):
        # 2. Define Fallback Router
        # If OpenAI throws 500 or RateLimit, it tries Azure/Anthropic automatically
        self.router = Router(
            model_list=[
                {
                    "model_name": "gpt-4o",
                    "litellm_params": {"model": "gpt-4o", "api_key": settings.OPENAI_API_KEY}
                },
                {
                    "model_name": "gpt-4o", # Fallback alias
                    "litellm_params": {"model": "azure/gpt-4o-deployment", "api_key": settings.AZURE_API_KEY}
                }
            ]
        )
        litellm.callbacks = [BillingLogger()]

    def _get_cache_key(self, text: str, model: str) -> str:
        """Generate deterministic key for semantic caching"""
        raw = f"{model}:{text}"
        return hashlib.sha256(raw.encode()).hexdigest()

    @retry(
        stop=stop_after_attempt(3), 
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type(litellm.ServiceUnavailableError)
    )
    async def classify_text(self, text: str, tenant_id: str) -> dict:
        """
        Classifies text with Cost Tracking and Fallbacks.
        """
        # Load Prompt
        prompt_data = prompts.get(settings.PROMPT_VERSION)
        
        try:
            response = self.router.completion(
                model=settings.LLM_PRIMARY_MODEL,
                messages=[
                    {"role": "system", "content": prompt_data["classification_system"]},
                    {"role": "user", "content": prompt_data["classification_user"].format(text=text)}
                ],
                functions=[prompt_data["schema"]],
                function_call={"name": "tag_feedback"},
                user=tenant_id, # For billing tracking
                metadata={"tenant_id": tenant_id, "task": "classification"}
            )
            
            # Log Costs (Crucial for Enterprise Billing)
            cost = litellm.completion_cost(completion_response=response)
            logger.info("llm_cost", tenant_id=tenant_id, cost=cost, model=response.model)
            
            import json
            raw_args = response.choices[0].message.function_call.arguments
            return json.loads(raw_args)

        except Exception as e:
            logger.error("llm_fatal_error", error=str(e), tenant_id=tenant_id)
            raise e

    async def get_embedding_async(self, text: str, dimensions: int = 512) -> list[float]:
        """
        Generates a compressed embedding.
        Default 1536 -> 512 dims (3x savings).
        """
        response = await litellm.aembedding(
            model=settings.LLM_EMBEDDING_MODEL, # text-embedding-3-small
            input=[text],
            # OpenAI specific: Request reduced dimensions directly
            dimensions=dimensions 
        )
        return response['data'][0]['embedding']

llm_gateway = EnterpriseLLMGateway()