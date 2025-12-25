"""
Admin Endpoints
User management, Products, Finance, Monitoring
"""
from fastapi import APIRouter, Depends, HTTPException, status, Query, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime, timedelta

from app.core.database import get_db
from app.api.deps import get_current_user, require_admin
from app.models.user import User
from app.models.product import Product
from app.models.subscription import Subscription
from app.models.invoice import Invoice
from app.models.support_ticket import SupportTicket
from app.models.audit_log import AuditLog
from app.models.coupon import Coupon
from app.models.announcement import Announcement
from app.models.referral import ReferralPayout
from app.services.entitlement_service import entitlement_service
from app.services.entitlement_service import entitlement_service
from app.services.audit_service import audit_service
from app.services.email_service import email_service
from app.core.security import hash_password, generate_random_token
from app.core.redis import cache
from app.core.websocket import manager

router = APIRouter()


# Dashboard
@router.get("/dashboard")
async def get_dashboard(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    _: None = Depends(require_admin)
):
    """Get admin dashboard data"""
    today = datetime.utcnow().date()
    month_start = today.replace(day=1)
    
    # Get stats
    total_users = await User.count(db)
    new_users_today = await User.count(db, created_after=today)
    new_users_month = await User.count(db, created_after=month_start)
    active_users = await User.count(db, status="active")
    
    total_revenue = await Invoice.sum_amount(db, status="paid")
    revenue_today = await Invoice.sum_amount(db, status="paid", after=today)
    revenue_month = await Invoice.sum_amount(db, status="paid", after=month_start)
    
    active_subs = await Subscription.count(db, status="active")
    open_tickets = await SupportTicket.count(db, status="open")
    
    return {
        "users": {
            "total": total_users,
            "newToday": new_users_today,
            "newMonth": new_users_month,
            "active": active_users,
        },
        "revenue": {
            "total": total_revenue,
            "today": revenue_today,
            "month": revenue_month,
        },
        "subscriptions": {
            "active": active_subs,
        },
        "support": {
            "openTickets": open_tickets,
        }
    }


# Users
class UserListResponse(BaseModel):
    id: str
    email: str
    firstName: str
    lastName: str
    role: str
    status: str
    createdAt: datetime
    lastLoginAt: Optional[datetime]


class CreateUserRequest(BaseModel):
    email: str
    firstName: str
    lastName: str
    role: str = "member"
    sendInvite: bool = True


class UserDetailResponse(UserListResponse):
    phone: Optional[str]
    country: Optional[str]
    emailVerified: bool
    kycVerified: bool
    is2FAEnabled: bool
    referralCode: str
    entitlements: List[str]
    subscriptions: List[dict]
    totalSpent: float





