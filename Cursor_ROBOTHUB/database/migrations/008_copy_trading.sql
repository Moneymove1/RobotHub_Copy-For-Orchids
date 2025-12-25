-- Migration: 008_copy_trading.sql
-- Description: Copy Trading / Social Trading tables
-- Created: 2024-12-21

-- Trader profiles for copy trading
CREATE TABLE IF NOT EXISTS trader_profiles (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
    display_name VARCHAR(100) NOT NULL,
    bio TEXT,
    avatar_url VARCHAR(500),
    
    -- Performance metrics (calculated/cached)
    total_pnl DECIMAL(15, 2) DEFAULT 0,
    profit_percent DECIMAL(10, 2) DEFAULT 0,
    win_rate DECIMAL(5, 2) DEFAULT 0,
    total_trades INTEGER DEFAULT 0,
    max_drawdown DECIMAL(5, 2) DEFAULT 0,
    sharpe_ratio DECIMAL(5, 2),
    
    -- Risk classification
    risk_level VARCHAR(20) DEFAULT 'medium' CHECK (risk_level IN ('low', 'medium', 'high')),
    
    -- Settings
    min_copy_amount DECIMAL(10, 2) DEFAULT 100,
    max_followers INTEGER DEFAULT 1000,
    is_visible BOOLEAN DEFAULT TRUE,
    accepts_followers BOOLEAN DEFAULT TRUE,
    
    -- Trading info
    trading_symbols TEXT[], -- Array of traded symbols
    trading_since DATE,
    
    -- Stats
    followers_count INTEGER DEFAULT 0,
    copiers_count INTEGER DEFAULT 0,
    total_copied_volume DECIMAL(15, 2) DEFAULT 0,
    
    -- Verification
    is_verified BOOLEAN DEFAULT FALSE,
    verified_at TIMESTAMPTZ,
    
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Copy relationships (who follows whom)
CREATE TABLE IF NOT EXISTS copy_relationships (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    copier_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    trader_id UUID NOT NULL REFERENCES trader_profiles(id) ON DELETE CASCADE,
    
    -- Copy settings
    copy_ratio DECIMAL(5, 2) DEFAULT 1.0 CHECK (copy_ratio > 0 AND copy_ratio <= 2.0),
    max_risk_per_trade DECIMAL(5, 2) DEFAULT 2.0 CHECK (max_risk_per_trade > 0 AND max_risk_per_trade <= 10),
    max_open_trades INTEGER DEFAULT 10,
    max_drawdown_percent DECIMAL(5, 2) DEFAULT 20,
    stop_loss_multiplier DECIMAL(5, 2) DEFAULT 1.0,
    take_profit_multiplier DECIMAL(5, 2) DEFAULT 1.0,
    
    -- Filters
    copy_only_symbols TEXT[],
    exclude_symbols TEXT[],
    
    -- Status
    status VARCHAR(20) DEFAULT 'active' CHECK (status IN ('active', 'paused', 'stopped')),
    paused_at TIMESTAMPTZ,
    stopped_at TIMESTAMPTZ,
    stop_reason VARCHAR(255),
    
    -- Performance tracking
    total_copied_trades INTEGER DEFAULT 0,
    total_pnl DECIMAL(15, 2) DEFAULT 0,
    current_drawdown DECIMAL(5, 2) DEFAULT 0,
    
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    
    UNIQUE(copier_id, trader_id)
);

-- Copied trades
CREATE TABLE IF NOT EXISTS copied_trades (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    copy_relationship_id UUID NOT NULL REFERENCES copy_relationships(id) ON DELETE CASCADE,
    original_trade_id UUID REFERENCES trades(id) ON DELETE SET NULL,
    copier_trade_id UUID REFERENCES trades(id) ON DELETE SET NULL,
    
    -- Trade details
    symbol VARCHAR(20) NOT NULL,
    direction VARCHAR(10) NOT NULL CHECK (direction IN ('buy', 'sell')),
    original_volume DECIMAL(10, 4) NOT NULL,
    copied_volume DECIMAL(10, 4) NOT NULL,
    
    -- Prices
    original_entry DECIMAL(15, 5),
    copied_entry DECIMAL(15, 5),
    exit_price DECIMAL(15, 5),
    
    -- P&L
    original_pnl DECIMAL(15, 2),
    copied_pnl DECIMAL(15, 2),
    slippage DECIMAL(15, 5),
    
    -- Status
    status VARCHAR(20) DEFAULT 'open' CHECK (status IN ('pending', 'open', 'closed', 'failed', 'cancelled')),
    failure_reason VARCHAR(255),
    
    opened_at TIMESTAMPTZ DEFAULT NOW(),
    closed_at TIMESTAMPTZ,
    
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Trader performance history (for charts)
CREATE TABLE IF NOT EXISTS trader_performance_history (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    trader_id UUID NOT NULL REFERENCES trader_profiles(id) ON DELETE CASCADE,
    
    -- Snapshot date
    snapshot_date DATE NOT NULL,
    
    -- Performance metrics
    equity DECIMAL(15, 2),
    daily_pnl DECIMAL(15, 2),
    daily_profit_percent DECIMAL(10, 4),
    cumulative_pnl DECIMAL(15, 2),
    cumulative_profit_percent DECIMAL(10, 4),
    
    -- Trade stats
    trades_opened INTEGER DEFAULT 0,
    trades_closed INTEGER DEFAULT 0,
    winning_trades INTEGER DEFAULT 0,
    losing_trades INTEGER DEFAULT 0,
    
    -- Risk metrics
    drawdown DECIMAL(5, 2) DEFAULT 0,
    
    created_at TIMESTAMPTZ DEFAULT NOW(),
    
    UNIQUE(trader_id, snapshot_date)
);

-- Leaderboard cache (updated periodically)
CREATE TABLE IF NOT EXISTS trader_leaderboard (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    trader_id UUID NOT NULL UNIQUE REFERENCES trader_profiles(id) ON DELETE CASCADE,
    
    -- Rankings
    rank_overall INTEGER,
    rank_by_profit INTEGER,
    rank_by_win_rate INTEGER,
    rank_by_followers INTEGER,
    
    -- Metrics for ranking
    profit_30d DECIMAL(10, 2) DEFAULT 0,
    profit_90d DECIMAL(10, 2) DEFAULT 0,
    profit_365d DECIMAL(10, 2) DEFAULT 0,
    profit_all_time DECIMAL(10, 2) DEFAULT 0,
    
    -- Calculated at
    calculated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Indexes
CREATE INDEX IF NOT EXISTS idx_trader_profiles_user_id ON trader_profiles(user_id);
CREATE INDEX IF NOT EXISTS idx_trader_profiles_visible ON trader_profiles(is_visible) WHERE is_visible = TRUE;
CREATE INDEX IF NOT EXISTS idx_trader_profiles_risk_level ON trader_profiles(risk_level);
CREATE INDEX IF NOT EXISTS idx_trader_profiles_profit ON trader_profiles(profit_percent DESC);

CREATE INDEX IF NOT EXISTS idx_copy_relationships_copier ON copy_relationships(copier_id);
CREATE INDEX IF NOT EXISTS idx_copy_relationships_trader ON copy_relationships(trader_id);
CREATE INDEX IF NOT EXISTS idx_copy_relationships_status ON copy_relationships(status) WHERE status = 'active';

CREATE INDEX IF NOT EXISTS idx_copied_trades_relationship ON copied_trades(copy_relationship_id);
CREATE INDEX IF NOT EXISTS idx_copied_trades_status ON copied_trades(status) WHERE status = 'open';
CREATE INDEX IF NOT EXISTS idx_copied_trades_original ON copied_trades(original_trade_id);

CREATE INDEX IF NOT EXISTS idx_performance_history_trader ON trader_performance_history(trader_id, snapshot_date DESC);

CREATE INDEX IF NOT EXISTS idx_leaderboard_rank ON trader_leaderboard(rank_overall);

-- Triggers for updated_at
CREATE TRIGGER set_trader_profiles_updated_at
    BEFORE UPDATE ON trader_profiles
    FOR EACH ROW
    EXECUTE FUNCTION trigger_set_timestamp();

CREATE TRIGGER set_copy_relationships_updated_at
    BEFORE UPDATE ON copy_relationships
    FOR EACH ROW
    EXECUTE FUNCTION trigger_set_timestamp();

-- Function to update trader follower count
CREATE OR REPLACE FUNCTION update_trader_follower_count()
RETURNS TRIGGER AS $$
BEGIN
    IF TG_OP = 'INSERT' THEN
        UPDATE trader_profiles 
        SET followers_count = followers_count + 1,
            copiers_count = copiers_count + 1
        WHERE id = NEW.trader_id;
    ELSIF TG_OP = 'DELETE' THEN
        UPDATE trader_profiles 
        SET followers_count = GREATEST(followers_count - 1, 0),
            copiers_count = GREATEST(copiers_count - 1, 0)
        WHERE id = OLD.trader_id;
    END IF;
    RETURN NULL;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trigger_update_follower_count
    AFTER INSERT OR DELETE ON copy_relationships
    FOR EACH ROW
    EXECUTE FUNCTION update_trader_follower_count();

COMMENT ON TABLE trader_profiles IS 'Profiles for traders who allow others to copy their trades';
COMMENT ON TABLE copy_relationships IS 'Relationships between copiers and traders they follow';
COMMENT ON TABLE copied_trades IS 'Individual trades that were copied';
COMMENT ON TABLE trader_performance_history IS 'Historical performance snapshots for charts';
COMMENT ON TABLE trader_leaderboard IS 'Cached leaderboard rankings for fast retrieval';

