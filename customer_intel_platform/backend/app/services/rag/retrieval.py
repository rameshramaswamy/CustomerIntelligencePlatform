from customer_intel_platform.backend.app.services.rag import reranker
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from app.core.intelligence.gateway import llm_gateway
import structlog

logger = structlog.get_logger()

class RAGService:
    async def search(self, session: AsyncSession, tenant_id: str, query: str, limit: int = 5):
        """
        Performs Hybrid Search:
        1. Embeds the user query.
        2. Calls the Postgres 'match_feedback' function.
        """
        # 1. Embed Query
        query_vector = llm_gateway.get_embedding(query)
        
        # 2. Execute Remote Procedure Call (RPC)
        try:
            # We enforce tenant_id inside the SQL function for security
            stmt = text("""
                SELECT id, content, similarity, metadata
                FROM match_feedback(:embedding, :threshold, :limit, :min_len, :query, :tid)
            """)
            
            result = await session.execute(stmt, {
                "embedding": str(query_vector), # pgvector expects string representation
                "threshold": 0.5, # Similarity cutoff
                "limit": limit,
                "min_len": 10,
                "query": query, # For future keyword ranking use
                "tid": tenant_id
            })
            
            candidates = [dict(row) for row in result.fetchall()]
            
            # Refine to Top 5 (Reranking)
            final_results = await reranker.rerank(query, candidates, top_k=5)
            
            return final_results
            
        except Exception as e:
            logger.error("rag_search_failed", error=str(e))
            raise e

rag_service = RAGService()