@router.post("/users", status_code=status.HTTP_201_CREATED)
async def create_user(
    request: CreateUserRequest,
    background_tasks: BackgroundTasks = None,  # Add BackgroundTasks dependency if not present in main router signature
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    _: None = Depends(require_admin)
):
    """Create new user and optionally send invite"""
    # Check if exists
    existing = await User.get_by_email(db, request.email)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )
    
    # Create with random password (placeholder)
    temp_password = generate_random_token(16)
    user = User(
        email=request.email,
        password_hash=hash_password(temp_password),
        first_name=request.firstName,
        last_name=request.lastName,
        role=request.role,
        status="pending_invite" if request.sendInvite else "active",
        referral_code=generate_random_token(8).upper(),
        email_verified=False
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    
    # Handle invite
    if request.sendInvite:
        # Generate set password token (7 days validity)
        token = generate_random_token(32)
        await cache.set(
            f"initial_password:{token}",
            {"user_id": str(user.id), "email": user.email},
            ttl=604800 # 7 days
        )
        
        # Send email
        await email_service.send_set_password_email(
            user.email,
            token,
            user.first_name
        )
    
    await audit_service.log(
        db,
        action="admin_user_created",
        user_id=current_user.id,
        category="admin",
        metadata={"created_user": str(user.id), "email": user.email}
    )
    
    return {"id": str(user.id), "message": "User created successfully"}


@router.get("/users", response_model=List[UserListResponse])
async def get_users(
    search: Optional[str] = None,
    status: Optional[str] = None,
    role: Optional[str] = None,
    limit: int = Query(default=50, le=100),
    offset: int = 0,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    _: None = Depends(require_admin)
):
    """Get all users"""
    users = await User.get_all(
        db,
        search=search,
        status=status,
        role=role,
        limit=limit,
        offset=offset
    )
    
    return [
        UserListResponse(
            id=str(u.id),
            email=u.email,
            firstName=u.first_name,
            lastName=u.last_name,
            role=u.role,
            status=u.status,
            createdAt=u.created_at,
            lastLoginAt=u.last_login_at,
        )
        for u in users
    ]


@router.get("/users/{user_id}", response_model=UserDetailResponse)
async def get_user(
    user_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    _: None = Depends(require_admin)
):
    """Get user details"""
    user = await User.get_by_id(db, user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    entitlements = await entitlement_service.get_active_scopes(db, user_id)
    subs = await Subscription.get_by_user(db, user.id)
    total_spent = await Invoice.sum_amount(db, user_id=user_id, status="paid")
    
    return UserDetailResponse(
        id=str(user.id),
        email=user.email,
        firstName=user.first_name,
        lastName=user.last_name,
        phone=user.phone,
        country=user.country,
        role=user.role,
        status=user.status,
        emailVerified=user.email_verified,
        kycVerified=user.kyc_verified,
        is2FAEnabled=user.is_2fa_enabled,
        referralCode=user.referral_code,
        createdAt=user.created_at,
        lastLoginAt=user.last_login_at,
        entitlements=entitlements,
        subscriptions=[
            {
                "id": str(s.id),
                "product": s.product.name,
                "status": s.status,
                "expiresAt": s.current_period_end.isoformat(),
            }
            for s in subs
        ],
        totalSpent=total_spent,
    )


class UpdateUserRequest(BaseModel):
    status: Optional[str] = None
    role: Optional[str] = None


@router.put("/users/{user_id}")
async def update_user(
    user_id: str,
    request: UpdateUserRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    _: None = Depends(require_admin)
):
    """Update user"""
    user = await User.get_by_id(db, user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    if request.status:
        user.status = request.status
    if request.role:
        user.role = request.role
    
    await db.commit()
    
    await audit_service.log(
        db,
        action="admin_user_updated",
        user_id=current_user.id,
        category="admin",
        metadata={"target_user": user_id, "changes": request.dict(exclude_none=True)}
    )
    
    return {"message": "User updated"}


# Products
class ProductRequest(BaseModel):
    sku: str
    name: str
    description: str
    price: float
    currency: str = "USD"
    productType: str
    billingInterval: Optional[str] = None
    features: List[str] = []
    scopes: List[str] = []
    popular: bool = False
    active: bool = True


@router.get("/products")
async def admin_get_products(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    _: None = Depends(require_admin)
):
    """Get all products (including inactive)"""
    products = await Product.get_all(db)
    return products


@router.post("/products")
async def create_product(
    request: ProductRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    _: None = Depends(require_admin)
):
    """Create product"""
    product = Product(
        sku=request.sku,
        name=request.name,
        description=request.description,
        price=request.price,
        currency=request.currency,
        product_type=request.productType,
        billing_interval=request.billingInterval,
        features=request.features,
        scopes=request.scopes,
        popular=request.popular,
        active=request.active,
    )
    db.add(product)
    await db.commit()
    await db.refresh(product)
    
    return {"id": str(product.id), "message": "Product created"}


@router.put("/products/{product_id}")
async def update_product(
    product_id: str,
    request: ProductRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    _: None = Depends(require_admin)
):
    """Update product"""
    product = await Product.get_by_id(db, product_id)
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found"
        )
    
    product.name = request.name
    product.description = request.description
    product.price = request.price
    product.features = request.features
    product.scopes = request.scopes
    product.popular = request.popular
    product.active = request.active
    
    await db.commit()
    return {"message": "Product updated"}


# Coupons
class CouponRequest(BaseModel):
    code: str
    discountType: str  # percentage, fixed
    discountValue: float
    description: str
    maxUses: Optional[int] = None
    expiresAt: Optional[datetime] = None
    productIds: List[str] = []


@router.get("/coupons")
async def get_coupons(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    _: None = Depends(require_admin)
):
    """Get all coupons"""
    coupons = await Coupon.get_all(db)
    return coupons


@router.post("/coupons")
async def create_coupon(
    request: CouponRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    _: None = Depends(require_admin)
):
    """Create coupon"""
    coupon = Coupon(
        code=request.code.upper(),
        discount_type=request.discountType,
        discount_value=request.discountValue,
        description=request.description,
        max_uses=request.maxUses,
        expires_at=request.expiresAt,
        product_ids=request.productIds,
    )
    db.add(coupon)
    await db.commit()
    
    return {"id": str(coupon.id), "message": "Coupon created"}


# Announcements
class AnnouncementRequest(BaseModel):
    title: str
    message: str
    announcementType: str  # info, warning, promotion
    priority: int = 0
    expiresAt: Optional[datetime] = None


@router.get("/announcements")
async def admin_get_announcements(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    _: None = Depends(require_admin)
):
    """Get all announcements"""
    return await Announcement.get_all(db)


@router.post("/announcements")
async def create_announcement(
    request: AnnouncementRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    _: None = Depends(require_admin)
):
    """Create announcement"""
    announcement = Announcement(
        title=request.title,
        message=request.message,
        announcement_type=request.announcementType,
        priority=request.priority,
        expires_at=request.expiresAt,
    )
    db.add(announcement)
    await db.commit()
    
    # Broadcast announcement
    await manager.broadcast_to_channel("notifications", {
        "type": "announcement",
        "payload": {
            "title": request.title,
            "message": request.message,
            "type": request.announcementType,
            "timestamp": datetime.utcnow().isoformat()
        }
    })
    
    return {"id": str(announcement.id), "message": "Announcement created"}


# Referral Payouts
@router.get("/payouts")
async def get_pending_payouts(
    status: str = "pending",
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    _: None = Depends(require_admin)
):
    """Get pending payout requests"""
    payouts = await ReferralPayout.get_by_status(db, status)
    return payouts


@router.post("/payouts/{payout_id}/approve")
async def approve_payout(
    payout_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    _: None = Depends(require_admin)
):
    """Approve payout request"""
    payout = await ReferralPayout.get_by_id(db, payout_id)
    if not payout:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Payout not found"
        )
    
    payout.status = "approved"
    payout.processed_at = datetime.utcnow()
    payout.processed_by = current_user.id
    await db.commit()
    
    return {"message": "Payout approved"}


@router.post("/payouts/{payout_id}/reject")
async def reject_payout(
    payout_id: str,
    reason: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    _: None = Depends(require_admin)
):
    """Reject payout request"""
    payout = await ReferralPayout.get_by_id(db, payout_id)
    if not payout:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Payout not found"
        )
    
    payout.status = "rejected"
    payout.rejection_reason = reason
    payout.processed_at = datetime.utcnow()
    payout.processed_by = current_user.id
    await db.commit()
    
    return {"message": "Payout rejected"}


