import asyncio
from app.core.intelligence.gateway import llm_gateway
from app.core.intelligence.models import FeedbackTags
from langchain_text_splitters import RecursiveCharacterTextSplitter

class IntelligencePipeline:

    def __init__(self):
        # Configuration for smart chunking
        self.splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=200,
            separators=["\n\n", "\n", ".", " ", ""]
        )

    async def process_async(self, text: str, tenant_id: str) -> dict:
        """
        Parallel Execution Pipeline:
        Fires Classification and Embedding APIs simultaneously.
        """
        if len(text) < 5:
            return {"embedding": None, "metadata": {"status": "skipped"}}
        # 1. Smart Chunking (instead of slicing)
        # For feedback, usually we want the *whole* item if it fits, 
        # or the most relevant chunk.
        # Here we take the first chunk (Intro + Core Issue) for the embedding
        chunks = self.splitter.split_text(text)
        primary_chunk = chunks[0] if chunks else text

        # Fire both tasks at once
        # This is the "Magic" line for latency reduction
        tags_task = asyncio.create_task(llm_gateway.classify_text_async(text, tenant_id))
        vector_task = asyncio.create_task(llm_gateway.get_embedding_async(primary_chunk))

        # Wait for both
        tags, vector = await asyncio.gather(tags_task, vector_task)
        
        # Optimization: Strict Validation
        # If LLM hallucinates a category, Pydantic defaults to "Other" or raises clear error
        try:
            validated_tags = FeedbackTags(**tags).model_dump()
        except Exception as e:
            # Fallback for resiliency
            validated_tags = FeedbackTags(
                category="Other", 
                sentiment_score=0.0, 
                urgency="Low"
            ).model_dump()
            
        return {
            "embedding": vector,
            "metadata": validated_tags
        }

pipeline = IntelligencePipeline()