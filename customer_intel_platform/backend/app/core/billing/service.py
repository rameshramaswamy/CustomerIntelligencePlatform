from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from datetime import datetime
from fastapi import HTTPException
import structlog

logger = structlog.get_logger()

class QuotaService:
    async def check_quota(self, session: AsyncSession, tenant_id: str):
        current_month = datetime.now().strftime("%Y-%m")
        
        # Check current usage vs limit
        # Optimized: Single query
        stmt = text("""
            SELECT request_count, quota_limit 
            FROM tenant_usage 
            WHERE tenant_id = :tid AND month = :month
        """)
        result = await session.execute(stmt, {"tid": tenant_id, "month": current_month})
        usage = result.fetchone()
        
        if not usage:
            # First request of month: Init record
            await session.execute(
                text("INSERT INTO tenant_usage (tenant_id, month, quota_limit) VALUES (:tid, :m, 1000)"),
                {"tid": tenant_id, "m": current_month}
            )
            return

        if usage.request_count >= usage.quota_limit:
            logger.warning("quota_exceeded", tenant_id=tenant_id, limit=usage.quota_limit)
            raise HTTPException(
                status_code=429, 
                detail="Monthly AI quota exceeded. Please upgrade your plan."
            )

    async def increment_usage(self, session: AsyncSession, tenant_id: str, tokens: int = 0):
        current_month = datetime.now().strftime("%Y-%m")
        await session.execute(
            text("""
                UPDATE tenant_usage 
                SET request_count = request_count + 1, token_usage = token_usage + :tok 
                WHERE tenant_id = :tid AND month = :m
            """),
            {"tid": tenant_id, "m": current_month, "tok": tokens}
        )

quota_service = QuotaService()