# Audit Logs
@router.get("/audit-logs")
async def get_audit_logs(
    category: Optional[str] = None,
    user_id: Optional[str] = None,
    action: Optional[str] = None,
    limit: int = Query(default=100, le=500),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    _: None = Depends(require_admin)
):
    """Get audit logs"""
    logs = await AuditLog.get_recent(
        db,
        category=category,
        user_id=user_id,
        action=action,
        limit=limit
    )
    return logs


# Support Tickets (Admin view)
@router.get("/tickets")
async def admin_get_tickets(
    status: Optional[str] = None,
    priority: Optional[str] = None,
    limit: int = Query(default=50, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    _: None = Depends(require_admin)
):
    """Get all support tickets"""
    tickets = await SupportTicket.get_all(db, status=status, priority=priority, limit=limit)
    return tickets


@router.put("/tickets/{ticket_id}")
async def admin_update_ticket(
    ticket_id: str,
    status: Optional[str] = None,
    priority: Optional[str] = None,
    assigned_to: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    _: None = Depends(require_admin)
):
    """Update ticket (admin)"""
    ticket = await SupportTicket.get_by_id(db, ticket_id)
    if not ticket:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ticket not found"
        )
    
    if status:
        ticket.status = status
    if priority:
        ticket.priority = priority
    if assigned_to:
        ticket.assigned_to_id = assigned_to
    
    ticket.updated_at = datetime.utcnow()
    await db.commit()
    
    return {"message": "Ticket updated"}


