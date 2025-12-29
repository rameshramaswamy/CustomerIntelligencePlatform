"""add_hnsw_index

Revision ID: 003
Revises: 002
Create Date: 2025-01-03
"""
from alembic import op

# revision identifiers
revision = '003'
down_revision = '002'

def upgrade() -> None:
    # 1. Create HNSW Index on Feedback Embeddings
    # "lists" parameter controls build speed vs search speed tradeoff (100 is standard)
    # "opclass" vector_cosine_ops is standard for text embeddings
    op.execute("""
        CREATE INDEX IF NOT EXISTS idx_feedback_embedding_hnsw 
        ON feedback 
        USING hnsw (embedding vector_cosine_ops) 
        WITH (m = 16, ef_construction = 64);
    """)

def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS idx_feedback_embedding_hnsw")