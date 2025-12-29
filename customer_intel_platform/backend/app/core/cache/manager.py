import hashlib
import json
from redis import Redis
from sqlalchemy import text, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.intelligence.gateway import llm_gateway
import structlog

logger = structlog.get_logger()
redis_client = Redis.from_url(settings.REDIS_URL)

class SemanticCache:
    def __init__(self, threshold: float = 0.95):
        self.threshold = threshold

    def _hash(self, text: str) -> str:
        return hashlib.sha256(text.encode()).hexdigest()

    async def get(self, session: AsyncSession, prompt: str):
        """
        Check Cache:
        1. Exact Match (Redis)
        2. Semantic Match (Postgres Vector)
        """
        prompt_hash = self._hash(prompt)
        
        # 1. L1: Exact Match (Redis)
        cached_exact = redis_client.get(f"llm_cache:{prompt_hash}")
        if cached_exact:
            logger.info("cache_hit_exact", prompt_hash=prompt_hash)
            return json.loads(cached_exact)

        # 2. L2: Semantic Match (Postgres)
        # We need an embedding for the prompt to compare
        embedding = await llm_gateway.get_embedding_async(prompt, dimensions=512)
        
        stmt = text("""
            SELECT response_text, 1 - (embedding <=> :vec) as similarity
            FROM llm_cache
            WHERE 1 - (embedding <=> :vec) > :thresh
            ORDER BY similarity DESC
            LIMIT 1
        """)
        
        result = await session.execute(stmt, {
            "vec": str(embedding), 
            "thresh": self.threshold
        })
        row = result.fetchone()
        
        if row:
            logger.info("cache_hit_semantic", similarity=row.similarity)
            # Promote to L1 for next time
            redis_client.setex(f"llm_cache:{prompt_hash}", 3600, json.dumps(row.response_text))
            return row.response_text
            
        return None

    async def set(self, session: AsyncSession, prompt: str, response: str):
        """
        Write to Cache
        """
        prompt_hash = self._hash(prompt)
        embedding = await llm_gateway.get_embedding_async(prompt, dimensions=512)
        
        # 1. Write L1
        redis_client.setex(f"llm_cache:{prompt_hash}", 3600, json.dumps(response))
        
        # 2. Write L2
        # Use raw SQL for speed/simplicity in this utility
        await session.execute(
            text("""
                INSERT INTO llm_cache (prompt_hash, prompt_text, response_text, embedding)
                VALUES (:ph, :pt, :rt, :vec)
            """),
            {
                "ph": prompt_hash,
                "pt": prompt,
                "rt": response,
                "vec": str(embedding)
            }
        )
        # Note: Caller handles commit usually, or we can auto-commit here depending on transaction scope

cache_manager = SemanticCache()