"""hardening_schema

Revision ID: 006
Revises: 005
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID, JSONB

revision = '006'
down_revision = '005' # Ensure this matches your previous revision ID

def upgrade() -> None:
    # 1. Audit Log (Immutable append-only log)
    op.create_table(
        'audit_logs',
        sa.Column('id', UUID(as_uuid=True), server_default=sa.text('uuid_generate_v4()'), primary_key=True),
        sa.Column('tenant_id', UUID(as_uuid=True), nullable=False),
        sa.Column('user_id', sa.String, nullable=False),
        sa.Column('action', sa.String, nullable=False), # e.g., 'READ_FEEDBACK', 'EXPORT_REPORT'
        sa.Column('resource', sa.String, nullable=True),
        sa.Column('ip_address', sa.String, nullable=True),
        sa.Column('timestamp', sa.DateTime(timezone=True), server_default=sa.func.now())
    )
    
    # 2. Tenant Usage (For Quotas)
    op.create_table(
        'tenant_usage',
        sa.Column('tenant_id', UUID(as_uuid=True), primary_key=True),
        sa.Column('month', sa.String, primary_key=True), # '2025-01'
        sa.Column('request_count', sa.Integer, default=0),
        sa.Column('token_usage', sa.Integer, default=0),
        sa.Column('quota_limit', sa.Integer, default=1000) # Default plan limit
    )

    # 3. Semantic Cache Table (Postgres Vector store for cache)
    op.create_table(
        'llm_cache',
        sa.Column('id', UUID(as_uuid=True), server_default=sa.text('uuid_generate_v4()'), primary_key=True),
        sa.Column('prompt_hash', sa.String, index=True), # For exact match speed
        sa.Column('prompt_text', sa.Text, nullable=False),
        sa.Column('response_text', sa.Text, nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now())
        # Note: We append the vector column manually to ensure type correctness
    )
    op.execute("ALTER TABLE llm_cache ADD COLUMN embedding vector(512)")
    
    # Index for Semantic Cache
    op.execute("""
        CREATE INDEX idx_llm_cache_embedding 
        ON llm_cache 
        USING hnsw (embedding vector_cosine_ops) 
        WITH (m = 16, ef_construction = 64);
    """)

def downgrade() -> None:
    op.drop_table('llm_cache')
    op.drop_table('tenant_usage')
    op.drop_table('audit_logs')