# Simulation & Diagnostics
class SimulateSignalRequest(BaseModel):
    pair: str = "EUR/USD"
    signalType: str = "buy"
    entry: float
    tp: List[float]
    sl: float

@router.post("/simulate/signal")
async def simulate_signal(
    request: SimulateSignalRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    _: None = Depends(require_admin)
):
    """Simulate a new signal for testing real-time broadcasts"""
    # Simply broadcast it
    await manager.broadcast_to_channel("signals", {
        "type": "new_signal",
        "payload": {
            "pair": request.pair,
            "type": request.signalType,
            "entry": request.entry,
            "takeProfit": request.tp,
            "stopLoss": request.sl,
            "timestamp": datetime.utcnow().isoformat()
        }
    })
    
    return {"message": "Signal simulated and broadcasted"}


# =============================================
# Robot Monitoring & Control (Admin)
# =============================================

from app.models.robot_config import RobotConfig
from app.models.mt5_account import MT5Account
from sqlalchemy import select, func, desc, or_

@router.get("/robot-instances")
async def get_all_robot_instances(
    status_filter: Optional[str] = None,
    limit: int = Query(default=100, le=500),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    _: None = Depends(require_admin)
):
    """
    Get all robot instances (configs) across all users
    """
    # Build query with joins
    query = select(
        RobotConfig,
        User.email.label('user_email'),
        User.first_name.label('user_first_name'),
        User.last_name.label('user_last_name'),
        MT5Account.login.label('account_login'),
        MT5Account.broker_name.label('broker'),
        MT5Account.balance.label('balance'),
        MT5Account.equity.label('equity')
    ).join(
        User, User.id == RobotConfig.user_id
    ).outerjoin(
        MT5Account, MT5Account.id == RobotConfig.trading_account_id
    ).order_by(desc(RobotConfig.updated_at)).limit(limit)
    
    if status_filter:
        query = query.where(RobotConfig.status == status_filter)
    
    result = await db.execute(query)
    rows = result.all()
    
    instances = []
    for row in rows:
        config = row[0]
        # Get real-time status from service cache if running
        live_data = {}
        if config.status == 'running':
             try:
                 from app.services.robot_service import robot_service
                 live_data = await robot_service.get_status(str(config.user_id))
             except:
                 pass

        instances.append({
            "id": str(config.id),
            "userId": str(config.user_id),
            "userName": f"{row.user_first_name} {row.user_last_name}".strip() or "Unknown",
            "userEmail": row.user_email,
            "robotName": "Gold Scalper Pro", 
            "robotVersion": "2.1.0",
            "accountLogin": row.account_login or "N/A",
            "broker": row.broker or "Unknown",
            "platform": "mt5",
            "status": config.status,
            "balance": float(row.balance) if row.balance else 0,
            "equity": float(row.equity) if row.equity else 0,
            "profit": live_data.get("todayProfit", 0.0),
            "profitPercent": 0.0, # Calculate if needed
            "openTrades": live_data.get("openPositions", 0),
            "totalTrades": live_data.get("todayTrades", 0),
            "winRate": 0,
            "lastSync": datetime.utcnow().isoformat(), # Mock for now
            "createdAt": config.created_at.isoformat(),
            "config": config.to_dict()
        })
    
    return instances


