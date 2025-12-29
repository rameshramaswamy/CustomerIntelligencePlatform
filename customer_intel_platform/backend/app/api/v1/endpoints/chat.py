import json
import asyncio
import structlog
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
import litellm

# Core Infrastructure
from app.core.config import settings
from app.core.security import get_current_user_tenant
from app.db.session import get_db, get_tenant_db

# Intelligence Layer
from app.core.intelligence.gateway import llm_gateway
from app.services.rag.retrieval import rag_service

# Enterprise Hardening Layer (Phase 5)
from app.core.cache.manager import cache_manager
from app.core.billing.service import quota_service
from app.core.audit.logger import audit_logger

router = APIRouter()
logger = structlog.get_logger()

# --- Schemas ---
class ChatRequest(BaseModel):
    query: str
    history: List[dict] = [] # Optional context history
    filters: Optional[dict] = None # For advanced RAG filtering

# --- Generators ---

async def cached_stream_generator(answer: str):
    """
    Yields a cached answer in the standard SSE format.
    Optimization: Returns data instantly ( < 50ms ) without hitting LLM.
    """
    # 1. Send text chunk
    payload = json.dumps({"text": answer, "is_cached": True})
    yield f"data: {payload}\n\n"
    # 2. End stream
    yield "data: [DONE]\n\n"

async def llm_stream_generator(
    query: str, 
    tenant_id: str, 
    session: AsyncSession
):
    """
    The Main Intelligence Loop:
    1. RAG Retrieval (Vector + Keyword + Rerank)
    2. Context Assembly
    3. LLM Streaming
    4. Post-processing (Cache Write + Billing)
    """
    full_response_accumulator = ""
    citations = []

    try:
        # --- Step 1: Retrieval (RAG) ---
        # Uses the Phase 3 Hybrid Search + Phase 3 Reranker
        docs = await rag_service.search(session, tenant_id, query, limit=5)
        
        # Extract citations for the UI
        citations = [
            {"id": d["id"], "source": d.get("metadata", {}).get("source", "Unknown"), "score": d.get("similarity")} 
            for d in docs
        ]

        # Send Citations to Frontend immediately
        yield f"data: {json.dumps({'citations': citations})}\n\n"

        # Prepare Context
        context_str = "\n\n".join([
            f"Source ({d.get('metadata', {}).get('source', 'DB')}): {d['content']}" 
            for d in docs
        ])

        system_prompt = f"""
        You are an AI Analyst for an Enterprise Customer Intelligence Platform.
        Answer the user's question strictly based on the provided context.
        
        Context:
        {context_str}
        
        If the answer is not in the context, state that you do not have enough data.
        Do not halluncinate facts outside of the provided feedback.
        """

        # --- Step 2: LLM Inference (Streaming) ---
        # Uses LiteLLM with Fallbacks (Phase 3 Hardening)
        response = await litellm.acompletion(
            model=settings.LLM_PRIMARY_MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": query}
            ],
            stream=True,
            user=tenant_id,
            # Metadata for billing callbacks
            metadata={"tenant_id": tenant_id, "task": "chat_rag"}
        )

        # --- Step 3: Stream Chunks ---
        async for chunk in response:
            content = chunk.choices[0].delta.content
            if content:
                full_response_accumulator += content
                # Yield standard SSE format
                yield f"data: {json.dumps({'text': content})}\n\n"

        # End of Stream
        yield "data: [DONE]\n\n"

        # --- Step 4: Post-Processing (Async) ---
        # Optimization: Update Cache and Billing AFTER response is done
        if full_response_accumulator:
            # A. Save to Semantic Cache (Phase 5)
            # This allows the next identical question to skip steps 1-3
            await cache_manager.set(session, query, full_response_accumulator)
            
            # B. Increment Tenant Usage (Phase 5)
            # Calculate approx tokens (naive estimation or use tiktoken if precise needed)
            est_tokens = len(full_response_accumulator) // 4
            await quota_service.increment_usage(session, tenant_id, tokens=est_tokens)

    except Exception as e:
        logger.error("chat_stream_failed", error=str(e), tenant_id=tenant_id)
        yield f"data: {json.dumps({'error': 'An internal error occurred processing your request.'})}\n\n"
        yield "data: [DONE]\n\n"

# --- Endpoint ---

@router.post("/analyze")
async def chat_analyze(
    request: Request,
    chat_req: ChatRequest,
    current_user: dict = Depends(get_current_user_tenant),
    session: AsyncSession = Depends(get_db)
):
    """
    Enterprise RAG Chat Endpoint.
    Integrates: Auth -> Audit -> Quota -> Cache -> RAG -> LLM -> Billing
    """
    tenant_id = current_user["tenant_id"]
    user_id = current_user["user_id"]
    
    # 1. Tenant Context (RLS Enforcement)
    await get_tenant_db(session, tenant_id)

    # 2. [Optimization] Audit Log (SOC 2)
    # Log the access attempt immediately
    await audit_logger.log_access(
        session, tenant_id, user_id, 
        action="AI_CHAT_QUERY", 
        request=request, 
        resource="chat_module"
    )

    # 3. [Optimization] Quota Check
    # Block request if tenant is over monthly limit
    await quota_service.check_quota(session, tenant_id)

    # 4. [Optimization] Semantic Cache Check (Redis + Vector)
    # If we answered this recently, return cached answer instantly
    cached_text = await cache_manager.get(session, chat_req.query)
    
    if cached_text:
        logger.info("serving_from_cache", tenant_id=tenant_id)
        return StreamingResponse(
            cached_stream_generator(cached_text),
            media_type="text/event-stream"
        )

    # 5. Generate Fresh Response
    logger.info("serving_fresh_rag", tenant_id=tenant_id)
    return StreamingResponse(
        llm_stream_generator(chat_req.query, tenant_id, session),
        media_type="text/event-stream"
    )