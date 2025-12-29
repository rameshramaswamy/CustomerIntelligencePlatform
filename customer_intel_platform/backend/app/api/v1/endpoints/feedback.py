from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.db.session import get_db, get_tenant_db
from app.core.security import get_current_user_tenant
from app.db.models import Feedback
from app.schemas.feedback import FeedbackCreate, FeedbackResponse
from typing import List
from app.core.limiter import limiter
from fastapi import Request

from typing import Any
from app.worker.tasks import process_feedback_task
import structlog
from app.schemas.feedback import FeedbackBulkCreate
from celery import group

router = APIRouter()
logger = structlog.get_logger()

def get_tenant_tier(tenant_id: str) -> str:
    # Logic: Fetch from Redis/DB
    # For now, hardcode or assume header logic
    return "standard" 


@APIRouter(prefix="/feedback", tags=["feedback"])
@router.post("/",status_code=status.HTTP_202_ACCEPTED, response_model=FeedbackResponse)
@limiter.limit("10/minute") 
async def create_feedback(
    feedback_in: FeedbackCreate,
    current_user: dict = Depends(get_current_user_tenant),
) -> Any:
    """
    Async Ingestion:
    1. Validates input
    2. Pushes to Celery Queue
    3. Returns 202 Accepted immediately
    """
    tenant_id = current_user["tenant_id"]

    is_vip = tenant_id.startswith("vip_") 
    target_queue = "high_priority" if is_vip else "default"

    # Push to Queue
    # We pass primitives (str, dict) because Celery uses JSON serialization
    task = process_feedback_task.apply_async(
        kwargs={
            "tenant_id": tenant_id,
            "source": feedback_in.source,
            "raw_content": feedback_in.content,
            "metadata": feedback_in.metadata
        },
        queue=target_queue,
        routing_key=target_queue,
        # Compression handled by config, but can override here
    )
    
    logger.info("feedback_queued", task_id=task.id, tenant_id=tenant_id)
    
    return {
        "status": "queued",
        "task_id": task.id,
        "message": "Feedback received. Processing started."
    }

@router.get("/", response_model=List[FeedbackResponse])
async def get_feedback(
    current_user: dict = Depends(get_current_user_tenant),
    session: AsyncSession = Depends(get_db)
):
    tenant_id = current_user["tenant_id"]
    
    # 4. Enforce RLS Context
    # This calls `set_tenant_context` in Postgres
    await get_tenant_db(session, tenant_id)
    
    # 5. Execute Query
    # Even though we select * from Feedback, Postgres only returns 
    # rows for this tenant due to the Policy defined in SQL.
    result = await session.execute(select(Feedback))
    feedback_items = result.scalars().all()
    
    return feedback_items


@router.post("/batch", status_code=status.HTTP_202_ACCEPTED)
async def create_feedback_batch(
    batch: FeedbackBulkCreate,
    current_user: dict = Depends(get_current_user_tenant),
) -> Any:
    """
    High-Performance Bulk Ingestion.
    Uses Celery Group primitives to fan-out tasks efficiently.
    """
    tenant_id = current_user["tenant_id"]
    items = batch.items
    
    # Logic: Determine queue based on tenant tier (reused from single endpoint)
    is_vip = tenant_id.startswith("vip_")
    target_queue = "high_priority" if is_vip else "default"
    
    # Create a list of task signatures
    # This prepares the tasks without sending them yet
    task_signatures = [
        process_feedback_task.s(
            tenant_id=tenant_id,
            source=item.source,
            raw_content=item.content,
            metadata=item.metadata
        ).set(queue=target_queue) 
        for item in items
    ]
    
    # Execute as a Group (Celery handles the batch publishing)
    # in background to avoid blocking API response
    job = group(task_signatures)
    result = job.apply_async()
    
    logger.info("batch_queued", count=len(items), group_id=result.id)
    
    return {
        "status": "queued",
        "count": len(items),
        "group_id": result.id,
        "message": "Batch processing started."
    }