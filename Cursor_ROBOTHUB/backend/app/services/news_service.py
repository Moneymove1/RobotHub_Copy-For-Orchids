"""
Economic News Service
Fetches and caches economic calendar events for the Strategy Engine
"""
import logging
import asyncio
from typing import List, Dict, Optional
from datetime import datetime, timedelta
import aiohttp

from app.core.config import settings
from app.services.strategy_engine.filters import market_filters

logger = logging.getLogger(__name__)

class NewsService:
    """
    Manages economic news data
    """
    
    def __init__(self):
        self._cache_expiry = None
        self._cached_events = []
        # In a real app, you might use an API like ForexFactory, FXStreet, or a paid provider
        self._api_url = "https://nfs.fareconomy.media/ff_calendar_thisweek.json" # Example source
        
    async def start_updater(self):
        """Start background task to update news"""
        logger.info("Starting News Service updater...")
        while True:
            try:
                await self.refresh_news()
                # Update every 6 hours
                await asyncio.sleep(6 * 3600)
            except Exception as e:
                logger.error(f"News update failed: {e}")
                await asyncio.sleep(300) # Retry in 5 min
                
    async def refresh_news(self):
        """Fetch fresh news and update market filters"""
        events = await self._fetch_news()
        
        if events:
            # Push to the singleton market_filters instance used by engines
            market_filters.update_news_calendar(events)
            logger.info(f"Pushed {len(events)} news events to MarketFilter")
        
    async def _fetch_news(self) -> List[Dict]:
        """
        Fetch news from external source (Mock for now to avoid external dependencies failure)
        """
        # Return mock high-impact news for testing logic
        # In production, replace this with actual API call
        now = datetime.utcnow()
        
        mock_events = [
            {
                "title": "Non-Farm Employment Change",
                "country": "USD",
                "currency": "USD",
                "date": (now + timedelta(hours=2)).isoformat(),
                "impact": "High",
                "forecast": "180K",
                "previous": "175K",
                "time": now + timedelta(hours=2) # Datetime object for filter comparison
            },
            {
                "title": "ECB Press Conference",
                "country": "EUR",
                "currency": "EUR",
                "date": (now + timedelta(days=1)).isoformat(),
                "impact": "High",
                "forecast": "",
                "previous": "",
                "time": now + timedelta(days=1)
            }
        ]
        
        return mock_events

# Singleton
news_service = NewsService()
