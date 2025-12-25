"""
Signal Scoring System with Encrypted Weights
Calculates trading signals using weighted indicator scores
Weights are encrypted for IP protection
"""
import json
import hashlib
import logging
from typing import Dict, Optional, Tuple
from dataclasses import dataclass
from enum import Enum
from cryptography.fernet import Fernet
import base64
import os

from .indicators import IndicatorValues

logger = logging.getLogger(__name__)


class SignalDirection(str, Enum):
    """Trading signal direction"""
    BUY = "buy"
    SELL = "sell"
    HOLD = "hold"


@dataclass
class SignalScore:
    """Result of signal scoring"""
    direction: SignalDirection
    confidence: float  # 0-100
    buy_score: int
    sell_score: int
    total_indicators: int
    reasons: list
    strategy_version: str = "v1.0"
    
    def to_dict(self) -> Dict:
        return {
            "direction": self.direction.value,
            "confidence": self.confidence,
            "buy_score": self.buy_score,
            "sell_score": self.sell_score,
            "total_indicators": self.total_indicators,
            "reasons": self.reasons,
            "strategy_version": self.strategy_version
        }


class SignalScorer:
    """
    Signal scoring with encrypted weights
    Weights are stored encrypted and never exposed
    """
    
    def __init__(self, encryption_key: Optional[str] = None):
        """
        Initialize scorer with encryption key
        
        Args:
            encryption_key: 32-byte key for Fernet encryption
                           If not provided, uses STRATEGY_ENCRYPTION_KEY env var
        """
        key = encryption_key or os.getenv("STRATEGY_ENCRYPTION_KEY")
        
        if key:
            # Ensure key is 32 bytes for Fernet
            key_bytes = hashlib.sha256(key.encode()).digest()
            self.cipher = Fernet(base64.urlsafe_b64encode(key_bytes))
        else:
            self.cipher = None
            logger.warning("No encryption key provided - weights will not be encrypted")
        
        # Default weights (these would be encrypted in production)
        self._default_weights = {
            # RSI weights
            "rsi_oversold": 2,
            "rsi_overbought": 2,
            "rsi_threshold_low": 30,
            "rsi_threshold_high": 70,
            
            # EMA weights
            "ema_crossover": 2,
            "ema_trend_aligned": 2,
            
            # MACD weights
            "macd_crossover": 2,
            "macd_histogram": 1,
            
            # Bollinger Bands weights
            "bb_touch_lower": 1,
            "bb_touch_upper": 1,
            
            # ADX weights
            "adx_strong_trend": 2,
            "adx_threshold": 25,
            
            # Stochastic weights
            "stoch_oversold": 1,
            "stoch_overbought": 1,
            "stoch_threshold_low": 20,
            "stoch_threshold_high": 80,
            
            # Minimum score for signal
            "min_score_threshold": 7,
            
            # Minimum confidence percentage
            "min_confidence": 60
        }
        
        self._weights_cache: Optional[Dict] = None
        self._encrypted_weights: Optional[bytes] = None
    
    def encrypt_weights(self, weights: Dict) -> bytes:
        """Encrypt strategy weights for storage"""
        if not self.cipher:
            raise ValueError("Encryption key not configured")
        
        weights_json = json.dumps(weights, sort_keys=True)
        return self.cipher.encrypt(weights_json.encode())
    
    def decrypt_weights(self, encrypted: bytes) -> Dict:
        """Decrypt strategy weights"""
        if not self.cipher:
            raise ValueError("Encryption key not configured")
        
        decrypted = self.cipher.decrypt(encrypted)
        return json.loads(decrypted.decode())
    
    def load_weights(self, encrypted_weights: Optional[bytes] = None) -> Dict:
        """Load weights from encrypted storage or use defaults"""
        if encrypted_weights and self.cipher:
            try:
                return self.decrypt_weights(encrypted_weights)
            except Exception as e:
                logger.error(f"Failed to decrypt weights: {e}")
                return self._default_weights
        
        return self._default_weights
    
    def score_signal(
        self,
        indicators: IndicatorValues,
        encrypted_weights: Optional[bytes] = None
    ) -> SignalScore:
        """
        Score trading signal based on indicators and weights
        
        Args:
            indicators: Calculated indicator values
            encrypted_weights: Optional encrypted weights (uses defaults if not provided)
            
        Returns:
            SignalScore with direction, confidence, and details
        """
        weights = self.load_weights(encrypted_weights)
        
        buy_score = 0
        sell_score = 0
        reasons = []
        total_indicators = 0
        
        # RSI Scoring
        total_indicators += 1
        if indicators.rsi < weights["rsi_threshold_low"]:
            buy_score += weights["rsi_oversold"]
            reasons.append(f"RSI oversold ({indicators.rsi:.1f})")
        elif indicators.rsi > weights["rsi_threshold_high"]:
            sell_score += weights["rsi_overbought"]
            reasons.append(f"RSI overbought ({indicators.rsi:.1f})")
        
        # RSI Crossover
        if indicators.rsi_prev <= weights["rsi_threshold_low"] < indicators.rsi:
            buy_score += 1
            reasons.append("RSI crossed above oversold")
        elif indicators.rsi_prev >= weights["rsi_threshold_high"] > indicators.rsi:
            sell_score += 1
            reasons.append("RSI crossed below overbought")
        
        # EMA Crossover Scoring
        total_indicators += 1
        if indicators.ema_fast > indicators.ema_slow:
            buy_score += weights["ema_crossover"]
            reasons.append("EMA fast above slow (bullish)")
        else:
            sell_score += weights["ema_crossover"]
            reasons.append("EMA fast below slow (bearish)")
        
        # EMA Trend Alignment
        if indicators.ema_trend > 0:
            if indicators.current_price > indicators.ema_trend:
                buy_score += weights["ema_trend_aligned"]
                reasons.append("Price above 200 EMA (uptrend)")
            else:
                sell_score += weights["ema_trend_aligned"]
                reasons.append("Price below 200 EMA (downtrend)")
            total_indicators += 1
        
        # MACD Scoring
        total_indicators += 1
        if indicators.macd_line > indicators.macd_signal:
            buy_score += weights["macd_crossover"]
            reasons.append("MACD bullish crossover")
        else:
            sell_score += weights["macd_crossover"]
            reasons.append("MACD bearish crossover")
        
        # MACD Histogram
        if indicators.macd_histogram > 0:
            buy_score += weights["macd_histogram"]
        else:
            sell_score += weights["macd_histogram"]
        
        # Bollinger Bands Scoring
        if indicators.bb_lower > 0 and indicators.bb_upper > 0:
            total_indicators += 1
            if indicators.current_price <= indicators.bb_lower * 1.001:
                buy_score += weights["bb_touch_lower"]
                reasons.append("Price touching lower BB")
            elif indicators.current_price >= indicators.bb_upper * 0.999:
                sell_score += weights["bb_touch_upper"]
                reasons.append("Price touching upper BB")
        
        # ADX Trend Strength
        if indicators.adx >= weights["adx_threshold"]:
            total_indicators += 1
            if indicators.plus_di > indicators.minus_di:
                buy_score += weights["adx_strong_trend"]
                reasons.append(f"Strong uptrend (ADX: {indicators.adx:.1f})")
            else:
                sell_score += weights["adx_strong_trend"]
                reasons.append(f"Strong downtrend (ADX: {indicators.adx:.1f})")
        
        # Stochastic Scoring
        total_indicators += 1
        if indicators.stoch_k < weights["stoch_threshold_low"]:
            if indicators.stoch_k > indicators.stoch_d:
                buy_score += weights["stoch_oversold"]
                reasons.append(f"Stochastic oversold crossover ({indicators.stoch_k:.1f})")
        elif indicators.stoch_k > weights["stoch_threshold_high"]:
            if indicators.stoch_k < indicators.stoch_d:
                sell_score += weights["stoch_overbought"]
                reasons.append(f"Stochastic overbought crossover ({indicators.stoch_k:.1f})")
        
        # Determine final signal
        min_score = weights["min_score_threshold"]
        max_possible_score = total_indicators * 3  # Approximate max score
        
        if buy_score >= min_score and buy_score > sell_score:
            direction = SignalDirection.BUY
            confidence = min(100.0, (buy_score / max_possible_score) * 100)
        elif sell_score >= min_score and sell_score > buy_score:
            direction = SignalDirection.SELL
            confidence = min(100.0, (sell_score / max_possible_score) * 100)
        else:
            direction = SignalDirection.HOLD
            confidence = 0.0
        
        # Check minimum confidence
        if confidence < weights["min_confidence"]:
            direction = SignalDirection.HOLD
            reasons.append(f"Confidence too low ({confidence:.1f}%)")
        
        return SignalScore(
            direction=direction,
            confidence=round(confidence, 1),
            buy_score=buy_score,
            sell_score=sell_score,
            total_indicators=total_indicators,
            reasons=reasons,
            strategy_version="v1.0"
        )
    
    def generate_weights_hash(self, weights: Dict) -> str:
        """Generate hash of weights for version tracking"""
        weights_str = json.dumps(weights, sort_keys=True)
        return hashlib.sha256(weights_str.encode()).hexdigest()[:16]


# Singleton instance
signal_scorer = SignalScorer()

