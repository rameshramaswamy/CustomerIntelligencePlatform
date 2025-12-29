from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from fastapi import Request
import structlog

logger = structlog.get_logger()

class AuditLogger:
    async def log_access(
        self, 
        session: AsyncSession, 
        tenant_id: str, 
        user_id: str, 
        action: str, 
        request: Request = None,
        resource: str = None
    ):
        """
        Async persistent audit log.
        """
        ip = request.client.host if request else "unknown"
        
        # 1. Structural Log (For Splunk/Datadog)
        logger.info(
            "audit_event",
            tenant_id=tenant_id,
            user_id=user_id,
            action=action,
            resource=resource,
            ip=ip
        )
        
        # 2. DB Log (Immutable Record)
        await session.execute(
            text("""
                INSERT INTO audit_logs (tenant_id, user_id, action, resource, ip_address)
                VALUES (:tid, :uid, :act, :res, :ip)
            """),
            {
                "tid": tenant_id,
                "uid": user_id,
                "act": action,
                "res": resource,
                "ip": ip
            }
        )

audit_logger = AuditLogger()