-- Migration: 014_copy_trading.sql
-- Copy Trading tables

-- Master traders table
CREATE TABLE IF NOT EXISTS copy_trading_masters (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    display_name VARCHAR(100) NOT NULL,
    description TEXT,
    min_investment DECIMAL(15,2) DEFAULT 100.00,
    profit_share_percent DECIMAL(5,2) DEFAULT 20.00,
    
    -- Performance stats
    total_return_percent DECIMAL(10,2) DEFAULT 0,
    win_rate DECIMAL(5,2) DEFAULT 0,
    total_trades INTEGER DEFAULT 0,
    max_drawdown DECIMAL(10,2) DEFAULT 0,
    sharpe_ratio DECIMAL(5,2) DEFAULT 0,
    avg_trade_duration INTERVAL,
    follower_count INTEGER DEFAULT 0,
    total_aum DECIMAL(15,2) DEFAULT 0,
    
    -- Status
    is_active BOOLEAN DEFAULT TRUE,
    is_verified BOOLEAN DEFAULT FALSE,
    verification_date TIMESTAMPTZ,
    
    -- Timestamps
    last_trade_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    
    UNIQUE(user_id)
);

-- Follower subscriptions table
CREATE TABLE IF NOT EXISTS copy_trading_followers (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    follower_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    master_id UUID NOT NULL REFERENCES copy_trading_masters(id) ON DELETE CASCADE,
    
    -- Copy settings
    copy_mode VARCHAR(20) NOT NULL DEFAULT 'proportional', -- proportional, fixed_lot, fixed_risk, mirror
    risk_multiplier DECIMAL(5,2) DEFAULT 1.0,
    max_lot_size DECIMAL(10,2) DEFAULT 10.0,
    min_lot_size DECIMAL(10,2) DEFAULT 0.01,
    max_drawdown_percent DECIMAL(5,2) DEFAULT 20.0,
    
    -- Trade settings
    copy_stop_loss BOOLEAN DEFAULT TRUE,
    copy_take_profit BOOLEAN DEFAULT TRUE,
    reverse_trades BOOLEAN DEFAULT FALSE,
    
    -- Symbol filters
    symbols_whitelist TEXT[], -- NULL means all allowed
    symbols_blacklist TEXT[], -- NULL means none blocked
    
    -- Performance tracking
    total_profit DECIMAL(15,2) DEFAULT 0,
    total_trades_copied INTEGER DEFAULT 0,
    successful_copies INTEGER DEFAULT 0,
    failed_copies INTEGER DEFAULT 0,
    
    -- Status
    is_active BOOLEAN DEFAULT TRUE,
    pause_reason VARCHAR(255),
    
    -- Timestamps
    created_at TIMESTAMPTZ DEFAULT NOW(),
    ended_at TIMESTAMPTZ,
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    
    UNIQUE(follower_id, master_id)
);

-- Individual copy trades
CREATE TABLE IF NOT EXISTS copy_trades (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    follower_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    master_id UUID NOT NULL REFERENCES copy_trading_masters(id) ON DELETE CASCADE,
    
    -- Trade details
    master_ticket BIGINT NOT NULL,
    follower_ticket BIGINT,
    symbol VARCHAR(20) NOT NULL,
    direction VARCHAR(10) NOT NULL, -- buy, sell
    lot_size DECIMAL(10,2) NOT NULL,
    
    -- Prices
    open_price DECIMAL(15,5) NOT NULL,
    close_price DECIMAL(15,5),
    stop_loss DECIMAL(15,5),
    take_profit DECIMAL(15,5),
    
    -- Results
    profit DECIMAL(15,2),
    commission DECIMAL(10,2),
    swap DECIMAL(10,2),
    
    -- Status
    status VARCHAR(20) NOT NULL DEFAULT 'pending', -- pending, open, closed, failed, cancelled
    error_message TEXT,
    
    -- Timestamps
    opened_at TIMESTAMPTZ,
    closed_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Indexes
CREATE INDEX IF NOT EXISTS idx_masters_user ON copy_trading_masters(user_id);
CREATE INDEX IF NOT EXISTS idx_masters_active ON copy_trading_masters(is_active) WHERE is_active = TRUE;
CREATE INDEX IF NOT EXISTS idx_masters_return ON copy_trading_masters(total_return_percent DESC);
CREATE INDEX IF NOT EXISTS idx_masters_followers ON copy_trading_masters(follower_count DESC);

CREATE INDEX IF NOT EXISTS idx_followers_follower ON copy_trading_followers(follower_id);
CREATE INDEX IF NOT EXISTS idx_followers_master ON copy_trading_followers(master_id);
CREATE INDEX IF NOT EXISTS idx_followers_active ON copy_trading_followers(is_active) WHERE is_active = TRUE;

CREATE INDEX IF NOT EXISTS idx_copy_trades_follower ON copy_trades(follower_id);
CREATE INDEX IF NOT EXISTS idx_copy_trades_master ON copy_trades(master_id);
CREATE INDEX IF NOT EXISTS idx_copy_trades_master_ticket ON copy_trades(master_ticket);
CREATE INDEX IF NOT EXISTS idx_copy_trades_status ON copy_trades(status);
CREATE INDEX IF NOT EXISTS idx_copy_trades_created ON copy_trades(created_at DESC);

-- Comments
COMMENT ON TABLE copy_trading_masters IS 'Master traders available for copy trading';
COMMENT ON TABLE copy_trading_followers IS 'Follower subscriptions to master traders';
COMMENT ON TABLE copy_trades IS 'Individual trades copied from masters to followers';
COMMENT ON COLUMN copy_trading_followers.copy_mode IS 'proportional: scale by balance ratio, fixed_lot: use fixed size, fixed_risk: use risk %, mirror: exact copy';

