"""
MetaAPI Service
MT5/MT4 Cloud Integration
"""
import logging
from typing import Optional, Dict, Any, List
import httpx
from app.core.config import settings

logger = logging.getLogger(__name__)


class MetaAPIService:
    """MetaAPI Cloud service for MT5/MT4 integration"""
    
    def __init__(self):
        self.token = settings.METAAPI_TOKEN
        self.base_url = "https://mt-client-api-v1.agiliumtrade.agiliumtrade.ai"
        self.headers = {"auth-token": self.token} if self.token else {}

    async def _get_client(self):
        return httpx.AsyncClient(headers=self.headers, base_url=self.base_url, timeout=30.0)

    async def create_account(
        self,
        name: str,
        login: str,
        password: str,
        server: str,
        platform: str = "mt5"
    ) -> Dict[str, Any]:
        """Create MetaAPI account"""
        if not self.token:
            logger.warning("No METAAPI_TOKEN - Falling back to mock account creation")
            return {"accountId": f"mock_{login}", "state": "DEPLOYED"}
        
        try:
            async with await self._get_client() as client:
                response = await client.post(
                    "/accounts",
                    json={
                        "name": name,
                        "login": login,
                        "password": password,
                        "server": server,
                        "platform": platform,
                        "magic": 123456,
                    }
                )
                response.raise_for_status()
                return response.json()
        except Exception as e:
            logger.error(f"Failed to create MetaAPI account: {e}")
            raise

    async def get_account_info(self, account_id: str) -> Dict[str, Any]:
        """Get account information"""
        if not self.token or account_id.startswith("mock_"):
            return {
                "balance": 10000.00,
                "equity": 10250.00,
                "margin": 500.00,
                "freeMargin": 9750.00,
                "leverage": 100,
                "currency": "USD",
            }
        
        try:
            async with await self._get_client() as client:
                response = await client.get(f"/accounts/{account_id}/account-information")
                response.raise_for_status()
                return response.json()
        except Exception as e:
            logger.error(f"Failed to get account info: {e}")
            raise

    async def get_positions(self, account_id: str) -> List[Dict[str, Any]]:
        """Get open positions"""
        if not self.token or account_id.startswith("mock_"):
            return [
                {
                    "id": "position_1",
                    "symbol": "EURUSD",
                    "type": "buy",
                    "volume": 0.1,
                    "openPrice": 1.0850,
                    "currentPrice": 1.0875,
                    "profit": 25.00,
                    "stopLoss": 1.0800,
                    "takeProfit": 1.0950,
                }
            ]
        
        try:
            async with await self._get_client() as client:
                response = await client.get(f"/accounts/{account_id}/positions")
                response.raise_for_status()
                return response.json()
        except Exception as e:
            logger.error(f"Failed to get positions: {e}")
            return []

    async def close_position(
        self,
        account_id: str,
        position_id: str,
        volume: Optional[float] = None
    ) -> Dict[str, Any]:
        """Close position"""
        if not self.token or account_id.startswith("mock_"):
            return {"positionId": position_id, "closePrice": 1.0875, "profit": 25.00}
        
        try:
            async with await self._get_client() as client:
                response = await client.post(
                    f"/accounts/{account_id}/trade",
                    json={
                        "actionType": "POSITION_CLOSE",
                        "positionId": position_id,
                        "volume": volume
                    }
                )
                response.raise_for_status()
                return response.json()
        except Exception as e:
            logger.error(f"Failed to close position: {e}")
            raise

    async def place_order(
        self,
        account_id: str,
        symbol: str,
        order_type: str,
        volume: float,
        stop_loss: Optional[float] = None,
        take_profit: Optional[float] = None,
    ) -> Dict[str, Any]:
        """Place trading order"""
        if not self.token or account_id.startswith("mock_"):
            return {"positionId": f"mock_pos_{symbol}", "orderId": f"mock_ord_{symbol}", "openPrice": 1.0850}
        
        try:
            async with await self._get_client() as client:
                response = await client.post(
                    f"/accounts/{account_id}/trade",
                    json={
                        "actionType": "ORDER_TYPE_BUY" if order_type.upper() == "BUY" else "ORDER_TYPE_SELL",
                        "symbol": symbol,
                        "volume": volume,
                        "stopLoss": stop_loss,
                        "takeProfit": take_profit
                    }
                )
                response.raise_for_status()
                return response.json()
        except Exception as e:
            logger.error(f"Failed to place order: {e}")
            raise

    async def delete_account(self, account_id: str) -> bool:
        """Delete MetaAPI account"""
        if not self.token or account_id.startswith("mock_"):
            return True
        
        try:
            async with await self._get_client() as client:
                response = await client.delete(f"/accounts/{account_id}")
                response.raise_for_status()
                return True
        except Exception as e:
            logger.error(f"Failed to delete account: {e}")
            raise


metaapi_service = MetaAPIService()

