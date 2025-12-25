"""
Signal Service - RSI Signal Generation
Generates trading signals based on RSI algorithm
"""
import asyncio
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
import logging

# Note: In production, use TA-Lib for better performance
# import talib

logger = logging.getLogger(__name__)


class SignalService:
    """Service for generating RSI-based trading signals"""
    
    def __init__(self, db_session: AsyncSession, redis_client=None):
        self.db_session = db_session
        self.redis_client = redis_client
        self.signal_cache_ttl = 30  # 30 seconds for recent signals
        self.rsi_period = 14
        self.overbought = 70
        self.oversold = 30
        self.strong_overbought = 80
        self.strong_oversold = 20
    
    async def generate_signal(self, symbol: str, timeframe: str, price_data: pd.DataFrame) -> Optional[Dict]:
        """
        Generate a trading signal based on RSI
        
        Args:
            symbol: Trading symbol (e.g., 'EURUSD')
            timeframe: Timeframe (e.g., '1m', '5m', '1h')
            price_data: DataFrame with 'close' and optionally 'volume' columns
            
        Returns:
            Signal dictionary or None
        """
        try:
            if len(price_data) < self.rsi_period + 1:
                return None
            
            # Calculate RSI
            rsi_values = self.calculate_rsi(price_data['close'])
            if len(rsi_values) == 0:
                return None
            
            current_rsi = rsi_values[-1]
            previous_rsi = rsi_values[-2] if len(rsi_values) > 1 else current_rsi
            current_price = price_data['close'].iloc[-1]
            
            # Determine signal type
            signal_type, confidence = self.analyze_rsi(current_rsi, previous_rsi, price_data)
            
            if signal_type == 'neutral' or confidence < 60:
                return None
            
            # Calculate price levels
            entry_price, take_profit, stop_loss = self.calculate_price_levels(
                signal_type, current_price, price_data
            )
            
            # Create signal
            signal = {
                'symbol': symbol,
                'signal_type': signal_type,
                'timeframe': timeframe,
                'entry_price': float(entry_price),
                'take_profit': float(take_profit),
                'stop_loss': float(stop_loss),
                'confidence_level': confidence,
                'rsi_value': float(current_rsi),
                'rsi_period': self.rsi_period,
                'created_at': datetime.utcnow(),
                'expiration_time': datetime.utcnow() + timedelta(hours=4)
            }
            
            # Save to database
            signal_id = await self.save_signal(signal)
            signal['id'] = signal_id
            
            # Publish signal event to Redis
            if self.redis_client:
                import sys
                from pathlib import Path
                sys.path.insert(0, str(Path(__file__).parent.parent.parent))
                try:
                    from channels import get_signal_channel
                    import json
                    await self.redis_client.publish(
                        get_signal_channel(symbol),
                        json.dumps({
                            'type': 'signal_new',
                            'signal_id': signal_id,
                            'symbol': symbol,
                            'signal_type': signal_type,
                            'confidence_level': confidence,
                        })
                    )
                except Exception as e:
                    logger.warning(f"Failed to publish signal event: {e}")
            
            # Cache recent signals (last 100)
            if self.redis_client:
                try:
                    import json
                    cache_key = f"recent_signals:{symbol}"
                    await self.redis_client.lpush(cache_key, json.dumps(signal, default=str))
                    await self.redis_client.ltrim(cache_key, 0, 99)  # Keep only last 100
                    await self.redis_client.expire(cache_key, 3600)  # 1 hour TTL
                except Exception as e:
                    logger.warning(f"Failed to cache signal: {e}")
            
            return signal
            
        except Exception as e:
            logger.error(f"Error generating signal for {symbol}: {e}")
            return None
    
    def calculate_rsi(self, prices: pd.Series, period: int = None) -> np.ndarray:
        """
        Calculate RSI (Relative Strength Index)
        
        Args:
            prices: Series of closing prices
            period: RSI period (default: self.rsi_period)
            
        Returns:
            Array of RSI values
        """
        period = period or self.rsi_period
        
        try:
            # Calculate price changes
            delta = prices.diff()
            
            # Separate gains and losses
            gain = delta.where(delta > 0, 0)
            loss = -delta.where(delta < 0, 0)
            
            # Calculate average gain and loss
            avg_gain = gain.rolling(window=period, min_periods=period).mean()
            avg_loss = loss.rolling(window=period, min_periods=period).mean()
            
            # Calculate RS and RSI
            rs = avg_gain / avg_loss
            rsi = 100 - (100 / (1 + rs))
            
            return rsi.values
        except Exception as e:
            logger.error(f"RSI calculation error: {e}")
            return np.array([])
    
    def analyze_rsi(self, current_rsi: float, previous_rsi: float, price_data: pd.DataFrame) -> tuple:
        """
        Analyze RSI values to determine signal type and confidence
        
        Returns:
            Tuple of (signal_type, confidence)
        """
        signal_type = 'neutral'
        confidence = 50
        
        # Strong buy signal (RSI < 20 and rising)
        if current_rsi < self.strong_oversold and current_rsi > previous_rsi:
            signal_type = 'strong_buy'
            confidence = 85
        # Buy signal (RSI < 30 and rising)
        elif current_rsi < self.oversold and current_rsi > previous_rsi:
            signal_type = 'buy'
            confidence = 70
        # Strong sell signal (RSI > 80 and falling)
        elif current_rsi > self.strong_overbought and current_rsi < previous_rsi:
            signal_type = 'strong_sell'
            confidence = 85
        # Sell signal (RSI > 70 and falling)
        elif current_rsi > self.overbought and current_rsi < previous_rsi:
            signal_type = 'sell'
            confidence = 70
        
        # Adjust confidence based on RSI movement
        rsi_change = abs(current_rsi - previous_rsi)
        if rsi_change > 5:
            confidence += min(rsi_change, 15)
        
        confidence = max(0, min(100, confidence))
        
        return signal_type, int(confidence)
    
    def calculate_price_levels(self, signal_type: str, current_price: float, 
                              price_data: pd.DataFrame) -> tuple:
        """
        Calculate entry price, take profit, and stop loss levels
        
        Returns:
            Tuple of (entry_price, take_profit, stop_loss)
        """
        # Calculate volatility (simplified ATR)
        if len(price_data) > 14:
            high_low = price_data['high'].subtract(price_data['low']) if 'high' in price_data.columns else price_data['close'].diff().abs()
            volatility = high_low.rolling(window=14).mean().iloc[-1]
        else:
            volatility = current_price * 0.001  # Default 0.1% volatility
        
        if signal_type in ['buy', 'strong_buy']:
            entry_price = current_price
            take_profit = entry_price + (volatility * 2)  # 2x volatility
            stop_loss = entry_price - (volatility * 1.5)  # 1.5x volatility
        else:  # sell, strong_sell
            entry_price = current_price
            take_profit = entry_price - (volatility * 2)
            stop_loss = entry_price + (volatility * 1.5)
        
        # Round to appropriate decimals (5 for forex)
        entry_price = round(entry_price, 5)
        take_profit = round(take_profit, 5)
        stop_loss = round(stop_loss, 5)
        
        return entry_price, take_profit, stop_loss
    
    async def save_signal(self, signal: Dict) -> str:
        """Save signal to database"""
        try:
            query = text("""
                INSERT INTO signals (
                    symbol, signal_type, timeframe, entry_price, take_profit, stop_loss,
                    confidence_level, rsi_value, rsi_period, expiration_time,
                    is_active, generated_by, created_at
                ) VALUES (
                    :symbol, :signal_type, :timeframe, :entry_price, :take_profit, :stop_loss,
                    :confidence_level, :rsi_value, :rsi_period, :expiration_time,
                    :is_active, :generated_by, :created_at
                )
                RETURNING id
            """)
            
            result = await self.db_session.execute(query, {
                'symbol': signal['symbol'],
                'signal_type': signal['signal_type'],
                'timeframe': signal['timeframe'],
                'entry_price': signal['entry_price'],
                'take_profit': signal['take_profit'],
                'stop_loss': signal['stop_loss'],
                'confidence_level': signal['confidence_level'],
                'rsi_value': signal['rsi_value'],
                'rsi_period': signal['rsi_period'],
                'expiration_time': signal['expiration_time'],
                'is_active': True,
                'generated_by': 'algorithm',
                'created_at': signal['created_at']
            })
            
            signal_id = result.scalar_one()
            await self.db_session.commit()
            
            # Distribute to subscribers
            await self.distribute_signal(signal_id, signal)
            
            return str(signal_id)
            
        except Exception as e:
            await self.db_session.rollback()
            logger.error(f"Error saving signal: {e}")
            raise
    
    async def distribute_signal(self, signal_id: str, signal: Dict):
        """Distribute signal to subscribed users"""
        try:
            # Get active signal subscribers
            query = text("""
                SELECT DISTINCT s.user_id
                FROM subscriptions s
                JOIN products p ON s.product_id = p.id
                WHERE s.status = 'active'
                AND s.current_period_end > NOW()
                AND p.type = 'signals'
            """)
            
            result = await self.db_session.execute(query)
            subscribers = result.fetchall()
            
            # Create user_signal records
            for subscriber in subscribers:
                user_id = subscriber.user_id
                insert_query = text("""
                    INSERT INTO user_signals (user_id, signal_id, delivered_at, notification_sent)
                    VALUES (:user_id, :signal_id, NOW(), false)
                    ON CONFLICT (user_id, signal_id) DO NOTHING
                """)
                await self.db_session.execute(insert_query, {
                    'user_id': user_id,
                    'signal_id': signal_id
                })
            
            await self.db_session.commit()
            
            logger.info(f"Signal {signal_id} distributed to {len(subscribers)} subscribers")
            
        except Exception as e:
            await self.db_session.rollback()
            logger.error(f"Error distributing signal: {e}")
    
    async def get_user_signals(self, user_id: str, limit: int = 50, active_only: bool = True) -> List[Dict]:
        """Get signals for a user"""
        try:
            query = text("""
                SELECT s.*, us.delivered_at, us.read_at, us.action_taken
                FROM signals s
                JOIN user_signals us ON s.id = us.signal_id
                WHERE us.user_id = :user_id
                AND (:active_only = false OR s.is_active = true)
                AND (:active_only = false OR s.expiration_time > NOW())
                ORDER BY s.created_at DESC
                LIMIT :limit
            """)
            
            result = await self.db_session.execute(query, {
                'user_id': user_id,
                'active_only': active_only,
                'limit': limit
            })
            
            signals = []
            for row in result.fetchall():
                signals.append({
                    'id': str(row.id),
                    'symbol': row.symbol,
                    'signal_type': row.signal_type,
                    'timeframe': row.timeframe,
                    'entry_price': float(row.entry_price) if row.entry_price else None,
                    'take_profit': float(row.take_profit) if row.take_profit else None,
                    'stop_loss': float(row.stop_loss) if row.stop_loss else None,
                    'confidence_level': row.confidence_level,
                    'rsi_value': float(row.rsi_value) if row.rsi_value else None,
                    'created_at': row.created_at.isoformat() if row.created_at else None,
                    'expiration_time': row.expiration_time.isoformat() if row.expiration_time else None,
                    'delivered_at': row.delivered_at.isoformat() if row.delivered_at else None,
                    'read_at': row.read_at.isoformat() if row.read_at else None,
                    'action_taken': row.action_taken
                })
            
            # Cache active signals for 30 seconds
            if active_only and limit <= 20 and self.redis_client:
                cache_key = f"user_signals:{user_id}:active:{limit}"
                try:
                    import json
                    await self.redis_client.setex(
                        cache_key,
                        self.signal_cache_ttl,
                        json.dumps(signals, default=str)
                    )
                except Exception:
                    pass
            
            return signals
            
        except Exception as e:
            logger.error(f"Error getting user signals: {e}")
            return []

