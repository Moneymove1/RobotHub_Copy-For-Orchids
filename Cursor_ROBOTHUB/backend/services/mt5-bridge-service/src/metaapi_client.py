"""
MetaAPI Client - Trading Operations via MetaAPI Cloud
Adapted from Auto-GPT-MetaTrader-Plugin for RobotTraderHub
"""

import os
import asyncio
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum
import httpx
from pydantic import BaseModel


class OrderType(str, Enum):
    BUY = "ORDER_TYPE_BUY"
    SELL = "ORDER_TYPE_SELL"
    BUY_LIMIT = "ORDER_TYPE_BUY_LIMIT"
    SELL_LIMIT = "ORDER_TYPE_SELL_LIMIT"
    BUY_STOP = "ORDER_TYPE_BUY_STOP"
    SELL_STOP = "ORDER_TYPE_SELL_STOP"


class Timeframe(str, Enum):
    M1 = "1m"
    M5 = "5m"
    M15 = "15m"
    M30 = "30m"
    H1 = "1h"
    H4 = "4h"
    D1 = "1d"
    W1 = "1w"
    MN = "1mn"


class TradeRequest(BaseModel):
    symbol: str
    order_type: OrderType
    volume: float
    stop_loss: Optional[float] = None
    take_profit: Optional[float] = None
    comment: Optional[str] = "RobotTraderHub"


class ModifyTradeRequest(BaseModel):
    position_id: str
    stop_loss: Optional[float] = None
    take_profit: Optional[float] = None


class Position(BaseModel):
    id: str
    symbol: str
    type: str
    volume: float
    openPrice: float
    currentPrice: Optional[float] = None
    profit: float
    swap: float
    commission: Optional[float] = 0
    stopLoss: Optional[float] = None
    takeProfit: Optional[float] = None
    openTime: str
    magic: Optional[int] = 0
    comment: Optional[str] = ""


class AccountInfo(BaseModel):
    balance: float
    equity: float
    margin: float
    freeMargin: float
    leverage: int
    currency: str
    server: Optional[str] = None
    broker: Optional[str] = None


class Candlestick(BaseModel):
    time: str
    open: float
    high: float
    low: float
    close: float
    tickVolume: int
    spread: Optional[int] = None


