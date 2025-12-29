from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy import text
from app.core.config import settings

from sqlalchemy.exc import OperationalError
from asyncpg.exceptions import ConnectionDoesNotExistError
import asyncio

engine = create_async_engine(settings.DATABASE_URL, echo=True, future=True)

async_session_factory = sessionmaker(
    engine, class_=AsyncSession, expire_on_commit=False
)

# Dependency to get DB session
async def get_db():
    async with async_session_factory() as session:
        yield session

# Dependency to get DB session AND enforce RLS
# This is used by all Protected Routes
async def get_tenant_db(session: AsyncSession, tenant_id: str):
    # CRITICAL: Set the session variable for Postgres RLS
    await session.execute(
        text("SELECT set_tenant_context(:tid)"), 
        {"tid": tenant_id}
    )
    return session


# Wrap the get_db yielder with retry logic
async def get_db_with_retry():
    retries = 3
    delay = 0.5
    
    for attempt in range(retries):
        try:
            async with async_session_factory() as session:
                yield session
                break # Success
        except (OperationalError, ConnectionDoesNotExistError) as e:
            if attempt == retries - 1:
                raise e # Give up
            # Backoff strategy
            await asyncio.sleep(delay * (2 ** attempt))