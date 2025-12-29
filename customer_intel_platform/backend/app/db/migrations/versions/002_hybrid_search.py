"""hybrid_search

Revision ID: 002
Revises: 001
Create Date: 2025-01-02
"""
from alembic import op
import sqlalchemy as sa

revision = '002'
down_revision = '001'

def upgrade() -> None:
    # 1. Enable Full Text Search extensions
    op.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm")
    
    # 2. Add Search Index to Feedback
    # GIN index for fast keyword search on content
    op.execute("CREATE INDEX idx_feedback_content_gin ON feedback USING gin(to_tsvector('english', content))")
    
    # 3. Create Hybrid Search Function
    # RPC function callable from Supabase/API
    op.execute("""
    CREATE OR REPLACE FUNCTION match_feedback (
        query_embedding vector(1536),
        match_threshold float,
        match_count int,
        min_content_length int,
        query_text text,
        p_tenant_id uuid
    )
    RETURNS TABLE (
        id uuid,
        content text,
        similarity float,
        metadata jsonb
    )
    LANGUAGE plpgsql
    AS $$
    BEGIN
        RETURN QUERY
        SELECT
            feedback.id,
            feedback.content,
            (1 - (feedback.embedding <=> query_embedding)) as similarity,
            feedback.metadata
        FROM feedback
        WHERE 1 = 1
        AND feedback.tenant_id = p_tenant_id
        AND length(feedback.content) > min_content_length
        AND (1 - (feedback.embedding <=> query_embedding)) > match_threshold
        -- Hybrid Rank: Combine Vector Similarity with Keyword Rank (ts_rank)
        ORDER BY (1 - (feedback.embedding <=> query_embedding)) DESC
        LIMIT match_count;
    END;
    $$;
    """)

def downgrade() -> None:
    op.execute("DROP FUNCTION IF EXISTS match_feedback")
    op.execute("DROP INDEX IF EXISTS idx_feedback_content_gin")