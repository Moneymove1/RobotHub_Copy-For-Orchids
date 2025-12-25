"""
Economic Calendar Service
Fetches forex news and economic events from FCS API
Adapted from Auto-GPT-MetaTrader-Plugin for RobotTraderHub
"""

import os
import httpx
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
from enum import Enum
from pydantic import BaseModel


class EventImportance(str, Enum):
    LOW = "0"
    MEDIUM = "1"
    HIGH = "2"


class EconomicEvent(BaseModel):
    id: Optional[str] = None
    title: str
    country: str
    date: str
    time: Optional[str] = None
    importance: str
    actual: Optional[str] = None
    forecast: Optional[str] = None
    previous: Optional[str] = None
    currency: Optional[str] = None
    
    @property
    def is_high_impact(self) -> bool:
        return self.importance == "2"
    
    @property
    def is_medium_impact(self) -> bool:
        return self.importance == "1"


class EconomicCalendarService:
    """
    Service for fetching economic calendar data from FCS API
    """
    
    BASE_URL = "https://fcsapi.com/api-v3/forex"
    
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.getenv("FCS_API_KEY")
        if not self.api_key:
            raise ValueError("FCS_API_KEY is required")
    
    async def get_economic_calendar(
        self,
        country: Optional[str] = None,
        from_date: Optional[str] = None,
        to_date: Optional[str] = None
    ) -> List[EconomicEvent]:
        """
        Fetch economic calendar events
        
        Args:
            country: Filter by country code (e.g., "US", "EU", "GB")
            from_date: Start date (YYYY-MM-DD)
            to_date: End date (YYYY-MM-DD)
        """
        url = f"{self.BASE_URL}/economy_cal"
        params = {"access_key": self.api_key}
        
        if country:
            params["country"] = country
        if from_date:
            params["from"] = from_date
        if to_date:
            params["to"] = to_date
        
        async with httpx.AsyncClient() as client:
            try:
                response = await client.get(url, params=params, timeout=30)
                response.raise_for_status()
                data = response.json()
                
                if "response" not in data:
                    return []
                
                events = []
                for item in data["response"]:
                    events.append(EconomicEvent(
                        id=item.get("id"),
                        title=item.get("title", ""),
                        country=item.get("country", ""),
                        date=item.get("date", ""),
                        time=item.get("time"),
                        importance=item.get("importance", "0"),
                        actual=item.get("actual"),
                        forecast=item.get("forecast"),
                        previous=item.get("previous"),
                        currency=item.get("currency")
                    ))
                
                return events
            
            except httpx.HTTPError as e:
                print(f"Error fetching economic calendar: {e}")
                return []
    
    async def get_high_impact_events(
        self,
        from_date: Optional[str] = None,
        to_date: Optional[str] = None
    ) -> List[EconomicEvent]:
        """Get only high impact (red folder) news events"""
        events = await self.get_economic_calendar(from_date=from_date, to_date=to_date)
        return [e for e in events if e.is_high_impact]
    
    async def get_today_events(self) -> List[EconomicEvent]:
        """Get economic events for today"""
        today = datetime.now().strftime("%Y-%m-%d")
        return await self.get_economic_calendar(from_date=today, to_date=today)
    
    async def get_upcoming_events(
        self,
        hours_ahead: int = 24
    ) -> List[EconomicEvent]:
        """Get upcoming events within specified hours"""
        now = datetime.now()
        end_time = now + timedelta(hours=hours_ahead)
        
        from_date = now.strftime("%Y-%m-%d")
        to_date = end_time.strftime("%Y-%m-%d")
        
        events = await self.get_economic_calendar(from_date=from_date, to_date=to_date)
        
        # Filter by time if possible
        upcoming = []
        for event in events:
            if event.time:
                try:
                    event_datetime = datetime.strptime(
                        f"{event.date} {event.time}",
                        "%Y-%m-%d %H:%M"
                    )
                    if now <= event_datetime <= end_time:
                        upcoming.append(event)
                except ValueError:
                    upcoming.append(event)
            else:
                upcoming.append(event)
        
        return upcoming
    
    async def get_forex_prices(
        self,
        symbols: List[str]
    ) -> Dict[str, Dict[str, float]]:
        """
        Get current forex prices
        
        Args:
            symbols: List of forex pairs (e.g., ["EUR/USD", "GBP/USD"])
        """
        url = f"{self.BASE_URL}/latest"
        params = {
            "access_key": self.api_key,
            "symbol": ",".join(symbols)
        }
        
        async with httpx.AsyncClient() as client:
            try:
                response = await client.get(url, params=params, timeout=30)
                response.raise_for_status()
                data = response.json()
                
                prices = {}
                if "response" in data:
                    for item in data["response"]:
                        symbol = item.get("s", "")
                        prices[symbol] = {
                            "bid": float(item.get("b", 0)),
                            "ask": float(item.get("a", 0)),
                            "high": float(item.get("h", 0)),
                            "low": float(item.get("l", 0)),
                            "change": float(item.get("ch", 0)),
                            "change_percent": float(item.get("cp", 0))
                        }
                
                return prices
            
            except httpx.HTTPError as e:
                print(f"Error fetching forex prices: {e}")
                return {}
    
    async def get_currency_base_prices(
        self,
        base_currency: str = "USD"
    ) -> Dict[str, float]:
        """Get all currency pair prices for a base currency"""
        major_pairs = [
            f"{base_currency}/EUR", f"{base_currency}/GBP",
            f"{base_currency}/JPY", f"{base_currency}/CHF",
            f"{base_currency}/CAD", f"{base_currency}/AUD",
            f"{base_currency}/NZD"
        ]
        
        # Also try reverse pairs
        reverse_pairs = [
            f"EUR/{base_currency}", f"GBP/{base_currency}",
            f"JPY/{base_currency}", f"CHF/{base_currency}",
            f"CAD/{base_currency}", f"AUD/{base_currency}",
            f"NZD/{base_currency}"
        ]
        
        all_pairs = major_pairs + reverse_pairs
        return await self.get_forex_prices(all_pairs)


