import asyncio
import re
import uvloop
import structlog
import hashlib
from redis import Redis
from celery import signals
from app.worker.celery_app import celery_app
from app.core.sanitization.pii import sanitizer
from app.db.session import async_session_factory, engine
from app.db.models import Feedback
from app.core.config import settings
from sqlalchemy import text
from app.core.intelligence.pipeline import pipeline
from app.db.session import engine


logger = structlog.get_logger()
redis_client = Redis.from_url(settings.REDIS_URL)

# --- OPTIMIZATION: Lifecycle Management ---

@signals.worker_process_init.connect
def pre_warm_db(sender=None, conf=None, **kwargs):
    """
    Establish a DB connection immediately upon worker start.
    Reduces latency for the first task.
    """
    async def _warmup():
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
    
    # Run in the loop we just setup
    loop = asyncio.get_event_loop()
    loop.run_until_complete(_warmup())
    logger.info("worker_db_prewarmed")
    

@signals.worker_process_init.connect
def setup_uvloop(*args, **kwargs):
    """
    Swap standard asyncio loop with uvloop for 2x-4x performance speedup
    on DB writes.
    """
    asyncio.set_event_loop_policy(uvloop.EventLoopPolicy())
    logger.info("worker_process_init", loop="uvloop_enabled")

@signals.worker_shutdown.connect
def teardown_db_connection(*args, **kwargs):
    """
    Cleanly dispose of DB connections when worker dies.
    """
    # Note: Since engine is async, we can't await it easily in sync signal.
    # But we can rely on OS cleanup or run a cleanup loop.
    # A pragmatic approach for SQLAlchemy AsyncEngine is ensuring
    # pool disposal if using a global loop, but here strictly logging shutdown.
    logger.info("worker_shutdown", status="cleaning_up")

# --- OPTIMIZATION: Helper ---
def normalize_text(text: str) -> str:
    """
    1. Lowercase
    2. Remove special chars
    3. Collapse whitespace
    """
    text = text.lower()
    # Remove non-alphanumeric chars (keep spaces for word separation)
    text = re.sub(r'[^a-z0-9\s]', '', text)
    # Replace multiple spaces with single space
    text = re.sub(r'\s+', ' ', text).strip()
    return text

def generate_idempotency_key(tenant_id: str, content: str) -> str:
    # Normalize BEFORE hashing
    norm_content = normalize_text(content)
    raw = f"{tenant_id}:{norm_content}"
    return hashlib.sha256(raw.encode()).hexdigest()

async def _save_feedback_async(tenant_id: str, source: str, content: str, metadata: dict):
    # Using the factory ensures we get a fresh session on the new uvloop
    async with async_session_factory() as session:
        try:
            await session.execute(text("SELECT set_tenant_context(:tid)"), {"tid": tenant_id})
            feedback = Feedback(tenant_id=tenant_id, source=source, content=content, metadata=metadata)
            session.add(feedback)
            await session.commit()
            return str(feedback.id)
        except Exception as e:
            await session.rollback()
            raise e

# --- TASK ---
@celery_app.task(
    bind=True, 
    max_retries=5, 
    retry_backoff=True,
    acks_late=True 
)
def process_feedback_task(self, tenant_id: str, source: str, raw_content: str, metadata: dict):
    
    # Idempotency Check
    content_hash = generate_idempotency_key(tenant_id, raw_content)
    lock_key = f"processed:{content_hash}"
    if redis_client.get(lock_key):
        return {"status": "skipped", "reason": "duplicate"}

    try:
        clean_content = sanitizer.sanitize(raw_content)

        # 2. Intelligence Layer (NEW)
        # Call LLM to get vector and tags
        ai_result = pipeline.process(clean_content)
        
        # Merge existing metadata with AI tags
        enhanced_metadata = {**metadata, **ai_result["metadata"]}
        vector = ai_result["embedding"]

        # 3. Save to DB (Async Wrapper)
        feedback_id = asyncio.run(_save_enhanced_feedback(
            tenant_id=tenant_id,
            source=source,
            content=clean_content,
            metadata=enhanced_metadata,
            embedding=vector
        ))
        
        # Set Cache with 24h TTL
        redis_client.setex(lock_key, 86400, "1")
        
        logger.info("feedback_processed", id=feedback_id, queue=self.request.delivery_info.get('routing_key'))
        return {"status": "success", "id": feedback_id}

    except Exception as exc:
        logger.error("task_failed", error=str(exc))
        raise self.retry(exc=exc)
    

# Updated DB Save Function to accept embedding
async def _save_enhanced_feedback(tenant_id, source, content, metadata, embedding):
    async with async_session_factory() as session:
        await session.execute(text("SELECT set_tenant_context(:tid)"), {"tid": tenant_id})
        
        feedback = Feedback(
            tenant_id=tenant_id,
            source=source,
            content=content,
            metadata=metadata,
            embedding=embedding # SQLAlchemy handles vector mapping if pgvector is setup
        )
        session.add(feedback)
        await session.commit()
        return str(feedback.id)