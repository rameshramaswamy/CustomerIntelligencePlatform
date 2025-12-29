"""shrink_vectors

Revision ID: 004
Revises: 003
"""
from alembic import op

def upgrade() -> None:
    # 1. Alter column to 512 dimensions
    # Note: This requires dropping the old index first
    op.execute("DROP INDEX IF EXISTS idx_feedback_embedding_hnsw")
    
    # We alter the type. existing data needs re-embedding or truncation.
    # For a live migration, we'd use a temporary column. 
    # Here, we assume slicing logic or empty DB for Phase 3 dev.
    op.execute("ALTER TABLE feedback ALTER COLUMN embedding TYPE vector(512)")
    
    # 2. Re-create Index (Faster build time now)
    op.execute("""
        CREATE INDEX idx_feedback_embedding_hnsw 
        ON feedback 
        USING hnsw (embedding vector_cosine_ops) 
        WITH (m = 16, ef_construction = 64);
    """)