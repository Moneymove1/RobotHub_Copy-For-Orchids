-- Additional Performance Indexes
-- Migration: 002_add_performance_indexes.sql
-- Description: Add indexes for query optimization and performance

-- Users table indexes
CREATE INDEX IF NOT EXISTS idx_users_status ON users(status) WHERE deleted_at IS NULL;
CREATE INDEX IF NOT EXISTS idx_users_created_at ON users(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_users_last_login ON users(last_login DESC) WHERE last_login IS NOT NULL;

-- Subscriptions indexes
CREATE INDEX IF NOT EXISTS idx_subscriptions_user_product ON subscriptions(user_id, product_id);
CREATE INDEX IF NOT EXISTS idx_subscriptions_period_end ON subscriptions(current_period_end) WHERE status = 'active';
CREATE INDEX IF NOT EXISTS idx_subscriptions_stripe_id ON subscriptions(stripe_subscription_id) WHERE stripe_subscription_id IS NOT NULL;

-- Orders indexes
CREATE INDEX IF NOT EXISTS idx_orders_user_created ON orders(user_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_orders_status ON orders(status);
CREATE INDEX IF NOT EXISTS idx_orders_payment_intent ON orders(payment_intent_id) WHERE payment_intent_id IS NOT NULL;

-- Trades indexes (critical for performance)
CREATE INDEX IF NOT EXISTS idx_trades_user_status ON trades(user_id, status);
CREATE INDEX IF NOT EXISTS idx_trades_symbol_status ON trades(symbol, status);
CREATE INDEX IF NOT EXISTS idx_trades_robot_status ON trades(robot_id, status) WHERE robot_id IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_trades_entry_time_desc ON trades(entry_time DESC);
CREATE INDEX IF NOT EXISTS idx_trades_type_status ON trades(trade_type, status);
CREATE INDEX IF NOT EXISTS idx_trades_user_symbol_time ON trades(user_id, symbol, entry_time DESC);

-- Robots indexes
CREATE INDEX IF NOT EXISTS idx_robots_user_status ON robots(user_id, status);
CREATE INDEX IF NOT EXISTS idx_robots_status_updated ON robots(status, updated_at DESC);
CREATE INDEX IF NOT EXISTS idx_robots_trading_account ON robots(trading_account_id) WHERE trading_account_id IS NOT NULL;

-- Signals indexes
CREATE INDEX IF NOT EXISTS idx_signals_symbol_timeframe ON signals(symbol, timeframe);
CREATE INDEX IF NOT EXISTS idx_signals_active_expiration ON signals(is_active, expiration_time) WHERE is_active = true;
CREATE INDEX IF NOT EXISTS idx_signals_created_desc ON signals(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_signals_type_symbol ON signals(signal_type, symbol);

-- User signals indexes
CREATE INDEX IF NOT EXISTS idx_user_signals_user_delivered ON user_signals(user_id, delivered_at DESC);
CREATE INDEX IF NOT EXISTS idx_user_signals_user_signal ON user_signals(user_id, signal_id);
CREATE INDEX IF NOT EXISTS idx_user_signals_action ON user_signals(action_taken) WHERE action_taken IS NOT NULL;

-- Trading accounts indexes
CREATE INDEX IF NOT EXISTS idx_trading_accounts_user_broker ON trading_accounts(user_id, broker_id);
CREATE INDEX IF NOT EXISTS idx_trading_accounts_status ON trading_accounts(status);
CREATE INDEX IF NOT EXISTS idx_trading_accounts_account_number ON trading_accounts(account_number);

-- Notifications indexes
CREATE INDEX IF NOT EXISTS idx_notifications_user_read ON notifications(user_id, read_at) WHERE read_at IS NULL;
CREATE INDEX IF NOT EXISTS idx_notifications_user_created ON notifications(user_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_notifications_type_user ON notifications(type, user_id);

-- Audit logs indexes (critical for admin queries)
CREATE INDEX IF NOT EXISTS idx_audit_logs_user_action ON audit_logs(user_id, action) WHERE user_id IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_audit_logs_timestamp_desc ON audit_logs(timestamp DESC);
CREATE INDEX IF NOT EXISTS idx_audit_logs_resource ON audit_logs(resource_type, resource_id);
CREATE INDEX IF NOT EXISTS idx_audit_logs_action_resource ON audit_logs(action, resource_type);

-- System metrics indexes
CREATE INDEX IF NOT EXISTS idx_system_metrics_timestamp ON system_metrics(recorded_at DESC);
CREATE INDEX IF NOT EXISTS idx_system_metrics_service_timestamp ON system_metrics(service_name, recorded_at DESC);

-- Partial indexes for active records
CREATE INDEX IF NOT EXISTS idx_products_active ON products(is_active) WHERE is_active = true;
CREATE INDEX IF NOT EXISTS idx_signals_active_symbol ON signals(symbol, created_at DESC) WHERE is_active = true AND expiration_time > NOW();

-- Composite indexes for common query patterns
CREATE INDEX IF NOT EXISTS idx_trades_user_closed_pnl ON trades(user_id, status, pnl) WHERE status = 'closed';
CREATE INDEX IF NOT EXISTS idx_subscriptions_active_period ON subscriptions(status, current_period_start, current_period_end) WHERE status = 'active';