class NewsAlertService:
    """
    Service for managing news alerts and notifications
    """
    
    def __init__(self, calendar_service: EconomicCalendarService):
        self.calendar = calendar_service
        self.alert_subscriptions: Dict[str, List[str]] = {}  # user_id -> currencies
    
    def subscribe_to_currency(self, user_id: str, currency: str) -> None:
        """Subscribe user to news alerts for a currency"""
        if user_id not in self.alert_subscriptions:
            self.alert_subscriptions[user_id] = []
        
        if currency not in self.alert_subscriptions[user_id]:
            self.alert_subscriptions[user_id].append(currency)
    
    def unsubscribe_from_currency(self, user_id: str, currency: str) -> None:
        """Unsubscribe user from news alerts for a currency"""
        if user_id in self.alert_subscriptions:
            if currency in self.alert_subscriptions[user_id]:
                self.alert_subscriptions[user_id].remove(currency)
    
    def get_user_subscriptions(self, user_id: str) -> List[str]:
        """Get currencies a user is subscribed to"""
        return self.alert_subscriptions.get(user_id, [])
    
    async def get_user_relevant_events(
        self,
        user_id: str,
        hours_ahead: int = 24
    ) -> List[EconomicEvent]:
        """Get upcoming events relevant to user's subscribed currencies"""
        subscriptions = self.get_user_subscriptions(user_id)
        
        if not subscriptions:
            return []
        
        events = await self.calendar.get_upcoming_events(hours_ahead)
        
        # Filter by subscribed currencies
        relevant = []
        for event in events:
            event_currency = event.currency or ""
            event_country = event.country or ""
            
            # Match by currency code or country
            for sub in subscriptions:
                sub_upper = sub.upper()
                if (
                    sub_upper in event_currency.upper() or
                    sub_upper in event_country.upper()
                ):
                    relevant.append(event)
                    break
        
        return relevant
    
    async def check_high_impact_alerts(
        self,
        user_id: str,
        minutes_before: int = 30
    ) -> List[EconomicEvent]:
        """Check for high impact events happening soon for user's currencies"""
        events = await self.get_user_relevant_events(user_id, hours_ahead=1)
        
        now = datetime.now()
        alert_window = now + timedelta(minutes=minutes_before)
        
        alerts = []
        for event in events:
            if not event.is_high_impact:
                continue
            
            if event.time:
                try:
                    event_datetime = datetime.strptime(
                        f"{event.date} {event.time}",
                        "%Y-%m-%d %H:%M"
                    )
                    if now <= event_datetime <= alert_window:
                        alerts.append(event)
                except ValueError:
                    pass
        
        return alerts

