#! /usr/bin/env bash

# Let the DB start
echo "Waiting for database connection..."
python -c "
import sys
import asyncio
from sqlalchemy.ext.asyncio import create_async_engine
from app.core.config import settings

async def check():
    try:
        engine = create_async_engine(settings.DATABASE_URL)
        async with engine.connect() as conn:
            await conn.close()
        print('Database is ready!')
        sys.exit(0)
    except Exception as e:
        print(e)
        sys.exit(1)

asyncio.run(check())
"

# Run Migrations
echo "Running Alembic Migrations..."
alembic upgrade head

# Create Initial Data (Optional)
# python app/initial_data.py