"""
Export Routes - CSV/PDF Export API for reports
"""

from fastapi import APIRouter, HTTPException, Depends, Query, Response
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime, timedelta
from io import StringIO, BytesIO
import csv
import os
import sys

sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..', '..', 'shared'))

from database import get_db_connection
from middleware import require_role, get_current_user
from logger import get_logger

router = APIRouter(prefix="/api", tags=["Export"])
logger = get_logger("export-routes")


# ============ Helper Functions ============

def generate_csv(data: List[dict], columns: List[str]) -> str:
    """Generate CSV string from data"""
    output = StringIO()
    writer = csv.DictWriter(output, fieldnames=columns, extrasaction='ignore')
    writer.writeheader()
    writer.writerows(data)
    return output.getvalue()


def format_datetime(dt) -> str:
    """Format datetime for export"""
    if dt is None:
        return ""
    if isinstance(dt, str):
        return dt
    return dt.strftime("%Y-%m-%d %H:%M:%S")


def format_currency(amount) -> str:
    """Format currency for export"""
    if amount is None:
        return "$0.00"
    return f"${float(amount):,.2f}"


# ============ User Exports ============

@router.get("/me/trades/export")
async def export_my_trades(
    format: str = Query("csv", regex="^(csv|json)$"),
    period: str = Query("month", regex="^(week|month|quarter|year|all)$"),
    current_user: dict = Depends(get_current_user)
):
    """Export user's trade history"""
    conn = await get_db_connection()
    try:
        # Build date filter
        date_filter = ""
        if period == "week":
            date_filter = "AND created_at >= NOW() - INTERVAL '7 days'"
        elif period == "month":
            date_filter = "AND created_at >= NOW() - INTERVAL '30 days'"
        elif period == "quarter":
            date_filter = "AND created_at >= NOW() - INTERVAL '90 days'"
        elif period == "year":
            date_filter = "AND created_at >= NOW() - INTERVAL '365 days'"
        
        rows = await conn.fetch(f"""
            SELECT 
                id, symbol, type, volume, open_price, close_price,
                stop_loss, take_profit, profit, commission, swap,
                opened_at, closed_at, status, robot_id
            FROM trades
            WHERE user_id = $1 {date_filter}
            ORDER BY opened_at DESC
        """, current_user["id"])
        
        trades = []
        for row in rows:
            trades.append({
                "Trade ID": row["id"],
                "Symbol": row["symbol"],
                "Type": row["type"],
                "Volume": row["volume"],
                "Open Price": row["open_price"],
                "Close Price": row["close_price"] or "",
                "Stop Loss": row["stop_loss"] or "",
                "Take Profit": row["take_profit"] or "",
                "Profit": format_currency(row["profit"]),
                "Commission": format_currency(row["commission"]),
                "Swap": format_currency(row["swap"]),
                "Opened At": format_datetime(row["opened_at"]),
                "Closed At": format_datetime(row["closed_at"]),
                "Status": row["status"],
                "Robot ID": row["robot_id"] or "Manual"
            })
        
        if format == "json":
            return trades
        
        # Generate CSV
        columns = list(trades[0].keys()) if trades else []
        csv_content = generate_csv(trades, columns)
        
        filename = f"trades_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        
        return Response(
            content=csv_content,
            media_type="text/csv",
            headers={"Content-Disposition": f"attachment; filename={filename}"}
        )
    finally:
        await conn.close()