class MetaAPIClient:
    """
    Client for MetaAPI Cloud service
    Provides trading operations for MT4/MT5 accounts
    """
    
    TIMEFRAME_MAP = {
        "1 minute": "1m", "1 min": "1m", "1min": "1m", "M1": "1m",
        "5 minutes": "5m", "5 min": "5m", "5min": "5m", "M5": "5m",
        "15 minutes": "15m", "15 min": "15m", "15min": "15m", "M15": "15m",
        "30 minutes": "30m", "30 min": "30m", "30min": "30m", "M30": "30m",
        "1 hour": "1h", "1hour": "1h", "1hr": "1h", "H1": "1h",
        "4 hours": "4h", "4hours": "4h", "4 hrs": "4h", "H4": "4h",
        "1 day": "1d", "1day": "1d", "D1": "1d",
        "1 week": "1w", "1week": "1w", "W1": "1w",
        "1 month": "1mn", "1month": "1mn", "MN": "1mn"
    }
    
    def __init__(
        self,
        account_id: Optional[str] = None,
        token: Optional[str] = None,
        region: Optional[str] = None
    ):
        self.account_id = account_id or os.getenv("META_API_ACCOUNT_ID")
        self.token = token or os.getenv("META_API_TOKEN")
        self.region = region or os.getenv("META_API_REGION", "new-york")
        
        if not self.account_id or not self.token:
            raise ValueError("META_API_ACCOUNT_ID and META_API_TOKEN are required")
        
        self.base_url = f"https://mt-client-api-v1.{self.region}.agiliumtrade.ai"
        self.market_data_url = f"https://mt-market-data-client-api-v1.{self.region}.agiliumtrade.ai"
        
        self.headers = {
            "auth-token": self.token,
            "Content-Type": "application/json"
        }
    
    def _normalize_symbol(self, symbol: str) -> str:
        """Normalize symbol format"""
        return symbol.replace("/", "").upper()
    
    def _normalize_timeframe(self, timeframe: str) -> str:
        """Convert various timeframe formats to MetaAPI format"""
        return self.TIMEFRAME_MAP.get(timeframe, timeframe)
    
    async def get_account_information(self) -> AccountInfo:
        """Get account information (balance, equity, margin, etc.)"""
        url = f"{self.base_url}/users/current/accounts/{self.account_id}/account-information"
        
        async with httpx.AsyncClient() as client:
            response = await client.get(url, headers=self.headers, timeout=30)
            response.raise_for_status()
            data = response.json()
            return AccountInfo(**data)
    
    async def get_positions(self) -> List[Position]:
        """Get all open positions"""
        url = f"{self.base_url}/users/current/accounts/{self.account_id}/positions"
        
        async with httpx.AsyncClient() as client:
            response = await client.get(url, headers=self.headers, timeout=30)
            response.raise_for_status()
            data = response.json()
            return [Position(**pos) for pos in data]
    
    async def get_position(self, position_id: str) -> Optional[Position]:
        """Get a specific position by ID"""
        positions = await self.get_positions()
        for pos in positions:
            if pos.id == position_id:
                return pos
        return None
    
    async def place_trade(self, request: TradeRequest) -> Dict[str, Any]:
        """Place a new trade"""
        url = f"{self.base_url}/users/current/accounts/{self.account_id}/trade"
        
        trade_data = {
            "symbol": self._normalize_symbol(request.symbol),
            "actionType": request.order_type.value,
            "volume": float(request.volume),
            "comment": request.comment or "RobotTraderHub"
        }
        
        if request.stop_loss:
            trade_data["stopLoss"] = float(request.stop_loss)
        if request.take_profit:
            trade_data["takeProfit"] = float(request.take_profit)
        
        async with httpx.AsyncClient() as client:
            response = await client.post(
                url, 
                headers=self.headers, 
                json=trade_data,
                timeout=30
            )
            response.raise_for_status()
            return response.json()
    
    async def close_position(self, position_id: str) -> Dict[str, Any]:
        """Close a specific position"""
        url = f"{self.base_url}/users/current/accounts/{self.account_id}/trade"
        
        trade_data = {
            "actionType": "POSITION_CLOSE_ID",
            "positionId": position_id
        }
        
        async with httpx.AsyncClient() as client:
            response = await client.post(
                url,
                headers=self.headers,
                json=trade_data,
                timeout=30
            )
            response.raise_for_status()
            return response.json()
    
    async def close_all_positions(self, symbol: Optional[str] = None) -> List[Dict[str, Any]]:
        """Close all positions, optionally filtered by symbol"""
        positions = await self.get_positions()
        results = []
        
        for position in positions:
            if symbol and self._normalize_symbol(position.symbol) != self._normalize_symbol(symbol):
                continue
            
            try:
                result = await self.close_position(position.id)
                results.append({
                    "symbol": position.symbol,
                    "position_id": position.id,
                    "status": "closed",
                    "result": result
                })
            except Exception as e:
                results.append({
                    "symbol": position.symbol,
                    "position_id": position.id,
                    "status": "failed",
                    "error": str(e)
                })
        
        return results
    
    async def modify_position(self, request: ModifyTradeRequest) -> Dict[str, Any]:
        """Modify stop loss and/or take profit of a position"""
        url = f"{self.base_url}/users/current/accounts/{self.account_id}/trade"
        
        trade_data = {
            "actionType": "POSITION_MODIFY",
            "positionId": request.position_id
        }
        
        if request.stop_loss is not None:
            trade_data["stopLoss"] = float(request.stop_loss)
        if request.take_profit is not None:
            trade_data["takeProfit"] = float(request.take_profit)
        
        async with httpx.AsyncClient() as client:
            response = await client.post(
                url,
                headers=self.headers,
                json=trade_data,
                timeout=30
            )
            response.raise_for_status()
            return response.json()
    
    async def get_candlesticks(
        self,
        symbol: str,
        timeframe: str,
        limit: int = 100
    ) -> List[Candlestick]:
        """Get historical candlestick data"""
        symbol = self._normalize_symbol(symbol)
        timeframe = self._normalize_timeframe(timeframe)
        
        url = (
            f"{self.market_data_url}/users/current/accounts/{self.account_id}"
            f"/historical-market-data/symbols/{symbol}/timeframes/{timeframe}"
            f"/candles?limit={limit}"
        )
        
        async with httpx.AsyncClient() as client:
            response = await client.get(url, headers=self.headers, timeout=30)
            response.raise_for_status()
            data = response.json()
            return [Candlestick(**candle) for candle in data]
    
    async def get_symbol_price(self, symbol: str) -> Dict[str, float]:
        """Get current price for a symbol"""
        url = f"{self.base_url}/users/current/accounts/{self.account_id}/symbols/{self._normalize_symbol(symbol)}/current-price"
        
        async with httpx.AsyncClient() as client:
            response = await client.get(url, headers=self.headers, timeout=30)
            response.raise_for_status()
            return response.json()
    
    async def get_symbols(self) -> List[Dict[str, Any]]:
        """Get list of available symbols"""
        url = f"{self.base_url}/users/current/accounts/{self.account_id}/symbols"
        
        async with httpx.AsyncClient() as client:
            response = await client.get(url, headers=self.headers, timeout=30)
            response.raise_for_status()
            return response.json()
    
    async def get_orders(self) -> List[Dict[str, Any]]:
        """Get pending orders"""
        url = f"{self.base_url}/users/current/accounts/{self.account_id}/orders"
        
        async with httpx.AsyncClient() as client:
            response = await client.get(url, headers=self.headers, timeout=30)
            response.raise_for_status()
            return response.json()
    
    async def cancel_order(self, order_id: str) -> Dict[str, Any]:
        """Cancel a pending order"""
        url = f"{self.base_url}/users/current/accounts/{self.account_id}/trade"
        
        trade_data = {
            "actionType": "ORDER_CANCEL",
            "orderId": order_id
        }
        
        async with httpx.AsyncClient() as client:
            response = await client.post(
                url,
                headers=self.headers,
                json=trade_data,
                timeout=30
            )
            response.raise_for_status()
            return response.json()
    
    async def get_account_history(
        self,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """Get account trading history"""
        url = f"{self.base_url}/users/current/accounts/{self.account_id}/history-deals"
        
        params = {"limit": limit}
        if start_time:
            params["startTime"] = start_time.isoformat()
        if end_time:
            params["endTime"] = end_time.isoformat()
        
        async with httpx.AsyncClient() as client:
            response = await client.get(
                url,
                headers=self.headers,
                params=params,
                timeout=30
            )
            response.raise_for_status()
            return response.json()


class MetaAPIClientPool:
    """
    Pool of MetaAPI clients for multiple user accounts
    """
    
    def __init__(self):
        self._clients: Dict[str, MetaAPIClient] = {}
    
    def get_client(
        self,
        user_id: str,
        account_id: str,
        token: str,
        region: str = "new-york"
    ) -> MetaAPIClient:
        """Get or create a client for a specific user account"""
        key = f"{user_id}:{account_id}"
        
        if key not in self._clients:
            self._clients[key] = MetaAPIClient(
                account_id=account_id,
                token=token,
                region=region
            )
        
        return self._clients[key]
    
    def remove_client(self, user_id: str, account_id: str) -> None:
        """Remove a client from the pool"""
        key = f"{user_id}:{account_id}"
        if key in self._clients:
            del self._clients[key]
    
    def clear(self) -> None:
        """Clear all clients from the pool"""
        self._clients.clear()


# Global client pool instance
client_pool = MetaAPIClientPool()

