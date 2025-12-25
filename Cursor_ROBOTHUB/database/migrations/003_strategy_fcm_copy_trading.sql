-- Migration: Strategy Engine, FCM, and Copy Trading Tables
-- Date: 2024-12-24
-- Description: Creates tables for strategy versioning, device tokens, and enhanced copy trading

-- Enable UUID extension if not already enabled
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- ============================================================
-- STRATEGY ENGINE TABLES
-- ============================================================

-- Strategy versions with encrypted weights
CREATE TABLE IF NOT EXISTS strategy_versions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(255) NOT NULL,
    version VARCHAR(50) NOT NULL,
    description TEXT,
    
    -- Encrypted strategy weights (Fernet encrypted)
    weights_encrypted BYTEA NOT NULL,
    weights_hash VARCHAR(64) NOT NULL,
    
    -- Configuration
    min_confidence DECIMAL(5, 2) DEFAULT 60.0,
    enabled BOOLEAN DEFAULT false,
    
    -- A/B testing
    rollout_percentage DECIMAL(5, 2) DEFAULT 100.0,  -- 0-100%
    
    -- Tracking
    created_by UUID REFERENCES users(id),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    
    UNIQUE(name, version)
);

-- Robot state snapshots for monitoring and recovery
CREATE TABLE IF NOT EXISTS robot_state_snapshots (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    robot_id VARCHAR(255) NOT NULL,
    user_id UUID REFERENCES users(id),
    
    -- Account state
    equity DECIMAL(15, 2) NOT NULL,
    balance DECIMAL(15, 2) NOT NULL,
    drawdown_percent DECIMAL(5, 2) NOT NULL,
    daily_pnl_percent DECIMAL(5, 2) NOT NULL,
    
    -- Trading state
    open_trades INTEGER DEFAULT 0,
    daily_trades INTEGER DEFAULT 0,
    
    -- Robot state
    state VARCHAR(50) NOT NULL,  -- running, degraded, paused, halted, emergency
    state_reason TEXT,
    
    -- Performance
    latency_ms DECIMAL(10, 2),
    error_count INTEGER DEFAULT 0,
    
    -- Timestamp
    snapshot_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    
    -- Index for time-series queries
    INDEX idx_robot_snapshots_time (robot_id, snapshot_at DESC)
);

-- Create index for robot_state_snapshots
CREATE INDEX IF NOT EXISTS idx_robot_state_snapshots_robot 
ON robot_state_snapshots(robot_id, snapshot_at DESC);


-- ============================================================
-- FCM / PUSH NOTIFICATION TABLES
-- ============================================================

-- Device tokens for push notifications
CREATE TABLE IF NOT EXISTS device_tokens (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    
    -- Token info
    token VARCHAR(512) NOT NULL UNIQUE,
    platform VARCHAR(20) NOT NULL CHECK (platform IN ('ios', 'android', 'web')),
    device_name VARCHAR(255),
    device_id VARCHAR(255),
    
    -- Status
    is_active BOOLEAN DEFAULT true,
    last_used TIMESTAMP WITH TIME ZONE,
    
    -- Timestamps
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    
    -- Index for user queries
    INDEX idx_device_tokens_user (user_id, is_active)
);

-- Create index for device_tokens
CREATE INDEX IF NOT EXISTS idx_device_tokens_user_active 
ON device_tokens(user_id, is_active);

