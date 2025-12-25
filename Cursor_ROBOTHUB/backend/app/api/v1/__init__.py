"""
API v1 Router
Combines all endpoint routers
"""
from fastapi import APIRouter

from app.api.v1.endpoints import (
    auth,
    users,
    trading_accounts,
    robot,
    signals,
    trades,
    terminal,
    billing,
    notifications,
    support,
    community,
    referrals,
    admin,
    stripe_webhook,
    mt5_accounts,
    robot_instance,
    two_factor,
    strategy,
    push_notifications,
)

api_router = APIRouter()

# Auth endpoints
api_router.include_router(
    auth.router,
    prefix="/auth",
    tags=["Authentication"]
)

# User endpoints
api_router.include_router(
    users.router,
    prefix="/user",
    tags=["User"]
)

# Trading accounts
api_router.include_router(
    trading_accounts.router,
    prefix="/trading",
    tags=["Trading Accounts"]
)

# Robot
api_router.include_router(
    robot.router,
    prefix="/robot",
    tags=["Robot"]
)

# Signals
api_router.include_router(
    signals.router,
    prefix="/signals",
    tags=["Signals"]
)

# Trades
api_router.include_router(
    trades.router,
    prefix="/trades",
    tags=["Trades"]
)

# Terminal
api_router.include_router(
    terminal.router,
    prefix="/terminal",
    tags=["Terminal"]
)

# Billing
api_router.include_router(
    billing.router,
    prefix="/billing",
    tags=["Billing"]
)

# Notifications
api_router.include_router(
    notifications.router,
    prefix="/notifications",
    tags=["Notifications"]
)

# Support
api_router.include_router(
    support.router,
    prefix="/support",
    tags=["Support"]
)

# Community
api_router.include_router(
    community.router,
    prefix="/community",
    tags=["Community"]
)

# Referrals
api_router.include_router(
    referrals.router,
    prefix="/referrals",
    tags=["Referrals"]
)

# Admin
api_router.include_router(robot.router, prefix="/my-robot", tags=["robot"])
api_router.include_router(mt5_accounts.router, prefix="/mt5-accounts", tags=["mt5-accounts"])
api_router.include_router(terminal.router, prefix="/terminal", tags=["terminal"])

# Robot Instance
api_router.include_router(
    robot_instance.router,
    prefix="/my-robot",
    tags=["My Robot"]
)

# Stripe Webhooks
api_router.include_router(
    stripe_webhook.router,
    prefix="/stripe",
    tags=["Stripe"]
)

# Two-Factor Authentication
api_router.include_router(
    two_factor.router,
    prefix="/2fa",
    tags=["Two-Factor Auth"]
)

# Strategy Engine
api_router.include_router(
    strategy.router,
    prefix="/strategy",
    tags=["Strategy Engine"]
)

# Push Notifications
api_router.include_router(
    push_notifications.router,
    prefix="/push",
    tags=["Push Notifications"]
)

# Admin endpoints
api_router.include_router(
    admin.router,
    prefix="/admin",
    tags=["Admin"]
)

# Robot Files (Admin IDE)
try:
    from app.api.v1.endpoints import robot_files
    api_router.include_router(
        robot_files.router,
        tags=["Robot Files"]
    )
except ImportError:
    pass  # Module not ready yet

