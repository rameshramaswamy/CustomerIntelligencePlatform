-- 1. Enable Extensions
CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- 2. Tenants Table (The Root of Trust)
CREATE TABLE tenants (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name TEXT NOT NULL,
    api_key_hash TEXT, -- For programmatic access
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- 3. Users Mapping (Links Auth User to Tenant)
-- In a real scenario, this syncs with Supabase Auth or Auth0
CREATE TABLE tenant_users (
    user_id UUID NOT NULL, -- The Auth Provider ID
    tenant_id UUID REFERENCES tenants(id) NOT NULL,
    role TEXT DEFAULT 'member',
    PRIMARY KEY (user_id, tenant_id)
);

-- 4. Feedback Table (Partitioned by Logic, Secured by RLS)
CREATE TABLE feedback (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    tenant_id UUID REFERENCES tenants(id) NOT NULL,
    
    source TEXT NOT NULL, -- e.g., 'Web', 'Email'
    content TEXT NOT NULL,
    metadata JSONB DEFAULT '{}',
    
    -- Future Proofing for Phase 3 (Embeddings)
    embedding vector(1536),
    
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- 5. INDEXES
CREATE INDEX idx_feedback_tenant ON feedback(tenant_id);

-- 6. SECURITY: ROW LEVEL SECURITY (RLS)
ALTER TABLE feedback ENABLE ROW LEVEL SECURITY;

-- The Policy: 
-- "A user can only see rows where the tenant_id matches the app.current_tenant setting"
CREATE POLICY tenant_isolation_policy ON feedback
    USING (tenant_id = current_setting('app.current_tenant')::uuid);

-- 7. Helper Function to set context (Used by API)
CREATE OR REPLACE FUNCTION set_tenant_context(tid UUID) RETURNS void AS $$
BEGIN
    PERFORM set_config('app.current_tenant', tid::text, false);
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;