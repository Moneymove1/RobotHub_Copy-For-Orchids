/**
 * TypeScript type definitions
 */

export interface User {
  id: string;
  email: string;
  first_name?: string;
  last_name?: string;
  status: 'active' | 'suspended' | 'deleted' | 'banned';
  email_verified: boolean;
  two_factor_enabled: boolean;
  created_at: string;
  last_login?: string;
}

export interface Robot {
  id: string;
  user_id: string;
  name: string;
  version: string;
  status: 'active' | 'inactive' | 'paused' | 'error' | 'maintenance';
  execution_mode: 'cloud' | 'local' | 'hybrid';
  trading_account_id?: string;
  balance: number;
  equity: number;
  total_trades: number;
  total_pnl: number;
  win_rate: number;
  created_at: string;
  updated_at: string;
}

export interface Trade {
  id: string;
  user_id: string;
  robot_id?: string;
  symbol: string;
  direction: 'buy' | 'sell';
  entry_price: number;
  exit_price?: number;
  volume: number;
  take_profit?: number;
  stop_loss?: number;
  pnl?: number;
  pnl_percentage?: number;
  status: 'open' | 'closed' | 'canceled' | 'pending';
  trade_type: 'manual' | 'robot' | 'signal' | 'copy';
  entry_time: string;
  exit_time?: string;
  created_at: string;
}

export interface Signal {
  id: string;
  symbol: string;
  signal_type: 'buy' | 'sell' | 'strong_buy' | 'strong_sell' | 'neutral';
  timeframe: string;
  entry_price?: number;
  take_profit?: number;
  stop_loss?: number;
  confidence_level?: number;
  rsi_value?: number;
  created_at: string;
  expiration_time?: string;
  delivered_at?: string;
  read_at?: string;
  action_taken?: 'opened' | 'ignored' | 'closed' | 'modified';
}

export interface Subscription {
  id: string;
  user_id: string;
  product_id: string;
  status: 'active' | 'canceled' | 'past_due' | 'unpaid' | 'trialing';
  current_period_start: string;
  current_period_end: string;
  product_type: 'robot' | 'signals' | 'bundle';
}

export interface AuthTokens {
  access_token: string;
  refresh_token: string;
  token_type: 'Bearer';
  expires_in: number;
}

