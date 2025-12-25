-- ============================================================================
-- Migration: 011_api_keys.sql
-- Description: User API keys for external integrations
-- Author: RobotTraderHub
-- Date: 2024-12-22
-- ============================================================================

BEGIN;

-- ============================================================================
-- API KEYS TABLE
-- ============================================================================
-- Allow users to create API keys for external access

CREATE TABLE IF NOT EXISTS user_api_keys (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id         UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name            TEXT NOT NULL,
    
    -- Security: Only store hash, prefix for display
    key_prefix      TEXT NOT NULL,        -- First 12 chars for identification
    key_hash        TEXT NOT NULL,        -- Argon2/bcrypt hash of full key
    
    -- Permissions
    permissions     JSONB NOT NULL DEFAULT '{"read": true, "trade": false}'::jsonb,
    
    -- Rate limiting
    rate_limit      INT DEFAULT 60,       -- Requests per minute
    
    -- IP restrictions (optional)
    allowed_ips     INET[] DEFAULT '{}',  -- Empty = all IPs allowed
    
    -- Tracking
    last_used_at    TIMESTAMPTZ,
    last_used_ip    INET,
    total_requests  BIGINT DEFAULT 0,
    
    -- Lifecycle
    expires_at      TIMESTAMPTZ,          -- NULL = never expires
    revoked_at      TIMESTAMPTZ,
    revoked_reason  TEXT,
    
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ============================================================================
-- API KEY USAGE LOG (for rate limiting and auditing)
-- ============================================================================

CREATE TABLE IF NOT EXISTS api_key_usage_log (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    api_key_id      UUID NOT NULL REFERENCES user_api_keys(id) ON DELETE CASCADE,
    endpoint        TEXT NOT NULL,
    method          TEXT NOT NULL,
    status_code     INT,
    response_time_ms INT,
    ip_address      INET,
    user_agent      TEXT,
    error_message   TEXT,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ============================================================================
-- INDEXES
-- ============================================================================

-- For key lookup by prefix (used during verification)
CREATE INDEX IF NOT EXISTS idx_api_keys_prefix 
    ON user_api_keys(key_prefix) 
    WHERE revoked_at IS NULL;

-- For listing user's keys
CREATE INDEX IF NOT EXISTS idx_api_keys_user 
    ON user_api_keys(user_id, created_at DESC);

-- For finding expired keys
CREATE INDEX IF NOT EXISTS idx_api_keys_expires 
    ON user_api_keys(expires_at) 
    WHERE expires_at IS NOT NULL AND revoked_at IS NULL;

-- For rate limiting (recent usage)
CREATE INDEX IF NOT EXISTS idx_usage_recent 
    ON api_key_usage_log(api_key_id, created_at DESC);

-- Partition hint for usage log (by time)
CREATE INDEX IF NOT EXISTS idx_usage_time 
    ON api_key_usage_log(created_at);

-- ============================================================================
-- TRIGGER: Updated timestamp
-- ============================================================================

CREATE OR REPLACE FUNCTION update_api_keys_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_api_keys_updated_at ON user_api_keys;
CREATE TRIGGER trg_api_keys_updated_at
    BEFORE UPDATE ON user_api_keys
    FOR EACH ROW
    EXECUTE FUNCTION update_api_keys_updated_at();

-- ============================================================================
-- FUNCTION: Check rate limit
-- ============================================================================

CREATE OR REPLACE FUNCTION check_api_key_rate_limit(
    p_api_key_id UUID,
    p_window_seconds INT DEFAULT 60
)
RETURNS TABLE (
    allowed BOOLEAN,
    current_count BIGINT,
    limit_per_window INT,
    resets_in_seconds INT
) AS $$
DECLARE
    v_rate_limit INT;
    v_count BIGINT;
    v_window_start TIMESTAMPTZ;
BEGIN
    -- Get rate limit for this key
    SELECT rate_limit INTO v_rate_limit
    FROM user_api_keys
    WHERE id = p_api_key_id AND revoked_at IS NULL;
    
    IF v_rate_limit IS NULL THEN
        RETURN QUERY SELECT FALSE, 0::BIGINT, 0, 0;
        RETURN;
    END IF;
    
    v_window_start := NOW() - (p_window_seconds || ' seconds')::INTERVAL;
    
    -- Count requests in window
    SELECT COUNT(*) INTO v_count
    FROM api_key_usage_log
    WHERE api_key_id = p_api_key_id AND created_at > v_window_start;
    
    RETURN QUERY SELECT 
        (v_count < v_rate_limit) AS allowed,
        v_count AS current_count,
        v_rate_limit AS limit_per_window,
        (p_window_seconds - EXTRACT(EPOCH FROM (NOW() - v_window_start)))::INT AS resets_in_seconds;
END;
$$ LANGUAGE plpgsql;

-- ============================================================================
-- FUNCTION: Log API key usage
-- ============================================================================

CREATE OR REPLACE FUNCTION log_api_key_usage(
    p_api_key_id UUID,
    p_endpoint TEXT,
    p_method TEXT,
    p_status_code INT DEFAULT NULL,
    p_response_time_ms INT DEFAULT NULL,
    p_ip_address INET DEFAULT NULL,
    p_user_agent TEXT DEFAULT NULL,
    p_error_message TEXT DEFAULT NULL
)
RETURNS UUID AS $$
DECLARE
    v_log_id UUID;
BEGIN
    INSERT INTO api_key_usage_log (
        api_key_id, endpoint, method, status_code, 
        response_time_ms, ip_address, user_agent, error_message
    ) VALUES (
        p_api_key_id, p_endpoint, p_method, p_status_code,
        p_response_time_ms, p_ip_address, p_user_agent, p_error_message
    )
    RETURNING id INTO v_log_id;
    
    -- Update last_used tracking
    UPDATE user_api_keys
    SET 
        last_used_at = NOW(),
        last_used_ip = COALESCE(p_ip_address, last_used_ip),
        total_requests = total_requests + 1
    WHERE id = p_api_key_id;
    
    RETURN v_log_id;
END;
$$ LANGUAGE plpgsql;

-- ============================================================================
-- CLEANUP: Expired keys and old logs
-- ============================================================================

CREATE OR REPLACE FUNCTION cleanup_api_keys()
RETURNS INT AS $$
DECLARE
    v_deleted INT := 0;
BEGIN
    -- Revoke expired keys
    UPDATE user_api_keys
    SET revoked_at = NOW(), revoked_reason = 'expired'
    WHERE expires_at < NOW() AND revoked_at IS NULL;
    
    GET DIAGNOSTICS v_deleted = ROW_COUNT;
    
    -- Delete old usage logs (keep 30 days)
    DELETE FROM api_key_usage_log
    WHERE created_at < NOW() - INTERVAL '30 days';
    
    RETURN v_deleted;
END;
$$ LANGUAGE plpgsql;

-- ============================================================================
-- COMMENTS
-- ============================================================================

COMMENT ON TABLE user_api_keys IS 
    'User-created API keys for external integrations and automation';
COMMENT ON COLUMN user_api_keys.key_prefix IS 
    'First 12 characters of the key for display/identification';
COMMENT ON COLUMN user_api_keys.key_hash IS 
    'Argon2 or bcrypt hash of the full API key';
COMMENT ON COLUMN user_api_keys.permissions IS 
    'JSON object with permission flags: read, trade, admin';
COMMENT ON COLUMN user_api_keys.allowed_ips IS 
    'Array of allowed IP addresses (empty = all allowed)';

COMMIT;