-- Notification history
CREATE TABLE IF NOT EXISTS notification_history (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    
    -- Notification content
    notification_type VARCHAR(50) NOT NULL,
    title VARCHAR(255) NOT NULL,
    body TEXT NOT NULL,
    data JSONB DEFAULT '{}'::jsonb,
    
    -- Delivery status
    status VARCHAR(20) DEFAULT 'pending',  -- pending, sent, failed
    error_message TEXT,
    
    -- Device info
    device_token_id UUID REFERENCES device_tokens(id),
    platform VARCHAR(20),
    
    -- Timestamps
    sent_at TIMESTAMP WITH TIME ZONE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Create index for notification history
CREATE INDEX IF NOT EXISTS idx_notification_history_user 
ON notification_history(user_id, created_at DESC);


-- ============================================================
-- COPY TRADING TABLES
-- ============================================================

-- Copy trading relationships
CREATE TABLE IF NOT EXISTS copy_relationships (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    follower_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    master_id UUID NOT NULL REFERENCES users(id),
    
    -- Settings (JSONB for flexibility)
    settings JSONB NOT NULL DEFAULT '{
        "risk_multiplier": 1.0,
        "max_lot_size": 1.0,
        "max_daily_loss_percent": 5.0,
        "max_drawdown_percent": 20.0,
        "copy_stop_loss": true,
        "copy_take_profit": true,
        "max_slippage_percent": 0.5,
        "max_latency_ms": 500
    }'::jsonb,
    
    -- State (5-state machine)
    state VARCHAR(20) NOT NULL DEFAULT 'paused' CHECK (
        state IN ('running', 'degraded', 'paused', 'halted', 'emergency')
    ),
    state_reason TEXT,
    
    -- Statistics
    daily_pnl DECIMAL(10, 2) DEFAULT 0.0,
    drawdown DECIMAL(5, 2) DEFAULT 0.0,
    copied_trades_today INTEGER DEFAULT 0,
    total_copied_trades INTEGER DEFAULT 0,
    
    -- Tracking
    last_copy_time TIMESTAMP WITH TIME ZONE,
    last_latency_ms DECIMAL(10, 2),
    error_count INTEGER DEFAULT 0,
    
    -- Timestamps
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    
    -- Prevent duplicate relationships
    UNIQUE(follower_id, master_id)
);

-- Create indexes for copy_relationships
CREATE INDEX IF NOT EXISTS idx_copy_relationships_follower 
ON copy_relationships(follower_id, state);

CREATE INDEX IF NOT EXISTS idx_copy_relationships_master 
ON copy_relationships(master_id, state);


-- Copy trade history
CREATE TABLE IF NOT EXISTS copy_trades (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    relationship_id UUID NOT NULL REFERENCES copy_relationships(id) ON DELETE CASCADE,
    
    -- Trade identification
    master_trade_id VARCHAR(255) NOT NULL,
    follower_trade_id VARCHAR(255),
    trade_hash VARCHAR(64) NOT NULL,  -- SHA-256 hash for duplicate prevention
    
    -- Trade details
    symbol VARCHAR(20) NOT NULL,
    direction VARCHAR(10) NOT NULL CHECK (direction IN ('buy', 'sell')),
    master_volume DECIMAL(10, 2) NOT NULL,
    follower_volume DECIMAL(10, 2),
    
    -- Prices
    master_price DECIMAL(15, 5) NOT NULL,
    follower_price DECIMAL(15, 5),
    
    -- Execution quality
    slippage_percent DECIMAL(5, 2),
    latency_ms DECIMAL(10, 2),
    
    -- Status
    status VARCHAR(20) NOT NULL DEFAULT 'pending' CHECK (
        status IN ('pending', 'executed', 'skipped', 'failed')
    ),
    skip_reason TEXT,
    
    -- Profit/Loss
    master_pnl DECIMAL(15, 2),
    follower_pnl DECIMAL(15, 2),
    
    -- Timestamps
    master_open_time TIMESTAMP WITH TIME ZONE,
    follower_open_time TIMESTAMP WITH TIME ZONE,
    close_time TIMESTAMP WITH TIME ZONE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    
    -- Index for hash lookups
    INDEX idx_copy_trades_hash (trade_hash)
);

-- Create indexes for copy_trades
CREATE INDEX IF NOT EXISTS idx_copy_trades_relationship 
ON copy_trades(relationship_id, created_at DESC);

CREATE INDEX IF NOT EXISTS idx_copy_trades_status 
ON copy_trades(status, created_at DESC);


