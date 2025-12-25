"""
Parameter Whitelisting Service
Validates and secures robot parameter changes
"""
import hmac
import hashlib
import json
import logging
from typing import Dict, Any, List
from app.core.config import settings

logger = logging.getLogger(__name__)


# Safe parameters that users can modify
PARAM_WHITELIST = {
    "risk_per_trade": {
        "type": "float",
        "min": 0.25,
        "max": 2.0,
        "default": 1.0,
        "description": "Percentage of account balance to risk per trade"
    },
    "timeframe": {
        "type": "enum",
        "values": ["M5", "M15", "M30", "H1", "H4"],
        "default": "M15",
        "description": "Trading timeframe"
    },
    "max_daily_trades": {
        "type": "int",
        "min": 1,
        "max": 10,
        "default": 5,
        "description": "Maximum number of trades per day"
    },
    "max_drawdown": {
        "type": "float",
        "min": 5.0,
        "max": 30.0,
        "default": 10.0,
        "description": "Maximum allowed drawdown percentage"
    },
    "news_filter": {
        "type": "boolean",
        "default": True,
        "description": "Avoid trading during high-impact news"
    },
    "trailing_stop": {
        "type": "boolean",
        "default": True,
        "description": "Enable trailing stop loss"
    },
    "trailing_stop_distance": {
        "type": "int",
        "min": 5,
        "max": 50,
        "default": 20,
        "description": "Trailing stop distance in pips"
    },
    "trading_pairs": {
        "type": "array",
        "values": ["EURUSD", "GBPUSD", "USDJPY", "USDCHF", "AUDUSD", "NZDUSD", "USDCAD"],
        "default": ["EURUSD", "GBPUSD"],
        "description": "Currency pairs to trade"
    }
}


# Locked parameters that users CANNOT modify
LOCKED_PARAMS = [
    "entry_logic",
    "exit_logic",
    "magic_number",
    "strategy_secret",
    "risk_multiplier_internal",
    "position_sizing_algorithm"
]


class ParameterValidationError(Exception):
    """Raised when parameter validation fails"""
    pass


class ParameterSecurityError(Exception):
    """Raised when user tries to modify locked parameters"""
    pass


def validate_param_value(param_name: str, value: Any, rule: Dict) -> bool:
    """Validate a single parameter value against its rule"""
    param_type = rule.get("type")
    
    if param_type == "float":
        if not isinstance(value, (int, float)):
            raise ParameterValidationError(f"{param_name} must be a number")
        if value < rule.get("min") or value > rule.get("max"):
            raise ParameterValidationError(
                f"{param_name} must be between {rule['min']} and {rule['max']}"
            )
    
    elif param_type == "int":
        if not isinstance(value, int):
            raise ParameterValidationError(f"{param_name} must be an integer")
        if value < rule.get("min") or value > rule.get("max"):
            raise ParameterValidationError(
                f"{param_name} must be between {rule['min']} and {rule['max']}"
            )
    
    elif param_type == "boolean":
        if not isinstance(value, bool):
            raise ParameterValidationError(f"{param_name} must be a boolean")
    
    elif param_type == "enum":
        if value not in rule.get("values", []):
            raise ParameterValidationError(
                f"{param_name} must be one of {rule['values']}"
            )
    
    elif param_type == "array":
        if not isinstance(value, list):
            raise ParameterValidationError(f"{param_name} must be an array")
        allowed_values = rule.get("values", [])
        for item in value:
            if item not in allowed_values:
                raise ParameterValidationError(
                    f"{param_name} contains invalid value '{item}'. Allowed: {allowed_values}"
                )
    
    return True


def validate_user_config(user_config: Dict[str, Any], robot_definition=None) -> Dict[str, Any]:
    """
    Validate user configuration against whitelist and robot definition rules
    
    Args:
        user_config: User-provided configuration
        robot_definition: Robot definition with allowed/locked params (optional)
    
    Returns:
        Validated and signed configuration
    
    Raises:
        ParameterSecurityError: If user tries to modify locked params
        ParameterValidationError: If validation fails
    """
    
    # Use robot definition rules if provided, otherwise use global whitelist
    if robot_definition:
        allowed_params = robot_definition.allowed_params
        locked_params = robot_definition.locked_params
    else:
        allowed_params = PARAM_WHITELIST
        locked_params = LOCKED_PARAMS
    
    validated_config = {}
    
    for key, value in user_config.items():
        # Check if user is trying to modify locked parameters
        if key in locked_params:
            raise ParameterSecurityError(
                f"Parameter '{key}' is locked and cannot be modified"
            )
        
        # Check if parameter is allowed
        if key not in allowed_params:
            logger.warning(f"Unknown parameter '{key}' provided, ignoring")
            continue
        
        # Validate the value
        rule = allowed_params[key]
        validate_param_value(key, value, rule)
        
        validated_config[key] = value
    
    return validated_config


def sign_config(config: Dict[str, Any]) -> str:
    """
    Generate HMAC signature for config to ensure integrity
    
    Args:
        config: Configuration dictionary
    
    Returns:
        Hex signature string
    """
    # Sort keys for consistent hashing
    config_str = json.dumps(config, sort_keys=True)
    
    # Generate HMAC signature
    secret_key = getattr(settings, 'SECRET_KEY', 'default-secret-key').encode()
    signature = hmac.new(
        secret_key,
        config_str.encode(),
        hashlib.sha256
    ).hexdigest()
    
    return signature


def verify_config_signature(config: Dict[str, Any], signature: str) -> bool:
    """
    Verify config signature
    
    Args:
        config: Configuration dictionary
        signature: Signature to verify
    
    Returns:
        True if signature is valid
    """
    expected_signature = sign_config(config)
    return hmac.compare_digest(expected_signature, signature)


def get_default_config(robot_definition=None) -> Dict[str, Any]:
    """
    Get default safe configuration
    
    Args:
        robot_definition: Robot definition with custom defaults (optional)
    
    Returns:
        Default configuration dictionary
    """
    if robot_definition and robot_definition.default_config:
        return robot_definition.default_config
    
    # Global default config
    default_config = {}
    for param_name, rule in PARAM_WHITELIST.items():
        default_config[param_name] = rule.get("default")
    
    return default_config


def merge_with_defaults(user_config: Dict[str, Any], robot_definition=None) -> Dict[str, Any]:
    """
    Merge user config with default values for missing parameters
    
    Args:
        user_config: User-provided configuration
        robot_definition: Robot definition (optional)
    
    Returns:
        Complete configuration with defaults filled in
    """
    default_config = get_default_config(robot_definition)
    
    # Start with defaults
    complete_config = default_config.copy()
    
    # Override with user values
    complete_config.update(user_config)
    
    return complete_config


# Export functions
__all__ = [
    "PARAM_WHITELIST",
    "LOCKED_PARAMS",
    "ParameterValidationError",
    "ParameterSecurityError",
    "validate_user_config",
    "sign_config",
    "verify_config_signature",
    "get_default_config",
    "merge_with_defaults",
]