@router.get("/robot-monitoring")
async def get_robot_monitoring_stats(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    _: None = Depends(require_admin)
):
    """
    Get robot monitoring statistics for admin dashboard
    """
    # Get counts by status
    total_query = select(func.count()).select_from(RobotConfig)
    running_query = select(func.count()).select_from(RobotConfig).where(RobotConfig.status == 'running')
    stopped_query = select(func.count()).select_from(RobotConfig).where(RobotConfig.status == 'stopped')
    error_query = select(func.count()).select_from(RobotConfig).where(or_(RobotConfig.status == 'error', RobotConfig.status == 'paused'))
    
    total = (await db.execute(total_query)).scalar() or 0
    running = (await db.execute(running_query)).scalar() or 0
    stopped = (await db.execute(stopped_query)).scalar() or 0
    errored = (await db.execute(error_query)).scalar() or 0
    
    # Get total balance and equity
    balance_query = select(func.sum(MT5Account.balance)).where(
        MT5Account.user_id.in_(
            select(RobotConfig.user_id).where(RobotConfig.status == 'running')
        )
    )
    equity_query = select(func.sum(MT5Account.equity)).where(
        MT5Account.user_id.in_(
            select(RobotConfig.user_id).where(RobotConfig.status == 'running')
        )
    )
    
    total_balance = (await db.execute(balance_query)).scalar() or 0
    total_equity = (await db.execute(equity_query)).scalar() or 0
    total_profit = total_equity - total_balance if total_balance else 0
    profit_percent = (total_profit / total_balance * 100) if total_balance else 0
    
    # Get robot instances with user info
    instances = await get_all_robot_instances(limit=50, current_user=current_user, db=db, _=None)
    
    return {
        "summary_stats": {
            "total": total,
            "active": running,
            "stopped": stopped,
            "errored": errored,
            "totalBalance": float(total_balance or 0),
            "totalEquity": float(total_equity or 0),
            "totalProfitToday": round(profit_percent, 2)
        },
        "robot_instances": instances
    }


class AdminRobotActionRequest(BaseModel):
    action: str  # 'start', 'stop', 'pause', 'restart', 'force_stop'
    reason: Optional[str] = None


@router.post("/robot-instances/{instance_id}/control")
async def admin_robot_control(
    instance_id: str,
    request: AdminRobotActionRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    _: None = Depends(require_admin)
):
    """
    Admin control actions for robot instances
    Actions: start, stop, pause, restart, force_stop
    """
    # Get robot config instead of instance
    result = await db.execute(
        select(RobotConfig).where(RobotConfig.id == instance_id)
    )
    robot = result.scalar_one_or_none()
    
    if not robot:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Robot instance (config) not found"
        )
    
    old_status = robot.status
    
    if request.action == 'start':
        robot.status = 'running'
    elif request.action in ['stop', 'force_stop']:
        robot.status = 'stopped'
    elif request.action == 'pause':
        robot.status = 'paused'
    elif request.action == 'restart':
        robot.status = 'running'
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid action: {request.action}"
        )
    
    # Also update via service to ensure runtime effect
    from app.services.robot_service import robot_service
    try:
        if request.action == 'start' or request.action == 'restart':
            await robot_service.start(str(robot.user_id))
        elif request.action == 'stop':
            await robot_service.stop(str(robot.user_id))
    except Exception as e:
        logger.warning(f"Robot service action failed: {e}")  # Log error but persist DB status change

    
    await db.commit()
    
    # Audit log
    await audit_service.log(
        db,
        action=f"admin_robot_{request.action}",
        user_id=current_user.id,
        category="admin",
        metadata={
            "robot_instance_id": instance_id,
            "old_status": old_status,
            "new_status": robot.status,
            "reason": request.reason
        }
    )
    
    # Notify user via WebSocket
    await manager.send_to_user(str(robot.user_id), {
        "type": "robot_control",
        "action": request.action,
        "status": robot.status,
        "reason": request.reason,
        "admin": True
    })
    
    return {
        "success": True,
        "instance_id": instance_id,
        "action": request.action,
        "previous_status": old_status,
        "current_status": robot.status
    }


class AdminMessageRequest(BaseModel):
    subject: str
    message: str
    priority: str = "normal"  # normal, high, urgent


