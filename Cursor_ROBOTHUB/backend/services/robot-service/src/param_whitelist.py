"""
Robot Parameter Whitelist Service
Validates and sanitizes robot configuration changes
"""
from typing import Dict, Any, List, Optional, Set
from copy import deepcopy
import json
import hmac
import hashlib
import logging
from datetime import datetime
from pydantic import BaseModel, Field

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# ============================================================================
# EXCEPTIONS
# ============================================================================

class ParamValidationError(Exception):
    """Raised when parameter validation fails."""
    def __init__(self, message: str, field: str = None):
        self.message = message
        self.field = field
        super().__init__(message)


class ConfigTamperingError(Exception):
    """Raised when config tampering is detected."""
    pass


# ============================================================================
# WHITELIST SCHEMA
# ============================================================================

# Defines which parameters users can modify and their constraints
PARAM_WHITELIST_SCHEMA = {
    "editable": {
        # RSI Settings
        "rsi_period": {
            "type": "number",
            "min": 5,
            "max": 50,
            "default": 14,
            "description": "RSI calculation period",
        },
        "rsi_overbought": {
            "type": "number",
            "min": 60,
            "max": 90,
            "default": 70,
            "description": "RSI overbought threshold",
        },
        "rsi_oversold": {
            "type": "number",
            "min": 10,
            "max": 40,
            "default": 30,
            "description": "RSI oversold threshold",
        },
        
        # Trading Settings
        "lot_size": {
            "type": "number",
            "min": 0.01,
            "max": 10.0,
            "default": 0.01,
            "description": "Trade lot size",
        },
        "risk_per_trade": {
            "type": "number",
            "min": 0.5,
            "max": 10.0,
            "default": 2.0,
            "description": "Risk percentage per trade",
        },
        "take_profit_pips": {
            "type": "number",
            "min": 10,
            "max": 500,
            "default": 50,
            "description": "Take profit in pips",
        },
        "stop_loss_pips": {
            "type": "number",
            "min": 10,
            "max": 200,
            "default": 30,
            "description": "Stop loss in pips",
        },
        "max_trades_per_day": {
            "type": "number",
            "min": 1,
            "max": 50,
            "default": 10,
            "description": "Maximum trades per day",
        },
        "trailing_stop_enabled": {
            "type": "boolean",
            "default": False,
            "description": "Enable trailing stop loss",
        },
        "trailing_stop_pips": {
            "type": "number",
            "min": 5,
            "max": 100,
            "default": 20,
            "description": "Trailing stop distance in pips",
        },
        
        # Symbols
        "enabled_symbols": {
            "type": "string[]",
            "default": ["EURUSD"],
            "allowed_values": [
                "EURUSD", "GBPUSD", "USDJPY", "USDCHF", "AUDUSD",
                "USDCAD", "NZDUSD", "EURJPY", "GBPJPY", "EURGBP",
                "XAUUSD", "BTCUSD", "ETHUSD",
            ],
            "description": "Trading pairs to enable",
        },
        
        # Indicators (requires addon purchase)
        "indicators": {
            "type": "string[]",
            "default": [],
            "requires_addon": True,
            "description": "Additional indicators to use",
        },
        
        # Time Settings
        "trading_hours_start": {
            "type": "number",
            "min": 0,
            "max": 23,
            "default": 8,
            "description": "Trading start hour (UTC)",
        },
        "trading_hours_end": {
            "type": "number",
            "min": 0,
            "max": 23,
            "default": 17,
            "description": "Trading end hour (UTC)",
        },
    },
    "locked": [
        "magic_number",
        "license_key",
        "server_url",
        "api_secret",
        "internal_settings",
        "core_strategy",
        "risk_manager_override",
    ],
}


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def get_nested(obj: Dict, path: str, default: Any = None) -> Any:
    """Get nested value from dict by dot-separated path."""
    parts = path.split(".")
    current = obj
    for part in parts:
        if isinstance(current, dict) and part in current:
            current = current[part]
        else:
            return default
    return current


def set_nested(obj: Dict, path: str, value: Any) -> None:
    """Set nested value in dict by dot-separated path."""
    parts = path.split(".")
    current = obj
    for part in parts[:-1]:
        if part not in current:
            current[part] = {}
        current = current[part]
    current[parts[-1]] = value


