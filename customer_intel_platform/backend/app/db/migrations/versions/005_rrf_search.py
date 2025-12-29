"""rrf_search_function"""
from alembic import op

def upgrade() -> None:
    op.execute("""
    CREATE OR REPLACE FUNCTION match_feedback_rrf (
        query_embedding vector(512),
        query_text text,
        p_tenant_id uuid,
        match_count int,
        k int DEFAULT 60 -- RRF Constant
    )
    RETURNS TABLE (
        id uuid,
        content text,
        score float,
        metadata jsonb
    )
    LANGUAGE plpgsql
    AS $$
    BEGIN
        RETURN QUERY
        WITH semantic_search AS (
            SELECT id, 1.0 / (ROW_NUMBER() OVER (ORDER BY embedding <=> query_embedding) + k) as rank_score
            FROM feedback
            WHERE tenant_id = p_tenant_id
            ORDER BY embedding <=> query_embedding LIMIT 50
        ),
        keyword_search AS (
            SELECT id, 1.0 / (ROW_NUMBER() OVER (ORDER BY ts_rank_cd(to_tsvector('english', content), plainto_tsquery('english', query_text)) DESC) + k) as rank_score
            FROM feedback
            WHERE tenant_id = p_tenant_id 
            AND to_tsvector('english', content) @@ plainto_tsquery('english', query_text)
            LIMIT 50
        )
        SELECT
            f.id,
            f.content,
            SUM(COALESCE(s.rank_score, 0) + COALESCE(kw.rank_score, 0)) as score,
            f.metadata
        FROM feedback f
        LEFT JOIN semantic_search s ON f.id = s.id
        LEFT JOIN keyword_search kw ON f.id = kw.id
        WHERE s.id IS NOT NULL OR kw.id IS NOT NULL
        GROUP BY f.id
        ORDER BY score DESC
        LIMIT match_count;
    END;
    $$;
    """)