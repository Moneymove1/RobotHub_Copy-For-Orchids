"""
Trading Accounts Endpoints
MT5/MT4 Account Management
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

from app.core.database import get_db
from app.core.security import encryption_service
from app.api.deps import get_current_user
from app.models.user import User
from app.models.trading_account import TradingAccount
from app.services.metaapi_service import metaapi_service
from app.services.audit_service import audit_service

router = APIRouter()


# Schemas
class ConnectAccountRequest(BaseModel):
    broker: str
    login: str
    password: str
    server: str
    name: Optional[str] = None


class TradingAccountResponse(BaseModel):
    id: str
    broker: str
    login: str
    server: str
    name: str
    type: str
    balance: float
    equity: float
    margin: float
    freeMargin: float
    currency: str
    leverage: int
    status: str
    lastSync: datetime
    isDefault: bool


class AccountInfoResponse(BaseModel):
    balance: float
    equity: float
    margin: float
    freeMargin: float
    leverage: int
    currency: str


# Endpoints
@router.get("/accounts", response_model=List[TradingAccountResponse])
async def get_trading_accounts(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get all connected trading accounts"""
    accounts = await TradingAccount.get_by_user(db, current_user.id)
    
    results = []
    for acc in accounts:
        # Get live data from MetaAPI if connected
        account_info = None
        if acc.status == "connected" and acc.metaapi_account_id:
            try:
                account_info = await metaapi_service.get_account_info(acc.metaapi_account_id)
            except Exception:
                pass
        
        results.append(TradingAccountResponse(
            id=str(acc.id),
            broker=acc.broker,
            login=acc.login,
            server=acc.server,
            name=acc.name or f"{acc.broker} - {acc.login}",
            type=acc.account_type,
            balance=account_info.get("balance", acc.cached_balance) if account_info else acc.cached_balance,
            equity=account_info.get("equity", acc.cached_equity) if account_info else acc.cached_equity,
            margin=account_info.get("margin", 0) if account_info else 0,
            freeMargin=account_info.get("freeMargin", 0) if account_info else 0,
            currency=acc.currency,
            leverage=acc.leverage,
            status=acc.status,
            lastSync=acc.last_sync_at or acc.created_at,
            isDefault=acc.is_default,
        ))
    
    return results


@router.post("/accounts", response_model=TradingAccountResponse)
async def connect_trading_account(
    request: ConnectAccountRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Connect a new trading account"""
    # Check if account already connected
    existing = await TradingAccount.get_by_login(db, current_user.id, request.login, request.server)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Account already connected"
        )
    
    # Encrypt credentials
    encrypted_password = encryption_service.encrypt(request.password)
    
    # Create MetaAPI account
    try:
        metaapi_result = await metaapi_service.create_account(
            name=f"RTH_{current_user.id}_{request.login}",
            login=request.login,
            password=request.password,
            server=request.server,
            platform="mt5"
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to connect account: {str(e)}"
        )
    
    # Get account info
    account_info = await metaapi_service.get_account_info(metaapi_result["accountId"])
    
    # Save to database
    is_first_account = len(await TradingAccount.get_by_user(db, current_user.id)) == 0
    
    trading_account = TradingAccount(
        user_id=current_user.id,
        broker=request.broker,
        login=request.login,
        encrypted_password=encrypted_password,
        server=request.server,
        name=request.name or f"{request.broker} - {request.login}",
        account_type="demo" if "demo" in request.server.lower() else "real",
        metaapi_account_id=metaapi_result["accountId"],
        currency=account_info.get("currency", "USD"),
        leverage=account_info.get("leverage", 100),
        cached_balance=account_info.get("balance", 0),
        cached_equity=account_info.get("equity", 0),
        status="connected",
        is_default=is_first_account,
        last_sync_at=datetime.utcnow(),
    )
    db.add(trading_account)
    await db.commit()
    await db.refresh(trading_account)
    
    # Audit log
    await audit_service.log(
        db,
        action="trading_account_connected",
        user_id=current_user.id,
        category="user",
        metadata={"broker": request.broker, "login": request.login}
    )
    
    return TradingAccountResponse(
        id=str(trading_account.id),
        broker=trading_account.broker,
        login=trading_account.login,
        server=trading_account.server,
        name=trading_account.name,
        type=trading_account.account_type,
        balance=trading_account.cached_balance,
        equity=trading_account.cached_equity,
        margin=0,
        freeMargin=trading_account.cached_equity,
        currency=trading_account.currency,
        leverage=trading_account.leverage,
        status=trading_account.status,
        lastSync=trading_account.last_sync_at,
        isDefault=trading_account.is_default,
    )


@router.post("/accounts/{account_id}/test")
async def test_connection(
    account_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Test trading account connection"""
    account = await TradingAccount.get_by_id(db, account_id)
    if not account or account.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Account not found"
        )
    
    try:
        # Test connection via MetaAPI
        account_info = await metaapi_service.get_account_info(account.metaapi_account_id)
        
        # Update cached values
        account.cached_balance = account_info.get("balance", account.cached_balance)
        account.cached_equity = account_info.get("equity", account.cached_equity)
        account.status = "connected"
        account.last_sync_at = datetime.utcnow()
        await db.commit()
        
        return {
            "success": True,
            "message": "Connection successful",
            "accountInfo": account_info
        }
    except Exception as e:
        account.status = "error"
        await db.commit()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Connection failed: {str(e)}"
        )


@router.delete("/accounts/{account_id}")
async def disconnect_trading_account(
    account_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Disconnect trading account"""
    account = await TradingAccount.get_by_id(db, account_id)
    if not account or account.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Account not found"
        )
    
    # Remove from MetaAPI
    if account.metaapi_account_id:
        try:
            await metaapi_service.delete_account(account.metaapi_account_id)
        except Exception:
            pass  # Continue even if MetaAPI deletion fails
    
    # Delete from database
    await db.delete(account)
    await db.commit()
    
    # Audit log
    await audit_service.log(
        db,
        action="trading_account_disconnected",
        user_id=current_user.id,
        category="user",
        metadata={"broker": account.broker, "login": account.login}
    )
    
    return {"message": "Account disconnected"}


@router.put("/accounts/{account_id}/default")
async def set_default_account(
    account_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Set account as default"""
    account = await TradingAccount.get_by_id(db, account_id)
    if not account or account.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Account not found"
        )
    
    # Unset current default
    all_accounts = await TradingAccount.get_by_user(db, current_user.id)
    for acc in all_accounts:
        acc.is_default = False
    
    # Set new default
    account.is_default = True
    await db.commit()
    
    return {"message": "Default account updated"}

