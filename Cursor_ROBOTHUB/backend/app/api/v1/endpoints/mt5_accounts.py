"""
MT5 Account Endpoints
User endpoints for managing MT5 accounts
"""
from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from typing import List, Optional
import logging

from app.core.database import get_db
from app.core.auth import get_current_user
from app.models.user import User
from app.models.mt5_account import MT5Account
from app.services.encryption_service import encrypt_password, decrypt_password
from app.services.metaapi_service import metaapi_service


router = APIRouter()
logger = logging.getLogger(__name__)


# Request/Response Models
class MT5AccountCreate(BaseModel):
    broker_name: str
    login: str
    password: str
    server: str
    account_type: str = "demo"  # demo or live


class MT5AccountResponse(BaseModel):
    id: str
    broker_name: str
    login: str
    server: str
    account_type: str
    status: str
    balance: Optional[float] = None
    equity: Optional[float] = None
    last_sync: Optional[str] = None


class MT5AccountTestRequest(BaseModel):
    login: str
    password: str
    server: str
    platform: str = "mt5"  # mt4 or mt5


class MT5AccountCreateWithPlatform(BaseModel):
    broker_name: str
    login: str
    password: str
    server: str
    account_type: str = "demo"
    platform_type: str = "mt5"  # mt4 or mt5


@router.post("/connect", response_model=MT5AccountResponse, status_code=status.HTTP_201_CREATED)
async def connect_mt5_account(
    account_data: MT5AccountCreate,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Connect a new MT5 account
    
    This will:
    1. Encrypt the password
    2. Create MetaAPI account
    3. Store in database
    4. Return account info
    """
    

    try:
        # Encrypt password
        encrypted_password = encrypt_password(account_data.password)
        
        # Create MetaAPI account
        # metaapi_service is a singleton
        metaapi_account_id = await metaapi.create_account(
            name=f"{current_user.email}_{account_data.login}",
            login=account_data.login,
            password=account_data.password,
            server=account_data.server
        )
        
        if not metaapi_account_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to create MetaAPI account"
            )
        
        # Create database record
        mt5_account = MT5Account(
            user_id=current_user.id,
            broker_name=account_data.broker_name,
            login=account_data.login,
            password_encrypted=encrypted_password,
            server=account_data.server,
            account_type=account_data.account_type,
            metaapi_account_id=metaapi_account_id,
            status="connected"
        )
        
        db.add(mt5_account)
        await db.commit()
        await db.refresh(mt5_account)
        
        # Trigger VM provisioning in background
        from app.services.vm_provisioner import vm_provisioner
        background_tasks.add_task(
            vm_provisioner.provision_vm,
            user_id=str(current_user.id),
            trading_account_id=str(mt5_account.id),
            mt5_credentials={
                "login": account_data.login,
                "password": account_data.password,
                "server": account_data.server
            }
        )
        
        logger.info(f"✅ MT5 account connected for user {current_user.id}")
        
        return mt5_account.to_dict()
        
    except Exception as e:
        logger.error(f"Failed to connect MT5 account: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.get("", response_model=List[MT5AccountResponse])
async def get_mt5_accounts(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get all MT5 accounts for current user"""
    
    result = await db.execute(
        select(MT5Account).where(MT5Account.user_id == current_user.id)
    )
    accounts = result.scalars().all()
    
    return [acc.to_dict() for acc in accounts]


@router.get("/{account_id}", response_model=MT5AccountResponse)
async def get_mt5_account(
    account_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get specific MT5 account"""
    
    result = await db.execute(
        select(MT5Account).where(
            MT5Account.id == account_id,
            MT5Account.user_id == current_user.id
        )
    )
    account = result.scalar_one_or_none()
    
    if not account:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="MT5 account not found"
        )
    
    return account.to_dict()


@router.post("/{account_id}/test")
async def test_mt5_account(
    account_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Test MT5 account connection"""
    
    # Get account
    result = await db.execute(
        select(MT5Account).where(
            MT5Account.id == account_id,
            MT5Account.user_id == current_user.id
        )
    )
    account = result.scalar_one_or_none()
    
    if not account:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="MT5 account not found"
        )
    
    # Test connection via MetaAPI
    # metaapi_service is a singleton
    
    try:
        connection = await metaapi.connect_account(account.metaapi_account_id)
        
        if not connection:
            account.status = "failed"
            await db.commit()
            return {
                "success": False,
                "message": "Failed to connect to MT5"
            }
        
        # Get account info
        account_info = await metaapi.get_account_info(connection)
        
        if account_info:
            # Update cached balance
            account.balance = account_info.get('balance')
            account.equity = account_info.get('equity')
            account.status = "connected"
            await db.commit()
            
            return {
                "success": True,
                "message": "Connection successful",
                "account_info": account_info
            }
        else:
            account.status = "failed"
            await db.commit()
            return {
                "success": False,
                "message": "Failed to retrieve account info"
            }
            
    except Exception as e:
        logger.error(f"Test connection failed: {e}")
        account.status = "failed"
        await db.commit()
        
        return {
            "success": False,
            "message": str(e)
        }


@router.post("/{account_id}/sync")
async def sync_mt5_account(
    account_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Sync MT5 account balance and positions"""
    
    result = await db.execute(
        select(MT5Account).where(
            MT5Account.id == account_id,
            MT5Account.user_id == current_user.id
        )
    )
    account = result.scalar_one_or_none()
    
    if not account:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="MT5 account not found"
        )
    
    # metaapi_service is a singleton
    
    try:
        connection = await metaapi.connect_account(account.metaapi_account_id)
        
        if not connection:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to connect to MT5"
            )
        
        # Get account info
        account_info = await metaapi.get_account_info(connection)
        
        if account_info:
            account.balance = account_info.get('balance')
            account.equity = account_info.get('equity')
            account.last_sync = func.now()
            await db.commit()
        
        # Get positions
        positions = await metaapi.get_positions(connection)
        
        return {
            "success": True,
            "account_info": account_info,
            "positions": positions
        }
        
    except Exception as e:
        logger.error(f"Sync failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.delete("/{account_id}")
async def delete_mt5_account(
    account_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Delete MT5 account"""
    
    result = await db.execute(
        select(MT5Account).where(
            MT5Account.id == account_id,
            MT5Account.user_id == current_user.id
        )
    )
    account = result.scalar_one_or_none()
    
    if not account:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="MT5 account not found"
        )
    
    # Remove from MetaAPI
    if account.metaapi_account_id:
        # metaapi_service is a singleton
        metaapi_account = await metaapi.get_account(account.metaapi_account_id)
        if metaapi_account:
            await metaapi_account.remove()
    
    # Delete from database
    await db.delete(account)
    await db.commit()
    
    return {"success": True, "message": "MT5 account deleted"}


@router.post("/test-connection")
async def test_connection(
    test_data: MT5AccountTestRequest,
    current_user: User = Depends(get_current_user)
):
    """
    Test MT5 connection without saving
    Useful for onboarding wizard
    """
    
    # metaapi_service is a singleton
    
    result = await metaapi.test_connection(
        login=test_data.login,
        password=test_data.password,
        server=test_data.server
    )
    
    return result