-- Master traders (public profiles)
CREATE TABLE IF NOT EXISTS master_traders (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE UNIQUE,
    
    -- Profile
    display_name VARCHAR(255),
    description TEXT,
    avatar_url VARCHAR(500),
    
    -- Settings
    is_public BOOLEAN DEFAULT true,
    min_copy_amount DECIMAL(15, 2) DEFAULT 100.0,
    commission_rate DECIMAL(5, 2) DEFAULT 10.0,  -- Percentage of follower profits
    
    -- Statistics (cached)
    follower_count INTEGER DEFAULT 0,
    total_trades INTEGER DEFAULT 0,
    win_rate DECIMAL(5, 2) DEFAULT 0.0,
    monthly_return DECIMAL(10, 2) DEFAULT 0.0,
    max_drawdown DECIMAL(5, 2) DEFAULT 0.0,
    avg_trade_duration_minutes INTEGER DEFAULT 0,
    
    -- Status
    status VARCHAR(20) DEFAULT 'pending' CHECK (
        status IN ('pending', 'active', 'suspended', 'inactive')
    ),
    
    -- Timestamps
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Create index for master_traders
CREATE INDEX IF NOT EXISTS idx_master_traders_status 
ON master_traders(status, follower_count DESC);


-- ============================================================
-- VIEWS AND HELPER FUNCTIONS
-- ============================================================

-- View for active copy relationships with stats
CREATE OR REPLACE VIEW v_active_copy_relationships AS
SELECT 
    cr.id,
    cr.follower_id,
    cr.master_id,
    cr.state,
    cr.settings,
    cr.daily_pnl,
    cr.drawdown,
    cr.total_copied_trades,
    f.email as follower_email,
    f.first_name as follower_name,
    m.email as master_email,
    m.first_name as master_name
FROM copy_relationships cr
JOIN users f ON f.id = cr.follower_id
JOIN users m ON m.id = cr.master_id
WHERE cr.state = 'running';

-- Function to reset daily copy trading stats
CREATE OR REPLACE FUNCTION reset_copy_daily_stats()
RETURNS void AS $$
BEGIN
    UPDATE copy_relationships
    SET 
        daily_pnl = 0.0,
        copied_trades_today = 0,
        state = CASE 
            WHEN state = 'halted' AND state_reason LIKE '%daily%' THEN 'paused'
            ELSE state
        END,
        state_reason = CASE 
            WHEN state = 'halted' AND state_reason LIKE '%daily%' THEN 'Daily limit reset - awaiting restart'
            ELSE state_reason
        END,
        updated_at = CURRENT_TIMESTAMP;
END;
$$ LANGUAGE plpgsql;

-- Schedule daily reset (requires pg_cron extension)
-- SELECT cron.schedule('reset-copy-daily', '0 0 * * *', 'SELECT reset_copy_daily_stats()');


-- ============================================================
-- INSERT DEFAULT STRATEGY VERSION
-- ============================================================

-- Insert a default strategy version (weights would be encrypted in production)
-- INSERT INTO strategy_versions (name, version, description, weights_encrypted, weights_hash, enabled)
-- VALUES (
--     'Gold Robot Strategy',
--     '1.0.0',
--     'Default Gold trading strategy with multi-indicator scoring',
--     E'\\x...',  -- Encrypted weights would go here
--     'abc123...',
--     true
-- );

-- Add comment to tables
COMMENT ON TABLE strategy_versions IS 'Versioned strategy configurations with encrypted weights for IP protection';
COMMENT ON TABLE robot_state_snapshots IS 'Point-in-time snapshots of robot state for monitoring and recovery';
COMMENT ON TABLE device_tokens IS 'FCM device tokens for push notifications';
COMMENT ON TABLE copy_relationships IS 'Copy trading relationships with 5-state machine';
COMMENT ON TABLE copy_trades IS 'History of copied trades with execution quality metrics';
COMMENT ON TABLE master_traders IS 'Public profiles for master traders';

