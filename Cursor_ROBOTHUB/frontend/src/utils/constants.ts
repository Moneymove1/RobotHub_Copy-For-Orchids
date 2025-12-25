/**
 * Application Constants
 */

// API
export const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:3000/api';
export const WS_URL = import.meta.env.VITE_WS_URL || 'ws://localhost:3000';

// Trading
export const VALID_TRADING_SYMBOLS = [
  'EURUSD', 'GBPUSD', 'USDJPY', 'USDCHF', 'AUDUSD', 'USDCAD', 'NZDUSD',
  'EURJPY', 'GBPJPY', 'EURGBP', 'AUDJPY', 'EURAUD', 'EURCAD', 'EURNZD',
  'GBPAUD', 'GBPCAD', 'GBPCHF', 'AUDCAD', 'AUDCHF', 'CADCHF', 'NZDCAD',
  'NZDCHF', 'NZDJPY', 'SGDJPY', 'EURCHF', 'AUDNZD', 'GBPNZD'
];

export const TRADING_SYMBOL_DECIMALS = 5;

// Prices
export const MIN_PRICE = 0.00001;
export const MAX_PRICE = 999999.99;

// Volumes
export const MIN_VOLUME = 0.01;
export const MAX_VOLUME = 100.0;

// Pagination
export const DEFAULT_PAGE_SIZE = 20;
export const DEFAULT_PAGE_SIZE_LARGE = 50;

// Cache
export const CACHE_TTL_SHORT = 60; // 1 minute
export const CACHE_TTL_MEDIUM = 300; // 5 minutes
export const CACHE_TTL_LONG = 3600; // 1 hour

// Status
export const ROBOT_STATUS = {
  ACTIVE: 'active',
  INACTIVE: 'inactive',
  PAUSED: 'paused',
  ERROR: 'error',
  MAINTENANCE: 'maintenance',
} as const;

export const TRADE_STATUS = {
  OPEN: 'open',
  CLOSED: 'closed',
  CANCELED: 'canceled',
  PENDING: 'pending',
} as const;

export const SIGNAL_TYPE = {
  BUY: 'buy',
  SELL: 'sell',
  STRONG_BUY: 'strong_buy',
  STRONG_SELL: 'strong_sell',
  NEUTRAL: 'neutral',
} as const;

