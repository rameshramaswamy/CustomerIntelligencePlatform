"""initial_schema

Revision ID: 001
Revises: 
Create Date: 2025-01-01
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID, JSONB

# revision identifiers, used by Alembic.
revision = '001'
down_revision = None
branch_labels = None
depends_on = None

def upgrade() -> None:
    # 1. Enable Extensions
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    op.execute('CREATE EXTENSION IF NOT EXISTS "uuid-ossp"')

    # 2. Create Tenants
    op.create_table(
        'tenants',
        sa.Column('id', UUID(as_uuid=True), server_default=sa.text('uuid_generate_v4()'), primary_key=True),
        sa.Column('name', sa.Text, nullable=False),
        sa.Column('api_key_hash', sa.Text, nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now())
    )

    # 3. Create Feedback
    op.create_table(
        'feedback',
        sa.Column('id', UUID(as_uuid=True), server_default=sa.text('uuid_generate_v4()'), primary_key=True),
        sa.Column('tenant_id', UUID(as_uuid=True), sa.ForeignKey('tenants.id'), nullable=False),
        sa.Column('source', sa.Text, nullable=False),
        sa.Column('content', sa.Text, nullable=False),
        sa.Column('metadata', JSONB, server_default='{}'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now())
        # Note: Vector column usually added via raw SQL in alembic if TypeDecorator isn't setup
    )
    
    # 4. RLS Setup
    op.execute("ALTER TABLE feedback ENABLE ROW LEVEL SECURITY")
    op.execute("""
        CREATE POLICY tenant_isolation_policy ON feedback
        USING (tenant_id = current_setting('app.current_tenant')::uuid)
    """)
    
    # 5. Helper Function
    op.execute("""
        CREATE OR REPLACE FUNCTION set_tenant_context(tid UUID) RETURNS void AS $$
        BEGIN
            PERFORM set_config('app.current_tenant', tid::text, false);
        END;
        $$ LANGUAGE plpgsql SECURITY DEFINER;
    """)

def downgrade() -> None:
    op.drop_table('feedback')
    op.drop_table('tenants')