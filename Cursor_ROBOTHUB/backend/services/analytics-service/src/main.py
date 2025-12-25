"""
Analytics Service - Reporting and Export API
"""

from fastapi import FastAPI, HTTPException, Depends, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime, timedelta
import os
import sys

sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..', '..', 'shared'))

from database import get_db_connection
from middleware import require_role, get_current_user
from logger import get_logger

# Import routes
from .export_routes import router as export_router

app = FastAPI(
    title="RobotTraderHub - Analytics Service",
    description="Analytics, reporting, and data export functionality",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

logger = get_logger("analytics-service")

# Include export routes
app.include_router(export_router)


# ============ Analytics Models ============

class TradingStats(BaseModel):
    total_trades: int = 0
    winning_trades: int = 0
    losing_trades: int = 0
    win_rate: float = 0
    total_pnl: float = 0
    avg_win: float = 0
    avg_loss: float = 0
    profit_factor: float = 0
    max_drawdown: float = 0
    sharpe_ratio: Optional[float] = None


class EquityPoint(BaseModel):
    date: str
    equity: float
    pnl: float


class SymbolStats(BaseModel):
    symbol: str
    trades: int
    pnl: float
    win_rate: float


# ============ User Analytics ============

@app.get("/api/me/analytics/overview", response_model=TradingStats)
async def get_my_trading_overview(
    period: str = Query("all", regex="^(week|month|quarter|year|all)$"),
    current_user: dict = Depends(get_current_user)
):
    """Get trading overview statistics for the current user"""
    conn = await get_db_connection()
    try:
        date_filter = ""
        if period != "all":
            days = {"week": 7, "month": 30, "quarter": 90, "year": 365}
            date_filter = f"AND closed_at >= NOW() - INTERVAL '{days[period]} days'"
        
        stats = await conn.fetchrow(f"""
            SELECT 
                COUNT(*) as total_trades,
                COUNT(*) FILTER (WHERE profit > 0) as winning_trades,
                COUNT(*) FILTER (WHERE profit < 0) as losing_trades,
                COALESCE(SUM(profit), 0) as total_pnl,
                COALESCE(AVG(profit) FILTER (WHERE profit > 0), 0) as avg_win,
                COALESCE(ABS(AVG(profit) FILTER (WHERE profit < 0)), 0) as avg_loss
            FROM trades
            WHERE user_id = $1 AND status = 'closed' {date_filter}
        """, current_user["id"])
        
        total = stats["total_trades"] or 0
        wins = stats["winning_trades"] or 0
        avg_win = float(stats["avg_win"] or 0)
        avg_loss = float(stats["avg_loss"] or 0)
        
        profit_factor = 0
        if avg_loss > 0:
            total_wins = wins * avg_win
            total_losses = (total - wins) * avg_loss
            if total_losses > 0:
                profit_factor = total_wins / total_losses
        
        return TradingStats(
            total_trades=total,
            winning_trades=wins,
            losing_trades=stats["losing_trades"] or 0,
            win_rate=(wins / total * 100) if total > 0 else 0,
            total_pnl=float(stats["total_pnl"] or 0),
            avg_win=avg_win,
            avg_loss=avg_loss,
            profit_factor=round(profit_factor, 2)
        )
    finally:
        await conn.close()


@app.get("/api/me/analytics/equity", response_model=List[EquityPoint])
async def get_my_equity_curve(
    period: str = Query("month", regex="^(week|month|quarter|year)$"),
    current_user: dict = Depends(get_current_user)
):
    """Get equity curve data for charting"""
    conn = await get_db_connection()
    try:
        days = {"week": 7, "month": 30, "quarter": 90, "year": 365}
        
        rows = await conn.fetch("""
            SELECT 
                DATE(closed_at) as date,
                SUM(profit) as daily_pnl
            FROM trades
            WHERE user_id = $1 
              AND status = 'closed'
              AND closed_at >= NOW() - INTERVAL '%s days'
            GROUP BY DATE(closed_at)
            ORDER BY date
        """ % days[period], current_user["id"])
        
        # Calculate cumulative equity
        equity = 10000  # Starting balance
        result = []
        
        for row in rows:
            equity += float(row["daily_pnl"] or 0)
            result.append(EquityPoint(
                date=row["date"].isoformat(),
                equity=round(equity, 2),
                pnl=float(row["daily_pnl"] or 0)
            ))
        
        return result
    finally:
        await conn.close()


@app.get("/api/me/analytics/by-symbol", response_model=List[SymbolStats])
async def get_my_stats_by_symbol(
    period: str = Query("all", regex="^(week|month|quarter|year|all)$"),
    current_user: dict = Depends(get_current_user)
):
    """Get trading statistics grouped by symbol"""
    conn = await get_db_connection()
    try:
        date_filter = ""
        if period != "all":
            days = {"week": 7, "month": 30, "quarter": 90, "year": 365}
            date_filter = f"AND closed_at >= NOW() - INTERVAL '{days[period]} days'"
        
        rows = await conn.fetch(f"""
            SELECT 
                symbol,
                COUNT(*) as trades,
                COALESCE(SUM(profit), 0) as pnl,
                COUNT(*) FILTER (WHERE profit > 0) as wins
            FROM trades
            WHERE user_id = $1 AND status = 'closed' {date_filter}
            GROUP BY symbol
            ORDER BY pnl DESC
        """, current_user["id"])
        
        return [
            SymbolStats(
                symbol=row["symbol"],
                trades=row["trades"],
                pnl=float(row["pnl"]),
                win_rate=(row["wins"] / row["trades"] * 100) if row["trades"] > 0 else 0
            )
            for row in rows
        ]
    finally:
        await conn.close()


# ============ Admin Analytics ============

@app.get("/api/admin/analytics/dashboard")
async def get_admin_dashboard_analytics(
    current_user: dict = Depends(require_role(["admin", "super_admin"]))
):
    """Get admin dashboard analytics"""
    conn = await get_db_connection()
    try:
        # Users stats
        users = await conn.fetchrow("""
            SELECT 
                COUNT(*) as total,
                COUNT(*) FILTER (WHERE created_at >= NOW() - INTERVAL '30 days') as new_30d,
                COUNT(*) FILTER (WHERE last_login_at >= NOW() - INTERVAL '7 days') as active_7d
            FROM users
        """)
        
        # Revenue stats
        revenue = await conn.fetchrow("""
            SELECT 
                COALESCE(SUM(total_amount), 0) as total,
                COALESCE(SUM(total_amount) FILTER (WHERE created_at >= NOW() - INTERVAL '30 days'), 0) as last_30d,
                COALESCE(SUM(total_amount) FILTER (WHERE created_at >= NOW() - INTERVAL '7 days'), 0) as last_7d
            FROM orders WHERE status = 'completed'
        """)
        
        # Robot stats
        robots = await conn.fetchrow("""
            SELECT 
                COUNT(*) as total,
                COUNT(*) FILTER (WHERE status = 'active') as active
            FROM user_robots
        """)
        
        # Subscription stats
        subs = await conn.fetchrow("""
            SELECT 
                COUNT(*) as total,
                COUNT(*) FILTER (WHERE status = 'active') as active
            FROM subscriptions
        """)
        
        return {
            "users": {
                "total": users["total"],
                "new_30d": users["new_30d"],
                "active_7d": users["active_7d"]
            },
            "revenue": {
                "total": float(revenue["total"]),
                "last_30d": float(revenue["last_30d"]),
                "last_7d": float(revenue["last_7d"])
            },
            "robots": {
                "total": robots["total"],
                "active": robots["active"]
            },
            "subscriptions": {
                "total": subs["total"],
                "active": subs["active"]
            }
        }
    finally:
        await conn.close()


@app.get("/api/admin/analytics/revenue")
async def get_revenue_analytics(
    period: str = Query("month", regex="^(week|month|quarter|year)$"),
    current_user: dict = Depends(require_role(["admin", "super_admin"]))
):
    """Get detailed revenue analytics"""
    conn = await get_db_connection()
    try:
        days = {"week": 7, "month": 30, "quarter": 90, "year": 365}
        
        # Daily revenue
        daily = await conn.fetch("""
            SELECT 
                DATE(created_at) as date,
                COUNT(*) as orders,
                COALESCE(SUM(total_amount), 0) as revenue
            FROM orders
            WHERE status = 'completed' 
              AND created_at >= NOW() - INTERVAL '%s days'
            GROUP BY DATE(created_at)
            ORDER BY date
        """ % days[period])
        
        # By product type
        by_type = await conn.fetch("""
            SELECT 
                product_type,
                COUNT(*) as orders,
                COALESCE(SUM(total_amount), 0) as revenue
            FROM orders
            WHERE status = 'completed'
              AND created_at >= NOW() - INTERVAL '%s days'
            GROUP BY product_type
        """ % days[period])
        
        return {
            "daily": [
                {
                    "date": row["date"].isoformat(),
                    "orders": row["orders"],
                    "revenue": float(row["revenue"])
                }
                for row in daily
            ],
            "by_product_type": [
                {
                    "type": row["product_type"],
                    "orders": row["orders"],
                    "revenue": float(row["revenue"])
                }
                for row in by_type
            ]
        }
    finally:
        await conn.close()


# ============ Health Check ============

@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "analytics-service"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8010)
