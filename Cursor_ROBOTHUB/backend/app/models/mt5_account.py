"""
MT5 Accounts Model
Stores encrypted MT5 account credentials
Supports both MetaTrader 4 and MetaTrader 5
"""
from sqlalchemy import Column, String, DateTime, Text, DECIMAL, ForeignKey, Integer, Enum
from sqlalchemy.sql import func
from app.core.database import Base
import uuid
import enum


class PlatformType(str, enum.Enum):
    """Trading platform type"""
    MT4 = "mt4"
    MT5 = "mt5"


class AccountStatus(str, enum.Enum):
    """Account connection status"""
    PENDING = "pending"
    CONNECTED = "connected"
    FAILED = "failed"
    DISCONNECTED = "disconnected"


class MT5Account(Base):
    __tablename__ = "mt5_accounts"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(36), ForeignKey('users.id'), nullable=False)
    
    # Broker info
    broker_name = Column(String(255), nullable=False)
    server = Column(String(255), nullable=False)
    
    # Platform type - MT4 or MT5
    platform_type = Column(String(10), default="mt5")  # mt4 or mt5
    
    # Credentials (encrypted)
    login = Column(String(255), nullable=False)
    password_encrypted = Column(Text, nullable=False)
    
    # Account type (standard, prime, ecn, cent, islamic, demo)
    account_type = Column(String(50), default="standard")
    
    # MetaAPI integration
    metaapi_account_id = Column(String(255), nullable=True)
    
    # PyTrader bridge settings
    pytrader_port = Column(Integer, nullable=True)  # Port for PyTrader EA connection
    
    # Status
    status = Column(String(50), default="pending")  # pending, connected, failed, disconnected
    
    # Account balance (cached)
    balance = Column(DECIMAL(15, 2), nullable=True)
    equity = Column(DECIMAL(15, 2), nullable=True)
    currency = Column(String(10), default="USD")
    leverage = Column(Integer, default=100)
    
    # VM assignment for Guacamole
    vm_id = Column(String(255), nullable=True)
    vm_hostname = Column(String(255), nullable=True)
    
    # Sync timestamp
    last_sync = Column(DateTime(timezone=True), nullable=True)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    def to_dict(self, include_sensitive=False):
        data = {
            "id": self.id,
            "user_id": self.user_id,
            "broker_name": self.broker_name,
            "server": self.server,
            "login": self.login,
            "platform_type": self.platform_type,
            "account_type": self.account_type,
            "status": self.status,
            "balance": float(self.balance) if self.balance else None,
            "equity": float(self.equity) if self.equity else None,
            "currency": self.currency,
            "leverage": self.leverage,
            "last_sync": self.last_sync.isoformat() if self.last_sync else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
        
        if include_sensitive:
            data["metaapi_account_id"] = self.metaapi_account_id
            data["vm_id"] = self.vm_id
            data["vm_hostname"] = self.vm_hostname
        
        return data