@router.get("/me/signals/export")
async def export_my_signals(
    format: str = Query("csv", regex="^(csv|json)$"),
    period: str = Query("month", regex="^(week|month|quarter|year|all)$"),
    current_user: dict = Depends(get_current_user)
):
    """Export user's signal history"""
    conn = await get_db_connection()
    try:
        date_filter = ""
        if period != "all":
            days = {"week": 7, "month": 30, "quarter": 90, "year": 365}
            date_filter = f"AND s.created_at >= NOW() - INTERVAL '{days[period]} days'"
        
        rows = await conn.fetch(f"""
            SELECT 
                s.id, s.symbol, s.direction, s.entry_price, s.stop_loss,
                s.take_profit, s.status, s.result, s.pips_gained,
                s.created_at, s.executed_at, s.closed_at
            FROM signals s
            JOIN user_signal_subscriptions us ON s.subscription_id = us.subscription_id
            WHERE us.user_id = $1 {date_filter}
            ORDER BY s.created_at DESC
        """, current_user["id"])
        
        signals = []
        for row in rows:
            signals.append({
                "Signal ID": row["id"],
                "Symbol": row["symbol"],
                "Direction": row["direction"],
                "Entry Price": row["entry_price"],
                "Stop Loss": row["stop_loss"],
                "Take Profit": row["take_profit"],
                "Status": row["status"],
                "Result": row["result"] or "",
                "Pips": row["pips_gained"] or 0,
                "Created": format_datetime(row["created_at"]),
                "Executed": format_datetime(row["executed_at"]),
                "Closed": format_datetime(row["closed_at"])
            })
        
        if format == "json":
            return signals
        
        columns = list(signals[0].keys()) if signals else []
        csv_content = generate_csv(signals, columns)
        
        filename = f"signals_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        
        return Response(
            content=csv_content,
            media_type="text/csv",
            headers={"Content-Disposition": f"attachment; filename={filename}"}
        )
    finally:
        await conn.close()


@router.get("/me/invoices/export")
async def export_my_invoices(
    format: str = Query("csv", regex="^(csv|json)$"),
    year: Optional[int] = None,
    current_user: dict = Depends(get_current_user)
):
    """Export user's invoice history"""
    conn = await get_db_connection()
    try:
        date_filter = ""
        if year:
            date_filter = f"AND EXTRACT(YEAR FROM created_at) = {year}"
        
        rows = await conn.fetch(f"""
            SELECT 
                id, invoice_number, amount, tax_amount, total_amount,
                status, payment_method, description, created_at, paid_at
            FROM invoices
            WHERE user_id = $1 {date_filter}
            ORDER BY created_at DESC
        """, current_user["id"])
        
        invoices = []
        for row in rows:
            invoices.append({
                "Invoice Number": row["invoice_number"],
                "Amount": format_currency(row["amount"]),
                "Tax": format_currency(row["tax_amount"]),
                "Total": format_currency(row["total_amount"]),
                "Status": row["status"],
                "Payment Method": row["payment_method"] or "",
                "Description": row["description"] or "",
                "Date": format_datetime(row["created_at"]),
                "Paid At": format_datetime(row["paid_at"])
            })
        
        if format == "json":
            return invoices
        
        columns = list(invoices[0].keys()) if invoices else []
        csv_content = generate_csv(invoices, columns)
        
        filename = f"invoices_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        
        return Response(
            content=csv_content,
            media_type="text/csv",
            headers={"Content-Disposition": f"attachment; filename={filename}"}
        )
    finally:
        await conn.close()


# ============ Admin Exports ============

@router.get("/admin/users/export")
async def admin_export_users(
    format: str = Query("csv", regex="^(csv|json)$"),
    status: Optional[str] = None,
    current_user: dict = Depends(require_role(["admin", "super_admin"]))
):
    """Admin: Export all users"""
    conn = await get_db_connection()
    try:
        query = """
            SELECT 
                u.id, u.email, u.first_name, u.last_name, u.role,
                u.status, u.email_verified, u.created_at, u.last_login_at,
                (SELECT COUNT(*) FROM orders WHERE user_id = u.id) as total_orders,
                (SELECT COALESCE(SUM(total_amount), 0) FROM orders WHERE user_id = u.id AND status = 'completed') as total_spent
            FROM users u
            WHERE 1=1
        """
        params = []
        
        if status:
            query += " AND u.status = $1"
            params.append(status)
        
        query += " ORDER BY u.created_at DESC"
        
        rows = await conn.fetch(query, *params)
        
        users = []
        for row in rows:
            users.append({
                "User ID": row["id"],
                "Email": row["email"],
                "First Name": row["first_name"] or "",
                "Last Name": row["last_name"] or "",
                "Role": row["role"],
                "Status": row["status"],
                "Email Verified": "Yes" if row["email_verified"] else "No",
                "Created At": format_datetime(row["created_at"]),
                "Last Login": format_datetime(row["last_login_at"]),
                "Total Orders": row["total_orders"],
                "Total Spent": format_currency(row["total_spent"])
            })
        
        if format == "json":
            return users
        
        columns = list(users[0].keys()) if users else []
        csv_content = generate_csv(users, columns)
        
        filename = f"users_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        
        return Response(
            content=csv_content,
            media_type="text/csv",
            headers={"Content-Disposition": f"attachment; filename={filename}"}
        )
    finally:
        await conn.close()


