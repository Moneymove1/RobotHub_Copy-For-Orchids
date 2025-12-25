"""
Terminal Endpoints - MT5 Cloud Terminal via Guacamole
Manages terminal sessions for embedded MT5 access
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime, timedelta
import logging
import uuid

from app.core.database import get_db
from app.core.auth import get_current_user
from app.models.user import User
from app.models.mt5_account import MT5Account
from app.models.terminal_session import TerminalSession
from app.services.guacamole_service import GuacamoleService
from app.services.audit_service import AuditService

router = APIRouter()
logger = logging.getLogger(__name__)

# Services
guacamole_service = GuacamoleService()
audit_service = AuditService()


# Request/Response Models
class CreateSessionRequest(BaseModel):
    trading_account_id: str
    platform: str = "mt5"  # mt4 or mt5


class SessionResponse(BaseModel):
    id: str
    user_id: str
    trading_account_id: str
    guacamole_token: Optional[str] = None
    connection_url: str
    status: str
    platform: str
    expires_at: Optional[str] = None
    created_at: str


class SessionListResponse(BaseModel):
    sessions: List[SessionResponse]


@router.get("/sessions", response_model=List[SessionResponse])
async def get_sessions(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get all terminal sessions for the current user"""
    try:
        result = await db.execute(
            select(TerminalSession).where(
                and_(
                    TerminalSession.user_id == current_user.id,
                    TerminalSession.status.in_(['active', 'connecting'])
                )
            ).order_by(TerminalSession.created_at.desc())
        )
        sessions = result.scalars().all()
        
        return [
            SessionResponse(
                id=str(session.id),
                user_id=str(session.user_id),
                trading_account_id=str(session.trading_account_id),
                guacamole_token=session.guacamole_token,
                connection_url=session.connection_url or "",
                status=session.status,
                platform=session.platform or "mt5",
                expires_at=session.expires_at.isoformat() if session.expires_at else None,
                created_at=session.created_at.isoformat()
            )
            for session in sessions
        ]
    except Exception as e:
        logger.error(f"Failed to get sessions: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.post("/sessions", response_model=SessionResponse)
async def create_session(
    request: CreateSessionRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Create a new terminal session for the specified trading account"""
    
    # Verify the trading account exists and belongs to the user
    result = await db.execute(
        select(MT5Account).where(
            and_(
                MT5Account.id == request.trading_account_id,
                MT5Account.user_id == current_user.id
            )
        )
    )
    account = result.scalar_one_or_none()
    
    if not account:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Trading account not found or doesn't belong to you"
        )
    
    # Check for existing active session
    existing_result = await db.execute(
        select(TerminalSession).where(
            and_(
                TerminalSession.user_id == current_user.id,
                TerminalSession.trading_account_id == request.trading_account_id,
                TerminalSession.status == 'active'
            )
        )
    )
    existing_session = existing_result.scalar_one_or_none()
    
    if existing_session:
        # Return existing session
        return SessionResponse(
            id=str(existing_session.id),
            user_id=str(existing_session.user_id),
            trading_account_id=str(existing_session.trading_account_id),
            guacamole_token=existing_session.guacamole_token,
            connection_url=existing_session.connection_url or "",
            status=existing_session.status,
            platform=existing_session.platform or "mt5",
            expires_at=existing_session.expires_at.isoformat() if existing_session.expires_at else None,
            created_at=existing_session.created_at.isoformat()
        )
    
    try:
        # Create Guacamole session
        guac_result = await guacamole_service.create_mt_session(
            db=db,
            account_id=str(account.id),
            platform=request.platform,
            user_id=str(current_user.id)
        )
        
        # Calculate expiration
        expires_at = datetime.utcnow() + timedelta(hours=4)
        
        # Create session record
        session = TerminalSession(
            id=str(uuid.uuid4()),
            user_id=str(current_user.id),
            trading_account_id=str(request.trading_account_id),
            guacamole_connection_id=guac_result.get("session_id"),
            guacamole_token=guac_result.get("guacamole_url", ""),
            connection_url=guac_result.get("guacamole_url", ""),
            status="active",
            platform=request.platform,
            expires_at=expires_at,
            vm_id=guac_result.get("vm_info", {}).get("id"),
            vm_hostname=guac_result.get("vm_info", {}).get("host")
        )
        
        db.add(session)
        await db.commit()
        await db.refresh(session)
        
        # Audit log
        await audit_service.log_action(
            db=db,
            user_id=str(current_user.id),
            action="terminal_session_created",
            category="terminal",
            details={
                "session_id": str(session.id),
                "account_id": str(request.trading_account_id),
                "platform": request.platform
            }
        )
        
        logger.info(f"Terminal session created for user {current_user.id}")
        
        return SessionResponse(
            id=str(session.id),
            user_id=str(session.user_id),
            trading_account_id=str(session.trading_account_id),
            guacamole_token=session.guacamole_token,
            connection_url=session.connection_url or guac_result.get("guacamole_url", ""),
            status=session.status,
            platform=session.platform or "mt5",
            expires_at=session.expires_at.isoformat() if session.expires_at else None,
            created_at=session.created_at.isoformat()
        )
        
    except Exception as e:
        logger.error(f"Failed to create terminal session: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create terminal session: {str(e)}"
        )


@router.delete("/sessions/{session_id}")
async def revoke_session(
    session_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Revoke/close a terminal session"""
    
    result = await db.execute(
        select(TerminalSession).where(
            and_(
                TerminalSession.id == session_id,
                TerminalSession.user_id == current_user.id
            )
        )
    )
    session = result.scalar_one_or_none()
    
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Terminal session not found"
        )
    
    try:
        # Revoke Guacamole session
        if session.guacamole_connection_id:
            await guacamole_service.revoke_session(session.guacamole_connection_id)
        
        # Update session status
        session.status = "revoked"
        await db.commit()
        
        # Audit log
        await audit_service.log_action(
            db=db,
            user_id=str(current_user.id),
            action="terminal_session_revoked",
            category="terminal",
            details={"session_id": session_id}
        )
        
        return {"success": True, "message": "Terminal session revoked"}
        
    except Exception as e:
        logger.error(f"Failed to revoke session: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.get("/sessions/{session_id}", response_model=SessionResponse)
async def get_session(
    session_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get a specific terminal session"""
    
    result = await db.execute(
        select(TerminalSession).where(
            and_(
                TerminalSession.id == session_id,
                TerminalSession.user_id == current_user.id
            )
        )
    )
    session = result.scalar_one_or_none()
    
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Terminal session not found"
        )
    
    return SessionResponse(
        id=str(session.id),
        user_id=str(session.user_id),
        trading_account_id=str(session.trading_account_id),
        guacamole_token=session.guacamole_token,
        connection_url=session.connection_url or "",
        status=session.status,
        platform=session.platform or "mt5",
        expires_at=session.expires_at.isoformat() if session.expires_at else None,
        created_at=session.created_at.isoformat()
    )


@router.post("/sessions/{session_id}/refresh")
async def refresh_session(
    session_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Refresh/extend a terminal session"""
    
    result = await db.execute(
        select(TerminalSession).where(
            and_(
                TerminalSession.id == session_id,
                TerminalSession.user_id == current_user.id,
                TerminalSession.status == 'active'
            )
        )
    )
    session = result.scalar_one_or_none()
    
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Active terminal session not found"
        )
    
    # Extend expiration
    session.expires_at = datetime.utcnow() + timedelta(hours=4)
    await db.commit()
    
    return {
        "success": True,
        "message": "Session refreshed",
        "expires_at": session.expires_at.isoformat()
    }


@router.get("/status")
async def get_terminal_status(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get overall terminal status for the user"""
    
    # Count active sessions
    result = await db.execute(
        select(TerminalSession).where(
            and_(
                TerminalSession.user_id == current_user.id,
                TerminalSession.status == 'active'
            )
        )
    )
    sessions = result.scalars().all()
    
    # Get connected accounts
    accounts_result = await db.execute(
        select(MT5Account).where(
            and_(
                MT5Account.user_id == current_user.id,
                MT5Account.status == 'connected'
            )
        )
    )
    accounts = accounts_result.scalars().all()
    
    return {
        "active_sessions": len(sessions),
        "connected_accounts": len(accounts),
        "max_sessions": 3,  # Configurable limit
        "guacamole_available": True,
        "sessions": [
            {
                "id": str(s.id),
                "account_id": str(s.trading_account_id),
                "status": s.status,
                "expires_at": s.expires_at.isoformat() if s.expires_at else None
            }
            for s in sessions
        ]
    }
