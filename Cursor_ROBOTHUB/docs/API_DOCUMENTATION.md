# RobotTraderHub API Documentation

## Base URL
```
http://localhost:3000/api
```

## Authentication

Most endpoints require authentication via JWT Bearer token.

### Headers
```
Authorization: Bearer <access_token>
Content-Type: application/json
```

---

## Auth Service

### POST /auth/register
Register a new user.

**Request Body:**
```json
{
  "email": "user@example.com",
  "password": "SecurePass123!",
  "first_name": "John",
  "last_name": "Doe"
}
```

**Response:**
```json
{
  "success": true,
  "user_id": "uuid",
  "email": "user@example.com"
}
```

### POST /auth/login
Login user.

**Request Body:**
```json
{
  "email": "user@example.com",
  "password": "SecurePass123!"
}
```

**Response:**
```json
{
  "success": true,
  "tokens": {
    "access_token": "jwt_token",
    "refresh_token": "refresh_token",
    "token_type": "Bearer",
    "expires_in": 900
  },
  "user_id": "uuid",
  "email": "user@example.com"
}
```

### POST /auth/refresh
Refresh access token.

**Request Body:**
```json
{
  "refresh_token": "refresh_token"
}
```

---

## User Service

### GET /users/{user_id}
Get user by ID.

**Response:**
```json
{
  "id": "uuid",
  "email": "user@example.com",
  "first_name": "John",
  "last_name": "Doe",
  "status": "active",
  "email_verified": true
}
```

### PUT /users/{user_id}
Update user.

**Request Body:**
```json
{
  "first_name": "Jane",
  "last_name": "Smith"
}
```

---

## Trading Service

### POST /trades
Create a new trade.

**Request Body:**
```json
{
  "user_id": "uuid",
  "symbol": "EURUSD",
  "direction": "buy",
  "entry_price": 1.10000,
  "volume": 0.1,
  "take_profit": 1.10500,
  "stop_loss": 1.09500,
  "trade_type": "manual"
}
```

### GET /users/{user_id}/trades
Get user trades.

**Query Parameters:**
- `symbol` (optional): Filter by symbol
- `status` (optional): Filter by status (open/closed)
- `limit` (optional): Limit results (default: 100)
- `offset` (optional): Offset for pagination

---

## Robot Service

### POST /robots/{robot_id}/start
Start a robot.

**Response:**
```json
{
  "success": true,
  "robot_id": "uuid",
  "container_id": "container_id",
  "status": "running"
}
```

### POST /robots/{robot_id}/stop
Stop a robot.

### POST /robots/{robot_id}/pause
Pause a robot.

### POST /robots/{robot_id}/resume
Resume a robot.

### GET /robots/{robot_id}/status
Get robot status.

---

## Signal Service

### GET /signals/user
Get user signals.

**Query Parameters:**
- `limit` (optional): Limit results (default: 50)
- `active_only` (optional): Only active signals (default: true)

**Response:**
```json
{
  "signals": [
    {
      "id": "uuid",
      "symbol": "EURUSD",
      "signal_type": "buy",
      "entry_price": 1.10000,
      "take_profit": 1.10500,
      "stop_loss": 1.09500,
      "confidence_level": 75,
      "created_at": "2024-01-01T00:00:00Z"
    }
  ]
}
```

---

## Payment Service

### POST /payments/checkout
Create checkout session.

**Request Body:**
```json
{
  "user_id": "uuid",
  "product_id": "uuid",
  "success_url": "https://example.com/success",
  "cancel_url": "https://example.com/cancel"
}
```

**Response:**
```json
{
  "success": true,
  "session_id": "stripe_session_id",
  "url": "https://checkout.stripe.com/..."
}
```

---

## Error Responses

All endpoints may return error responses:

```json
{
  "error": "Error message",
  "detail": "Detailed error description"
}
```

**Status Codes:**
- `400`: Bad Request
- `401`: Unauthorized
- `403`: Forbidden
- `404`: Not Found
- `500`: Internal Server Error