@router.post("/robot-instances/{instance_id}/message")
async def admin_message_client(
    instance_id: str,
    request: AdminMessageRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    _: None = Depends(require_admin)
):
    """
    Send a message to the client who owns this robot instance
    """
    # Get robot instance with user
    result = await db.execute(
        select(RobotInstance, User).join(User, User.id == RobotInstance.user_id).where(
            RobotInstance.id == instance_id
        )
    )
    row = result.one_or_none()
    
    if not row:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Robot instance not found"
        )
    
    robot, user = row
    
    # Send real-time notification
    await manager.send_to_user(str(user.id), {
        "type": "admin_message",
        "subject": request.subject,
        "message": request.message,
        "priority": request.priority,
        "from": "Support Team",
        "timestamp": datetime.utcnow().isoformat()
    })
    
    # Send email in background
    background_tasks.add_task(
        email_service.send_template,
        to_email=user.email,
        template="admin_notification",
        context={
            "user_name": user.first_name or user.email,
            "subject": request.subject,
            "message": request.message,
            "priority": request.priority
        }
    )
    
    # Create notification record
    from app.models.notification import Notification
    notification = Notification(
        user_id=user.id,
        title=request.subject,
        message=request.message,
        type="admin_message",
        priority=request.priority
    )
    db.add(notification)
    await db.commit()
    
    return {
        "success": True,
        "sent_to": user.email,
        "notification_created": True
    }


@router.get("/robot-instances/{instance_id}/logs")
async def admin_get_robot_logs(
    instance_id: str,
    limit: int = Query(default=100, le=500),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    _: None = Depends(require_admin)
):
    """
    Get logs for a specific robot instance (admin view)
    """
    from app.models.robot_log import RobotLog
    
    result = await db.execute(
        select(RobotLog)
        .where(RobotLog.robot_instance_id == instance_id)
        .order_by(RobotLog.created_at.desc())
        .limit(limit)
    )
    logs = result.scalars().all()
    
    return [
        {
            "id": str(log.id),
            "level": log.level,
            "message": log.message,
            "context": log.context,
            "created_at": log.created_at.isoformat()
        }
        for log in logs
    ]


@router.get("/robot-instances/{instance_id}/trades")
async def admin_get_robot_trades(
    instance_id: str,
    limit: int = Query(default=50, le=200),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    _: None = Depends(require_admin)
):
    """
    Get trade history for a specific robot instance (admin view)
    """
    from app.models.robot_trade import RobotTrade
    
    result = await db.execute(
        select(RobotTrade)
        .where(RobotTrade.robot_instance_id == instance_id)
        .order_by(RobotTrade.close_time.desc())
        .limit(limit)
    )
    trades = result.scalars().all()
    
    return [
        {
            "id": str(t.id),
            "symbol": t.symbol,
            "type": t.trade_type,
            "volume": float(t.volume),
            "openPrice": float(t.open_price),
            "closePrice": float(t.close_price) if t.close_price else None,
            "openTime": t.open_time.isoformat() if t.open_time else None,
            "closeTime": t.close_time.isoformat() if t.close_time else None,
            "profit": float(t.profit) if t.profit else 0,
            "pips": float(t.pips) if t.pips else 0
        }
        for t in trades
    ]


# =============================================
# GLOBAL KILL SWITCH & EMERGENCY CONTROLS
# =============================================

@router.post("/kill-switch")
async def global_kill_switch(
    reason: str = "Emergency stop",
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    _: None = Depends(require_admin)
):
    """
    EMERGENCY: Stop all trading robots and copy trading immediately
    
    This is a global kill switch that:
    1. Stops all running robot instances
    2. Stops all copy trading relationships
    3. Logs the emergency action
    4. Broadcasts emergency notification to all users
    """
    import logging
    logger = logging.getLogger(__name__)
    
    # Import services
    from app.services.strategy_engine import list_engines, get_engine
    from app.services.copy_trading_service import copy_trading_service
    
    stopped_robots = 0
    stopped_copy = 0
    errors = []
    
    # Stop all strategy engines
    try:
        for robot_id in list_engines():
            engine = get_engine(robot_id)
            if engine:
                engine.emergency_stop(f"Global kill switch: {reason}")
                stopped_robots += 1
    except Exception as e:
        errors.append(f"Strategy engines: {str(e)}")
    
    # Stop all copy trading relationships
    try:
        stopped_copy = await copy_trading_service.emergency_stop_all(reason)
    except Exception as e:
        errors.append(f"Copy trading: {str(e)}")
    
    # Stop all robot instances in database
    try:
        await db.execute(
            """
            UPDATE robot_instances 
            SET status = 'emergency_stopped', 
                updated_at = NOW()
            WHERE status IN ('running', 'paused', 'degraded')
            """
        )
        await db.commit()
    except Exception as e:
        errors.append(f"Database update: {str(e)}")
    
    # Audit log
    await audit_service.log(
        db,
        action="global_kill_switch",
        user_id=current_user.id,
        category="emergency",
        metadata={
            "reason": reason,
            "stopped_robots": stopped_robots,
            "stopped_copy": stopped_copy,
            "errors": errors
        }
    )
    
    # Broadcast emergency notification
    await manager.broadcast_to_channel("system", {
        "type": "emergency",
        "message": "Trading has been stopped by administrator",
        "reason": reason,
        "timestamp": datetime.utcnow().isoformat()
    })
    
    logger.error(f"GLOBAL KILL SWITCH activated by {current_user.email}: {reason}")
    
    return {
        "success": True,
        "message": "Emergency stop executed",
        "stopped_robots": stopped_robots,
        "stopped_copy_relationships": stopped_copy,
        "errors": errors,
        "timestamp": datetime.utcnow().isoformat()
    }


