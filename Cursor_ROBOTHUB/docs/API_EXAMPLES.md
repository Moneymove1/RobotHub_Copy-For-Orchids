# RobotTraderHub API Examples

This document provides practical examples for using the RobotTraderHub API.

## Table of Contents

1. [Authentication](#authentication)
2. [User Management](#user-management)
3. [Trading Operations](#trading-operations)
4. [Signals](#signals)
5. [Robots](#robots)
6. [WebSocket Real-time Updates](#websocket-real-time-updates)

## Base URL

```
Production: https://api.robottraderhub.com
Development: http://localhost:3000
```

## Authentication

### Register User

```bash
curl -X POST https://api.robottraderhub.com/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "password": "SecurePassword123!",
    "first_name": "John",
    "last_name": "Doe"
  }'
```

Response:
```json
{
  "success": true,
  "user_id": "123e4567-e89b-12d3-a456-426614174000",
  "message": "User registered successfully. Please check your email for verification."
}
```

### Login

```bash
curl -X POST https://api.robottraderhub.com/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "password": "SecurePassword123!"
  }'
```

Response:
```json
{
  "success": true,
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "user_id": "123e4567-e89b-12d3-a456-426614174000",
  "expires_in": 900
}
```

### Using Access Token

Include the access token in the Authorization header:

```bash
curl -X GET https://api.robottraderhub.com/api/users/me \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"
```

### Refresh Token

```bash
curl -X POST https://api.robottraderhub.com/api/auth/refresh \
  -H "Content-Type: application/json" \
  -d '{
    "refresh_token": "YOUR_REFRESH_TOKEN"
  }'
```

## User Management

### Get User Profile

```bash
curl -X GET https://api.robottraderhub.com/api/users/{user_id}/profile \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"
```

Response:
```json
{
  "user_id": "123e4567-e89b-12d3-a456-426614174000",
  "email": "user@example.com",
  "first_name": "John",
  "last_name": "Doe",
  "phone": "+1234567890",
  "country": "US",
  "kyc_status": "verified",
  "created_at": "2024-01-15T10:30:00Z"
}
```

### Update User Profile

```bash
curl -X PUT https://api.robottraderhub.com/api/users/{user_id} \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "first_name": "John",
    "last_name": "Smith",
    "phone": "+1234567890"
  }'
```

### Get User Preferences

```bash
curl -X GET https://api.robottraderhub.com/api/users/{user_id}/preferences \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"
```

Response:
```json
{
  "theme": "dark",
  "notifications_email": true,
  "notifications_push": true,
  "notifications_sms": false,
  "notifications_trade": true,
  "notifications_signal": true,
  "default_currency": "USD",
  "default_timeframe": "1D"
}
```

## Trading Operations

### Get User Trades

```bash
curl -X GET "https://api.robottraderhub.com/api/trading/users/{user_id}/trades?status=open&limit=50" \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"
```

Response:
```json
{
  "trades": [
    {
      "id": "trade-uuid",
      "symbol": "EURUSD",
      "direction": "buy",
      "trade_type": "robot",
      "entry_price": 1.0850,
      "volume": 0.1,
      "status": "open",
      "entry_time": "2024-01-20T14:30:00Z",
      "pnl": null,
      "robot_id": "robot-uuid"
    }
  ],
  "total": 1,
  "page": 1,
  "limit": 50
}
```

### Get Trade Statistics

```bash
curl -X GET "https://api.robottraderhub.com/api/trading/users/{user_id}/statistics?period_days=30" \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"
```

Response:
```json
{
  "total_trades": 150,
  "closed_trades": 140,
  "open_trades": 10,
  "total_pnl": 1250.50,
  "avg_pnl": 8.93,
  "total_profit": 2000.00,
  "total_loss": -749.50,
  "winning_trades": 95,
  "losing_trades": 45,
  "win_rate": 67.86,
  "period_days": 30
}
```

### Create Manual Trade

```bash
curl -X POST https://api.robottraderhub.com/api/trading/trades \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "user-uuid",
    "symbol": "EURUSD",
    "direction": "buy",
    "trade_type": "manual",
    "entry_price": 1.0850,
    "volume": 0.1,
    "take_profit": 1.0900,
    "stop_loss": 1.0800
  }'
```

### Close Trade

```bash
curl -X PUT https://api.robottraderhub.com/api/trading/trades/{trade_id}/close \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "exit_price": 1.0880
  }'
```

## Signals

### Get User Signals

```bash
curl -X GET "https://api.robottraderhub.com/api/signals/users/{user_id}/signals?active_only=true&limit=20" \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"
```

Response:
```json
{
  "signals": [
    {
      "id": "signal-uuid",
      "symbol": "EURUSD",
      "signal_type": "rsi",
      "timeframe": "1H",
      "entry_price": 1.0850,
      "take_profit": 1.0900,
      "stop_loss": 1.0800,
      "confidence_level": 85,
      "rsi_value": 30.5,
      "created_at": "2024-01-20T15:00:00Z",
      "expiration_time": "2024-01-20T17:00:00Z",
      "delivered_at": "2024-01-20T15:00:05Z",
      "action_taken": null
    }
  ],
  "total": 1
}
```

### Mark Signal as Read

```bash
curl -X PUT https://api.robottraderhub.com/api/signals/user-signals/{signal_id}/read \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"
```

### Execute Signal Trade

```bash
curl -X POST https://api.robottraderhub.com/api/signals/user-signals/{signal_id}/execute \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "volume": 0.1
  }'
```

## Robots

### Get User Robots

```bash
curl -X GET https://api.robottraderhub.com/api/robots/users/{user_id}/robots \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"
```

Response:
```json
{
  "robots": [
    {
      "id": "robot-uuid",
      "name": "Advanced RSI Bot",
      "version": "2.1.0",
      "status": "active",
      "trading_account_id": "account-uuid",
      "created_at": "2024-01-10T10:00:00Z",
      "started_at": "2024-01-10T10:05:00Z"
    }
  ]
}
```

### Activate Robot

```bash
curl -X POST https://api.robottraderhub.com/api/robots/robots/{robot_id}/activate \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "trading_account_id": "account-uuid",
    "settings": {
      "risk_level": "moderate",
      "max_daily_trades": 10
    }
  }'
```

### Stop Robot

```bash
curl -X POST https://api.robottraderhub.com/api/robots/robots/{robot_id}/stop \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"
```

### Get Robot Metrics

```bash
curl -X GET "https://api.robottraderhub.com/api/robots/robots/{robot_id}/metrics?period_days=7" \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"
```

Response:
```json
{
  "robot_id": "robot-uuid",
  "period_days": 7,
  "total_trades": 45,
  "win_rate": 68.89,
  "total_pnl": 250.75,
  "avg_pnl": 5.57,
  "max_drawdown": -50.25,
  "sharpe_ratio": 1.85,
  "uptime_percentage": 99.5
}
```

## WebSocket Real-time Updates

### Connect to WebSocket

```javascript
const token = 'YOUR_ACCESS_TOKEN';
const ws = new WebSocket(`wss://api.robottraderhub.com/ws?token=${token}`);

ws.onopen = () => {
  console.log('WebSocket connected');
  
  // Subscribe to trade updates
  ws.send(JSON.stringify({
    type: 'subscribe',
    channel: 'trades',
    user_id: 'user-uuid'
  }));
  
  // Subscribe to signal updates
  ws.send(JSON.stringify({
    type: 'subscribe',
    channel: 'signals',
    user_id: 'user-uuid'
  }));
};

ws.onmessage = (event) => {
  const message = JSON.parse(event.data);
  console.log('Received:', message);
  
  switch(message.type) {
    case 'trade_created':
      console.log('New trade:', message.data);
      break;
    case 'trade_updated':
      console.log('Trade updated:', message.data);
      break;
    case 'signal_new':
      console.log('New signal:', message.data);
      break;
  }
};

ws.onerror = (error) => {
  console.error('WebSocket error:', error);
};

ws.onclose = () => {
  console.log('WebSocket disconnected');
};
```

### Subscribe to Channels

Available channels:
- `trades:{user_id}` - Trade updates
- `signals:{symbol}` - Signal updates
- `robot_status:{robot_id}` - Robot status updates
- `market_data:{symbol}` - Market data updates
- `notifications:{user_id}` - User notifications

### Example: React Hook

```typescript
import { useEffect, useState } from 'react';

function useWebSocket(channels: string[], token: string) {
  const [messages, setMessages] = useState<any[]>([]);
  const [ws, setWs] = useState<WebSocket | null>(null);

  useEffect(() => {
    const websocket = new WebSocket(`wss://api.robottraderhub.com/ws?token=${token}`);
    
    websocket.onopen = () => {
      channels.forEach(channel => {
        websocket.send(JSON.stringify({
          type: 'subscribe',
          channel
        }));
      });
    };
    
    websocket.onmessage = (event) => {
      const message = JSON.parse(event.data);
      setMessages(prev => [...prev, message]);
    };
    
    setWs(websocket);
    
    return () => {
      websocket.close();
    };
  }, [channels, token]);

  return { messages, ws };
}
```

## Error Handling

### Standard Error Response

```json
{
  "error": "Error message",
  "code": "ERROR_CODE",
  "details": {
    "field": "additional error details"
  }
}
```

### Common Error Codes

- `UNAUTHORIZED`: Invalid or expired token
- `FORBIDDEN`: Insufficient permissions
- `NOT_FOUND`: Resource not found
- `VALIDATION_ERROR`: Invalid request data
- `RATE_LIMIT_EXCEEDED`: Too many requests
- `INTERNAL_SERVER_ERROR`: Server error

### Example Error Handling

```javascript
async function apiCall(url, options) {
  try {
    const response = await fetch(url, options);
    
    if (!response.ok) {
      const error = await response.json();
      throw new Error(error.error || 'Request failed');
    }
    
    return await response.json();
  } catch (error) {
    if (error.message === 'Unauthorized') {
      // Refresh token or redirect to login
      refreshToken();
    }
    throw error;
  }
}
```

## Rate Limiting

Rate limits are enforced per endpoint:
- General endpoints: 100 requests per minute
- Trading endpoints: 60 requests per minute
- Authentication: 10 requests per minute

Rate limit headers:
```
X-RateLimit-Limit: 100
X-RateLimit-Remaining: 95
X-RateLimit-Reset: 1640995200
```

## Pagination

Most list endpoints support pagination:

```bash
curl -X GET "https://api.robottraderhub.com/api/trading/trades?page=1&limit=50" \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"
```

Response includes pagination metadata:
```json
{
  "data": [...],
  "pagination": {
    "page": 1,
    "limit": 50,
    "total": 250,
    "total_pages": 5,
    "has_next": true,
    "has_prev": false
  }
}
```

## Full API Documentation

For complete API documentation:
- Swagger UI: `https://api.robottraderhub.com/docs`
- ReDoc: `https://api.robottraderhub.com/redoc`
- OpenAPI Spec: `https://api.robottraderhub.com/openapi.json`

---

Last updated: 2024

