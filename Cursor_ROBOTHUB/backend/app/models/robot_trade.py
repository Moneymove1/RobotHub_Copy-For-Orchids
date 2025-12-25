"""
Robot Trades Model
Stores all trades executed by robots
"""
from sqlalchemy import Column, String, DateTime, DECIMAL, ForeignKey, BigInteger
from sqlalchemy.sql import func
from app.core.database import Base
import uuid


class RobotTrade(Base):
    __tablename__ = "robot_trades"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    robot_instance_id = Column(String(36), ForeignKey('robot_instances.id'), nullable=False)
    
    # MT5 ticket number
    ticket = Column(BigInteger, nullable=True)
    
    # Trade details
    symbol = Column(String(50), nullable=False)
    order_type = Column(String(50), nullable=False)  # BUY, SELL
    volume = Column(DECIMAL(10, 2), nullable=False)
    
    # Prices
    open_price = Column(DECIMAL(15, 5), nullable=False)
    close_price = Column(DECIMAL(15, 5), nullable=True)
    stop_loss = Column(DECIMAL(15, 5), nullable=True)
    take_profit = Column(DECIMAL(15, 5), nullable=True)
    
    # Financials
    profit = Column(DECIMAL(15, 2), nullable=True)
    commission = Column(DECIMAL(15, 2), nullable=True)
    swap = Column(DECIMAL(15, 2), nullable=True)
    
    # Timestamps
    open_time = Column(DateTime(timezone=True), nullable=False)
    close_time = Column(DateTime(timezone=True), nullable=True)
    
    # Status
    status = Column(String(50), default="open")  # open, closed, cancelled
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    def to_dict(self):
        return {
            "id": self.id,
            "robot_instance_id": self.robot_instance_id,
            "ticket": self.ticket,
            "symbol": self.symbol,
            "order_type": self.order_type,
            "volume": float(self.volume) if self.volume else None,
            "open_price": float(self.open_price) if self.open_price else None,
            "close_price": float(self.close_price) if self.close_price else None,
            "stop_loss": float(self.stop_loss) if self.stop_loss else None,
            "take_profit": float(self.take_profit) if self.take_profit else None,
            "profit": float(self.profit) if self.profit else None,
            "commission": float(self.commission) if self.commission else None,
            "swap": float(self.swap) if self.swap else None,
            "open_time": self.open_time.isoformat() if self.open_time else None,
            "close_time": self.close_time.isoformat() if self.close_time else None,
            "status": self.status,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