# =============================================
# STRATEGY VERSION MANAGEMENT (A/B TESTING)
# =============================================

from app.services.strategy_version_service import strategy_version_service


class CreateStrategyVersionRequest(BaseModel):
    name: str
    version: str
    description: str
    weights: Dict[str, Any]
    minConfidence: float = 60.0
    rolloutPercentage: float = 0.0  # Start at 0% for safety


@router.get("/strategy-versions")
async def list_strategy_versions(
    name: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    _: None = Depends(require_admin)
):
    """Get all strategy versions"""
    versions = await strategy_version_service.list_versions(name)
    return [v.to_dict() for v in versions]


@router.post("/strategy-versions")
async def create_strategy_version(
    request: CreateStrategyVersionRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    _: None = Depends(require_admin)
):
    """Create a new strategy version (for A/B testing)"""
    version = await strategy_version_service.create_version(
        name=request.name,
        version=request.version,
        description=request.description,
        weights=request.weights,
        min_confidence=request.minConfidence,
        rollout_percentage=request.rolloutPercentage
    )
    
    await audit_service.log(
        db,
        action="strategy_version_created",
        user_id=current_user.id,
        category="admin",
        metadata={
            "version_id": version.id,
            "name": version.name,
            "version": version.version
        }
    )
    
    return version.to_dict()


@router.post("/strategy-versions/{version_id}/enable")
async def enable_strategy_version(
    version_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    _: None = Depends(require_admin)
):
    """Enable a strategy version for use"""
    success = await strategy_version_service.enable_version(version_id)
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Strategy version not found"
        )
    
    await audit_service.log(
        db,
        action="strategy_version_enabled",
        user_id=current_user.id,
        category="admin",
        metadata={"version_id": version_id}
    )
    
    return {"message": "Strategy version enabled", "version_id": version_id}


@router.post("/strategy-versions/{version_id}/disable")
async def disable_strategy_version(
    version_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    _: None = Depends(require_admin)
):
    """Disable a strategy version"""
    success = await strategy_version_service.disable_version(version_id)
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Strategy version not found"
        )
    
    await audit_service.log(
        db,
        action="strategy_version_disabled",
        user_id=current_user.id,
        category="admin",
        metadata={"version_id": version_id}
    )
    
    return {"message": "Strategy version disabled", "version_id": version_id}


class SetRolloutRequest(BaseModel):
    percentage: float  # 0-100


@router.put("/strategy-versions/{version_id}/rollout")
async def set_strategy_rollout(
    version_id: str,
    request: SetRolloutRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    _: None = Depends(require_admin)
):
    """Set A/B testing rollout percentage for a strategy version"""
    success = await strategy_version_service.set_rollout_percentage(
        version_id, request.percentage
    )
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Strategy version not found"
        )
    
    await audit_service.log(
        db,
        action="strategy_rollout_changed",
        user_id=current_user.id,
        category="admin",
        metadata={
            "version_id": version_id,
            "rollout_percentage": request.percentage
        }
    )
    
    return {
        "message": f"Rollout set to {request.percentage}%",
        "version_id": version_id,
        "percentage": request.percentage
    }