@router.get("/admin/orders/export")
async def admin_export_orders(
    format: str = Query("csv", regex="^(csv|json)$"),
    period: str = Query("month", regex="^(week|month|quarter|year|all)$"),
    status: Optional[str] = None,
    current_user: dict = Depends(require_role(["admin", "super_admin"]))
):
    """Admin: Export all orders"""
    conn = await get_db_connection()
    try:
        date_filter = ""
        if period != "all":
            days = {"week": 7, "month": 30, "quarter": 90, "year": 365}
            date_filter = f"AND o.created_at >= NOW() - INTERVAL '{days[period]} days'"
        
        query = f"""
            SELECT 
                o.id, o.order_number, u.email as user_email,
                o.product_type, o.product_id, o.amount, o.tax_amount,
                o.total_amount, o.status, o.payment_method,
                o.created_at, o.completed_at
            FROM orders o
            JOIN users u ON o.user_id = u.id
            WHERE 1=1 {date_filter}
        """
        params = []
        
        if status:
            query += f" AND o.status = ${len(params) + 1}"
            params.append(status)
        
        query += " ORDER BY o.created_at DESC"
        
        rows = await conn.fetch(query, *params)
        
        orders = []
        for row in rows:
            orders.append({
                "Order Number": row["order_number"],
                "User Email": row["user_email"],
                "Product Type": row["product_type"],
                "Product ID": row["product_id"],
                "Amount": format_currency(row["amount"]),
                "Tax": format_currency(row["tax_amount"]),
                "Total": format_currency(row["total_amount"]),
                "Status": row["status"],
                "Payment Method": row["payment_method"] or "",
                "Created At": format_datetime(row["created_at"]),
                "Completed At": format_datetime(row["completed_at"])
            })
        
        if format == "json":
            return orders
        
        columns = list(orders[0].keys()) if orders else []
        csv_content = generate_csv(orders, columns)
        
        filename = f"orders_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        
        return Response(
            content=csv_content,
            media_type="text/csv",
            headers={"Content-Disposition": f"attachment; filename={filename}"}
        )
    finally:
        await conn.close()


@router.get("/admin/robots/export")
async def admin_export_robots(
    format: str = Query("csv", regex="^(csv|json)$"),
    current_user: dict = Depends(require_role(["admin", "super_admin"]))
):
    """Admin: Export all robot instances"""
    conn = await get_db_connection()
    try:
        rows = await conn.fetch("""
            SELECT 
                ur.id, u.email as user_email, rd.name as robot_name,
                ur.status, ur.created_at, ur.updated_at,
                (SELECT COUNT(*) FROM trades WHERE robot_id = ur.id) as total_trades,
                (SELECT COALESCE(SUM(profit), 0) FROM trades WHERE robot_id = ur.id) as total_pnl
            FROM user_robots ur
            JOIN users u ON ur.user_id = u.id
            JOIN robot_definitions rd ON ur.robot_definition_id = rd.id
            ORDER BY ur.created_at DESC
        """)
        
        robots = []
        for row in rows:
            robots.append({
                "Robot ID": row["id"],
                "User Email": row["user_email"],
                "Robot Name": row["robot_name"],
                "Status": row["status"],
                "Total Trades": row["total_trades"],
                "Total P&L": format_currency(row["total_pnl"]),
                "Created At": format_datetime(row["created_at"]),
                "Updated At": format_datetime(row["updated_at"])
            })
        
        if format == "json":
            return robots
        
        columns = list(robots[0].keys()) if robots else []
        csv_content = generate_csv(robots, columns)
        
        filename = f"robots_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        
        return Response(
            content=csv_content,
            media_type="text/csv",
            headers={"Content-Disposition": f"attachment; filename={filename}"}
        )
    finally:
        await conn.close()


