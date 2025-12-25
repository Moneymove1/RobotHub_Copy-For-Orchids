"""
Shared Validation Utilities
"""
import re
from typing import Optional
from pydantic import BaseModel, validator, EmailStr
from datetime import datetime


class EmailValidation(BaseModel):
    """Email validation"""
    email: EmailStr
    
    @validator('email')
    def validate_email_format(cls, v):
        if not re.match(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$', v):
            raise ValueError('Invalid email format')
        return v.lower()


class PasswordValidation(BaseModel):
    """Password validation"""
    password: str
    
    @validator('password')
    def validate_password_strength(cls, v):
        if len(v) < 8:
            raise ValueError('Password must be at least 8 characters long')
        if not re.search(r'[A-Z]', v):
            raise ValueError('Password must contain at least one uppercase letter')
        if not re.search(r'[a-z]', v):
            raise ValueError('Password must contain at least one lowercase letter')
        if not re.search(r'\d', v):
            raise ValueError('Password must contain at least one digit')
        if not re.search(r'[!@#$%^&*(),.?":{}|<>]', v):
            raise ValueError('Password must contain at least one special character')
        return v


class TradingSymbolValidation:
    """Validation for trading symbols"""
    
    VALID_SYMBOLS = [
        'EURUSD', 'GBPUSD', 'USDJPY', 'USDCHF', 'AUDUSD', 'USDCAD', 'NZDUSD',
        'EURJPY', 'GBPJPY', 'EURGBP', 'AUDJPY', 'EURAUD', 'EURCAD', 'EURNZD',
        'GBPAUD', 'GBPCAD', 'GBPCHF', 'AUDCAD', 'AUDCHF', 'CADCHF', 'NZDCAD',
        'NZDCHF', 'NZDJPY', 'SGDJPY', 'EURCHF', 'AUDNZD', 'GBPNZD'
    ]
    
    @classmethod
    def is_valid(cls, symbol: str) -> bool:
        """Check if trading symbol is valid"""
        return symbol.upper() in cls.VALID_SYMBOLS
    
    @classmethod
    def validate(cls, symbol: str) -> str:
        """Validate and normalize trading symbol"""
        symbol_upper = symbol.upper()
        if not cls.is_valid(symbol_upper):
            raise ValueError(f"Invalid trading symbol: {symbol}")
        return symbol_upper


class PriceValidation:
    """Validation for prices"""
    
    @staticmethod
    def validate_price(price: float, min_price: float = 0.00001, max_price: float = 999999.99) -> float:
        """Validate price value"""
        if price < min_price:
            raise ValueError(f"Price must be at least {min_price}")
        if price > max_price:
            raise ValueError(f"Price must be at most {max_price}")
        return round(price, 5)  # Round to 5 decimal places for forex
    
    @staticmethod
    def validate_volume(volume: float, min_volume: float = 0.01, max_volume: float = 100.0) -> float:
        """Validate volume/lot size"""
        if volume < min_volume:
            raise ValueError(f"Volume must be at least {min_volume}")
        if volume > max_volume:
            raise ValueError(f"Volume must be at most {max_volume}")
        return round(volume, 2)


class DateValidation:
    """Validation for dates"""
    
    @staticmethod
    def validate_date_range(start_date: datetime, end_date: datetime, max_days: int = 365) -> bool:
        """Validate date range"""
        if end_date < start_date:
            raise ValueError("End date must be after start date")
        
        days_diff = (end_date - start_date).days
        if days_diff > max_days:
            raise ValueError(f"Date range cannot exceed {max_days} days")
        
        return True

