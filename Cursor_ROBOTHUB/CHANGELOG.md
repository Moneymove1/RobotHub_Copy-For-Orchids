# Changelog

All notable changes to RobotTraderHub will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - 2024-12-24

### Added

#### Strategy Engine (Server-Side IP Protection)
- Server-side indicator calculations (RSI, MACD, EMA, Bollinger Bands, ADX, ATR, Stochastic)
- Encrypted strategy weights using Fernet (AES-256)
- Weighted signal scoring system with configurable thresholds
- Market filters (spread, news, session, volatility)
- Risk management (position sizing, drawdown limits, daily limits)
- 5-state robot state machine (RUNNING, DEGRADED, PAUSED, HALTED, EMERGENCY)
- A/B testing support with gradual rollouts

#### Cloud EA (Stateless Executor)
- New `RobotTraderHub_Cloud_EA.mq5` - stateless cloud executor
- Polls server every 2 seconds for trade decisions
- Heartbeat system for monitoring
- SHA-256 trade hashing to prevent duplicates
- Full OHLCV data transmission to server

#### FCM Push Notifications
- Firebase Cloud Messaging integration
- iOS and Android push notification support
- Device token management API
- Notification types: signals, trades, drawdown alerts, robot status
- React Native notification service

#### Copy Trading (Institutional Grade)
- 5-state machine for copy relationships
- SHA-256 trade hashing for duplicate prevention
- Slippage control (configurable max slippage %)
- Latency monitoring with auto-pause
- Daily and drawdown loss limit enforcement
- Symbol filtering (allowed/blocked lists)

#### Admin Controls
- Global kill switch for emergency stop
- Strategy version management
- A/B testing configuration
- Robot monitoring dashboard
- Client messaging system
- Audit logging

#### Database
- Strategy versions table with encrypted weights
- Device tokens for push notifications
- Copy trading relationships with state machine
- Copy trades history with execution quality metrics
- Robot state snapshots for monitoring

#### Security
- Fernet encryption service for sensitive data
- Strategy weight encryption
- Robot configuration encryption with watermarks
- Key rotation support

#### Documentation
- Updated README with architecture diagram
- Comprehensive .env.example
- Updated .gitignore for security

### Changed
- Enhanced copy trading service with slippage and latency controls
- Updated API router with new strategy and push notification endpoints

### Security
- Added STRATEGY_ENCRYPTION_KEY for IP protection
- Added ROBOT_MASTER_KEY for configuration encryption
- Added Firebase credentials handling

## [0.9.0] - 2024-12-20

### Added
- Initial platform implementation
- Member Hub with dashboard, trading, signals
- Admin Panel with client management
- MT5 account integration via MetaAPI
- Stripe payment integration
- Two-factor authentication
- WebSocket real-time updates
- TradingView charts integration
- Community and referral system

---

## Migration Notes

### Upgrading to 1.0.0

1. Run new database migrations:
   ```bash
   alembic upgrade head
   ```

2. Add new environment variables:
   ```bash
   STRATEGY_ENCRYPTION_KEY=your-32-char-key
   ROBOT_MASTER_KEY=your-32-char-key
   FIREBASE_CREDENTIALS_PATH=config/firebase-service-account.json
   FCM_ENABLED=true
   COPY_MAX_SLIPPAGE=0.5
   COPY_MAX_LATENCY_MS=500
   ```

3. If using copy trading, existing relationships will need to be recreated due to new state machine.

4. For mobile apps, ensure FCM is properly configured in Firebase Console.