def is_dangerous_key(key: str) -> bool:
    """Check if a key could be used for prototype pollution or injection."""
    dangerous = {"__proto__", "constructor", "prototype", "__class__", "__bases__"}
    return key in dangerous or key.startswith("__")


# ============================================================================
# VALIDATION SERVICE
# ============================================================================

class ParamWhitelistService:
    """Service for validating robot parameter changes."""
    
    def __init__(self, hmac_secret: str, db_pool=None):
        """Initialize the service.
        
        Args:
            hmac_secret: Secret key for config signing
            db_pool: Database connection pool
        """
        self.hmac_secret = hmac_secret
        self.db_pool = db_pool
        self.schema = PARAM_WHITELIST_SCHEMA
    
    async def get_user_indicators(self, user_id: str) -> List[str]:
        """Get list of indicators the user has purchased."""
        if not self.db_pool:
            return ["RSI"]  # Default free indicator
        
        async with self.db_pool.acquire() as conn:
            rows = await conn.fetch("""
                SELECT pa.name
                FROM user_addons ua
                JOIN product_addons pa ON pa.id = ua.addon_id
                WHERE ua.user_id = $1
                  AND ua.is_active = TRUE
                  AND pa.addon_type = 'indicator'
                  AND (ua.expires_at IS NULL OR ua.expires_at > NOW())
            """, user_id)
            
            indicators = [row['name'] for row in rows]
            # RSI is always free
            if 'RSI' not in indicators:
                indicators.append('RSI')
            
            return indicators
    
    async def get_user_limits(self, user_id: str) -> Dict[str, Any]:
        """Get user's entitlement limits."""
        if not self.db_pool:
            return {"max_indicators": 5}
        
        async with self.db_pool.acquire() as conn:
            row = await conn.fetchrow("""
                SELECT limits_json
                FROM entitlements
                WHERE user_id = $1
                  AND is_active = TRUE
                  AND scope IN ('robot', 'vip')
                ORDER BY CASE scope WHEN 'vip' THEN 0 ELSE 1 END
                LIMIT 1
            """, user_id)
            
            if row and row['limits_json']:
                return row['limits_json']
            
            return {"max_indicators": 5}
    
    def validate_and_sanitize(
        self,
        base_config: Dict[str, Any],
        user_patch: Dict[str, Any],
        purchased_indicators: List[str],
        max_indicators: int = 5,
    ) -> Dict[str, Any]:
        """Validate user's config patch against whitelist.
        
        Args:
            base_config: Current configuration
            user_patch: User's requested changes (path -> value)
            purchased_indicators: List of indicators user has purchased
            max_indicators: Max indicators allowed (or -1 for unlimited)
        
        Returns:
            New configuration with validated changes applied
        
        Raises:
            ParamValidationError: If any validation fails
        """
        result = deepcopy(base_config)
        editable = self.schema.get("editable", {})
        locked = set(self.schema.get("locked", []))
        
        for path, value in user_patch.items():
            # Check for dangerous keys
            if is_dangerous_key(path):
                raise ParamValidationError(f"Invalid parameter: {path}", path)
            
            # Check if path is locked
            if path in locked:
                raise ParamValidationError(f"Parameter is locked: {path}", path)
            
            # Check if path is editable
            if path not in editable:
                raise ParamValidationError(f"Parameter not allowed: {path}", path)
            
            rule = editable[path]
            
            # Validate by type
            validated_value = self._validate_value(path, value, rule)
            set_nested(result, path, validated_value)
        
        # Special validation for indicators
        indicators = get_nested(result, "indicators", [])
        if not isinstance(indicators, list):
            raise ParamValidationError("indicators must be a list", "indicators")
        
        # Check max indicators
        if max_indicators != -1 and len(indicators) > max_indicators:
            raise ParamValidationError(
                f"Too many indicators: {len(indicators)} > {max_indicators}",
                "indicators"
            )
        
        # Check all indicators are purchased
        for ind in indicators:
            if ind not in purchased_indicators:
                raise ParamValidationError(
                    f"Indicator not purchased: {ind}",
                    "indicators"
                )
        
        return result
    
    def _validate_value(self, path: str, value: Any, rule: Dict[str, Any]) -> Any:
        """Validate a single value against its rule."""
        value_type = rule.get("type")
        
        if value_type == "number":
            try:
                num_val = float(value)
            except (TypeError, ValueError):
                raise ParamValidationError(f"Invalid number for {path}: {value}", path)
            
            if "min" in rule and num_val < rule["min"]:
                raise ParamValidationError(
                    f"Value {num_val} below minimum {rule['min']} for {path}",
                    path
                )
            if "max" in rule and num_val > rule["max"]:
                raise ParamValidationError(
                    f"Value {num_val} above maximum {rule['max']} for {path}",
                    path
                )
            return num_val
        
        elif value_type == "boolean":
            return bool(value)
        
        elif value_type == "string":
            return str(value)
        
        elif value_type == "string[]":
            if not isinstance(value, list):
                raise ParamValidationError(f"Expected array for {path}", path)
            
            str_values = [str(v) for v in value]
            
            # Check allowed values if specified
            if "allowed_values" in rule:
                for v in str_values:
                    if v not in rule["allowed_values"]:
                        raise ParamValidationError(
                            f"Value '{v}' not allowed for {path}",
                            path
                        )
            
            return str_values
        
        else:
            raise ParamValidationError(f"Unknown type: {value_type}", path)
    
    def sign_config(self, config: Dict[str, Any]) -> str:
        """Sign a robot configuration with HMAC-SHA256.
        
        Args:
            config: Configuration to sign
        
        Returns:
            Hex-encoded HMAC signature
        """
        config_str = json.dumps(config, sort_keys=True, separators=(",", ":"))
        signature = hmac.new(
            self.hmac_secret.encode(),
            config_str.encode(),
            hashlib.sha256
        ).hexdigest()
        return signature
    
    def verify_signature(self, config: Dict[str, Any], signature: str) -> bool:
        """Verify a configuration signature.
        
        Args:
            config: Configuration to verify
            signature: Expected signature
        
        Returns:
            True if signature matches
        """
        expected = self.sign_config(config)
        return hmac.compare_digest(expected, signature)
    
    async def update_robot_config(
        self,
        robot_id: str,
        user_id: str,
        patch: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Update a robot's configuration with validation.
        
        Args:
            robot_id: Robot ID
            user_id: User ID making the change
            patch: Configuration changes
        
        Returns:
            Updated robot data with new config and signature
        
        Raises:
            ParamValidationError: If validation fails
            ConfigTamperingError: If existing config is tampered
        """
        async with self.db_pool.acquire() as conn:
            # Get current config
            robot = await conn.fetchrow("""
                SELECT id, config_json, config_signature
                FROM robots
                WHERE id = $1 AND user_id = $2
            """, robot_id, user_id)
            
            if not robot:
                raise ValueError("Robot not found or access denied")
            
            current_config = robot['config_json'] or {}
            current_signature = robot['config_signature']
            
            # Verify current signature if exists
            if current_signature and current_config:
                if not self.verify_signature(current_config, current_signature):
                    logger.error(f"Config tampering detected for robot {robot_id}")
                    raise ConfigTamperingError("Configuration has been tampered with")
            
            # Get user's indicators and limits
            purchased_indicators = await self.get_user_indicators(user_id)
            limits = await self.get_user_limits(user_id)
            max_indicators = limits.get("max_indicators", 5)
            
            # Validate and apply patch
            new_config = self.validate_and_sanitize(
                current_config,
                patch,
                purchased_indicators,
                max_indicators,
            )
            
            # Sign new config
            new_signature = self.sign_config(new_config)
            
            # Save to database
            await conn.execute("""
                UPDATE robots
                SET config_json = $1,
                    config_signature = $2,
                    last_config_updated_at = NOW(),
                    last_config_updated_by = $3,
                    updated_at = NOW()
                WHERE id = $4
            """, json.dumps(new_config), new_signature, user_id, robot_id)
            
            logger.info(f"Robot {robot_id} config updated by user {user_id}")
            
            return {
                "config": new_config,
                "signature": new_signature,
                "updated_at": datetime.utcnow().isoformat(),
            }
    
    def get_editable_params(self) -> Dict[str, Any]:
        """Get list of editable parameters with their constraints."""
        return {
            key: {
                "type": rule["type"],
                "min": rule.get("min"),
                "max": rule.get("max"),
                "default": rule.get("default"),
                "description": rule.get("description"),
                "allowed_values": rule.get("allowed_values"),
                "requires_addon": rule.get("requires_addon", False),
            }
            for key, rule in self.schema["editable"].items()
        }
    
    def get_locked_params(self) -> List[str]:
        """Get list of locked parameters."""
        return list(self.schema["locked"])