@router.get("/admin/referrals/export")
async def admin_export_referrals(
    format: str = Query("csv", regex="^(csv|json)$"),
    current_user: dict = Depends(require_role(["admin", "super_admin"]))
):
    """Admin: Export referral data"""
    conn = await get_db_connection()
    try:
        rows = await conn.fetch("""
            SELECT 
                r.id, 
                u1.email as referrer_email,
                u2.email as referred_email,
                r.referral_code, r.status, r.commission_earned,
                r.created_at, r.converted_at
            FROM referrals r
            JOIN users u1 ON r.referrer_id = u1.id
            JOIN users u2 ON r.referred_id = u2.id
            ORDER BY r.created_at DESC
        """)
        
        referrals = []
        for row in rows:
            referrals.append({
                "Referral ID": row["id"],
                "Referrer Email": row["referrer_email"],
                "Referred Email": row["referred_email"],
                "Code": row["referral_code"],
                "Status": row["status"],
                "Commission": format_currency(row["commission_earned"]),
                "Created At": format_datetime(row["created_at"]),
                "Converted At": format_datetime(row["converted_at"])
            })
        
        if format == "json":
            return referrals
        
        columns = list(referrals[0].keys()) if referrals else []
        csv_content = generate_csv(referrals, columns)
        
        filename = f"referrals_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        
        return Response(
            content=csv_content,
            media_type="text/csv",
            headers={"Content-Disposition": f"attachment; filename={filename}"}
        )
    finally:
        await conn.close()


@router.get("/admin/revenue/export")
async def admin_export_revenue_report(
    format: str = Query("csv", regex="^(csv|json)$"),
    period: str = Query("month", regex="^(week|month|quarter|year)$"),
    current_user: dict = Depends(require_role(["admin", "super_admin"]))
):
    """Admin: Export revenue report"""
    conn = await get_db_connection()
    try:
        # Determine grouping and date filter
        if period == "week":
            group_by = "DATE(created_at)"
            date_filter = "created_at >= NOW() - INTERVAL '7 days'"
            date_format = "Day"
        elif period == "month":
            group_by = "DATE(created_at)"
            date_filter = "created_at >= NOW() - INTERVAL '30 days'"
            date_format = "Day"
        elif period == "quarter":
            group_by = "DATE_TRUNC('week', created_at)"
            date_filter = "created_at >= NOW() - INTERVAL '90 days'"
            date_format = "Week"
        else:  # year
            group_by = "DATE_TRUNC('month', created_at)"
            date_filter = "created_at >= NOW() - INTERVAL '365 days'"
            date_format = "Month"
        
        rows = await conn.fetch(f"""
            SELECT 
                {group_by} as period,
                COUNT(*) as orders,
                COALESCE(SUM(amount), 0) as revenue,
                COALESCE(SUM(tax_amount), 0) as tax,
                COALESCE(SUM(total_amount), 0) as total
            FROM orders
            WHERE {date_filter} AND status = 'completed'
            GROUP BY {group_by}
            ORDER BY {group_by}
        """)
        
        report = []
        for row in rows:
            report.append({
                date_format: format_datetime(row["period"]) if row["period"] else "",
                "Orders": row["orders"],
                "Revenue": format_currency(row["revenue"]),
                "Tax": format_currency(row["tax"]),
                "Total": format_currency(row["total"])
            })
        
        if format == "json":
            return report
        
        columns = list(report[0].keys()) if report else []
        csv_content = generate_csv(report, columns)
        
        filename = f"revenue_report_{period}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        
        return Response(
            content=csv_content,
            media_type="text/csv",
            headers={"Content-Disposition": f"attachment; filename={filename}"}
        )
    finally:
        await conn.close()

