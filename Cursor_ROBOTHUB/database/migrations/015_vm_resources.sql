-- Migration: 015_vm_resources.sql
-- Description: VM resource pool for Guacamole terminals
-- Created: 2024-12-21

CREATE TABLE IF NOT EXISTS vm_resources (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    host VARCHAR(255) NOT NULL,
    port INTEGER DEFAULT 3389,
    username VARCHAR(100) NOT NULL,
    password_encrypted TEXT NOT NULL,
    platform_type VARCHAR(20) NOT NULL, -- 'mt4', 'mt5', 'any'
    status VARCHAR(50) DEFAULT 'available', -- 'available', 'allocated', 'maintenance', 'offline'
    user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    account_id UUID REFERENCES mt5_accounts(id) ON DELETE SET NULL,
    allocated_at TIMESTAMPTZ,
    last_health_check TIMESTAMPTZ DEFAULT NOW(),
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_vm_resources_status ON vm_resources(status);
CREATE INDEX IF NOT EXISTS idx_vm_resources_user_id ON vm_resources(user_id);
CREATE INDEX IF NOT EXISTS idx_vm_resources_platform ON vm_resources(platform_type);

-- Trigger for update_at
CREATE TRIGGER set_vm_resources_updated_at
    BEFORE UPDATE ON vm_resources
    FOR EACH ROW
    EXECUTE FUNCTION trigger_set_timestamp();

COMMENT ON TABLE vm_resources IS 'Tracks available Windows VMs for remote desktop terminal access';
