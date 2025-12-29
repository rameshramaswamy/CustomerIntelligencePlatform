from app.worker.celery_app import celery_app
from app.db.session import async_session_factory
from sqlalchemy import text
import structlog

logger = structlog.get_logger()

@celery_app.task
def purge_old_data_task(retention_days: int = 365):
    """
    GDPR Compliance: Hard delete data older than policy.
    Scheduled to run daily.
    """
    import asyncio
    
    async def _purge():
        async with async_session_factory() as session:
            logger.info("maintenance_start", job="purge_old_data")
            
            # Delete Feedback
            result = await session.execute(
                text("DELETE FROM feedback WHERE created_at < NOW() - INTERVAL ':days days'"),
                {"days": retention_days}
            )
            
            # Delete Audit Logs (Usually keep longer, e.g., 2 years, but configurable)
            
            await session.commit()
            logger.info("maintenance_complete", deleted_rows=result.rowcount)

    asyncio.run(_purge())