@router.post("/strategy-versions/{version_id}/set-active")
async def set_active_strategy(
    version_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    _: None = Depends(require_admin)
):
    """Set a strategy version as the primary active version (100% rollout)"""
    success = await strategy_version_service.set_active_version(version_id)
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Strategy version not found"
        )
    
    await audit_service.log(
        db,
        action="strategy_set_active",
        user_id=current_user.id,
        category="admin",
        metadata={"version_id": version_id}
    )
    
    return {"message": "Strategy version set as active", "version_id": version_id}


@router.get("/strategy-ab-stats")
async def get_ab_testing_stats(
    current_user: User = Depends(get_current_user),
    _: None = Depends(require_admin)
):
    """Get A/B testing statistics"""
    return await strategy_version_service.get_ab_test_stats()


@router.delete("/strategy-versions/{version_id}")
async def delete_strategy_version(
    version_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    _: None = Depends(require_admin)
):
    """Delete a strategy version"""
    success = await strategy_version_service.delete_version(version_id)
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Strategy version not found"
        )
    
    await audit_service.log(
        db,
        action="strategy_version_deleted",
        user_id=current_user.id,
        category="admin",
        metadata={"version_id": version_id}
    )
    
    return {"message": "Strategy version deleted", "version_id": version_id}


# =============================================
# System Monitoring Endpoints
# =============================================

@router.get("/monitoring/status")
async def get_system_status(
    current_user: User = Depends(get_current_user),
    _: None = Depends(require_admin)
):
    """Get system component status"""
    # In a real app, these would check actual services
    return {
        "api": {"status": "healthy", "latency": 45},
        "database": {"status": "healthy", "connections": 25, "maxConnections": 100},
        "redis": {"status": "healthy", "memory": "128MB"},
        "metaapi": {"status": "healthy", "activeConnections": 156},
        "guacamole": {"status": "healthy", "activeSessions": 12}
    }

@router.get("/monitoring/metrics")
async def get_system_metrics(
    current_user: User = Depends(get_current_user),
    _: None = Depends(require_admin)
):
    """Get system resource metrics"""
    return [
        {"name": "CPU Usage", "value": 45, "unit": "%", "trend": -5},
        {"name": "Memory", "value": 62, "unit": "%", "trend": 3},
        {"name": "Disk Space", "value": 38, "unit": "%", "trend": 1},
        {"name": "Network In", "value": 120, "unit": "Mbps", "trend": 10},
        {"name": "Network Out", "value": 85, "unit": "Mbps", "trend": 5},
    ]

@router.get("/monitoring/alerts")
async def get_system_alerts(
    current_user: User = Depends(get_current_user),
    _: None = Depends(require_admin)
):
    """Get active system alerts"""
    return [
        {"id": "1", "level": "warning", "message": "High CPU usage on worker node 3", "createdAt": datetime.utcnow().isoformat()},
        {"id": "2", "level": "info", "message": "Scheduled maintenance in 24 hours", "createdAt": (datetime.utcnow() - timedelta(hours=1)).isoformat()},
    ]

# =============================================
# Infrastructure Management (Sandbox)
# =============================================
from app.models.vm_resource import VmResource

@router.get("/vms")
async def get_all_vms(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    _: None = Depends(require_admin)
):
    """Get all VM resources"""
    # This assumes VmResource has a get_all method or similar, if not we use direct query
    result = await db.execute(select(VmResource))
    vms = result.scalars().all()
    
    return [
        {
            "id": str(vm.id),
            "userId": str(vm.user_id) if vm.user_id else None,
            "userName": "Assigned User", # simplifying for now
            "hostname": vm.host,
            "status": vm.status,
            "mt5Login": "N/A",
            "mt5Server": "N/A",
            "cpuUsage": 0, # Mock metrics
            "memoryUsage": 0,
            "lastHeartbeat": vm.updated_at.isoformat()
        }
        for vm in vms
    ]

@router.get("/sessions")
async def get_active_sessions(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    _: None = Depends(require_admin)
):
    """Get active terminal sessions"""
    # For now returning mock sourced from DB state if possible, or just empty
    return [] 

