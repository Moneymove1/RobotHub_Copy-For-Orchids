"""
Unit Tests for Robot Parameter Whitelist
Tests that users can only modify allowed parameters
"""
import pytest
import json
from typing import Any, Dict, List, Optional
from copy import deepcopy

from tests.utils import sign_robot_config, verify_robot_config_signature


# ============================================================================
# PARAM WHITELIST IMPLEMENTATION (to test)
# ============================================================================

class ParamValidationError(Exception):
    """Raised when parameter validation fails."""
    pass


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


def validate_and_sanitize_config(
    base_config: Dict[str, Any],
    user_patch: Dict[str, Any],
    allowed_schema: Dict[str, Any],
    purchased_indicators: List[str],
    max_indicators: int,
) -> Dict[str, Any]:
    """
    Validate user's config patch against whitelist.
    
    Args:
        base_config: Current configuration
        user_patch: User's requested changes (path -> value)
        allowed_schema: Whitelist schema with editable/locked fields
        purchased_indicators: List of indicators user has purchased
        max_indicators: Max indicators allowed (or -1 for unlimited)
    
    Returns:
        New configuration with validated changes applied
    
    Raises:
        ParamValidationError: If any validation fails
    """
    result = deepcopy(base_config)
    editable = allowed_schema.get("editable", {})
    locked = set(allowed_schema.get("locked", []))
    
    for path, value in user_patch.items():
        # Check if path is locked
        if path in locked:
            raise ParamValidationError(f"Parameter is locked: {path}")
        
        # Check if path is editable
        if path not in editable:
            raise ParamValidationError(f"Parameter not allowed: {path}")
        
        rule = editable[path]
        
        # Validate by type
        if rule["type"] == "number":
            try:
                num_val = float(value)
            except (TypeError, ValueError):
                raise ParamValidationError(f"Invalid number for {path}: {value}")
            
            if "min" in rule and num_val < rule["min"]:
                raise ParamValidationError(
                    f"Value {num_val} below minimum {rule['min']} for {path}"
                )
            if "max" in rule and num_val > rule["max"]:
                raise ParamValidationError(
                    f"Value {num_val} above maximum {rule['max']} for {path}"
                )
            set_nested(result, path, num_val)
        
        elif rule["type"] == "boolean":
            set_nested(result, path, bool(value))
        
        elif rule["type"] == "string":
            set_nested(result, path, str(value))
        
        elif rule["type"] == "string[]":
            if not isinstance(value, list):
                raise ParamValidationError(f"Expected array for {path}")
            set_nested(result, path, [str(v) for v in value])
        
        else:
            raise ParamValidationError(f"Unknown type: {rule['type']}")
    
    # Special validation for indicators
    indicators = get_nested(result, "indicators", [])
    if not isinstance(indicators, list):
        raise ParamValidationError("indicators must be a list")
    
    # Check max indicators
    if max_indicators != -1 and len(indicators) > max_indicators:
        raise ParamValidationError(
            f"Too many indicators: {len(indicators)} > {max_indicators}"
        )
    
    # Check all indicators are purchased
    for ind in indicators:
        if ind not in purchased_indicators:
            raise ParamValidationError(f"Indicator not purchased: {ind}")
    
    return result


# ============================================================================
# TESTS
# ============================================================================

class TestParamWhitelistBasics:
    """Basic parameter whitelist tests."""
    
    @pytest.fixture
    def base_config(self):
        """Default robot configuration."""
        return {
            "rsi_period": 14,
            "rsi_overbought": 70,
            "rsi_oversold": 30,
            "lot_size": 0.01,
            "risk_per_trade": 2.0,
            "take_profit_pips": 50,
            "stop_loss_pips": 30,
            "max_trades_per_day": 10,
            "enabled_symbols": ["EURUSD"],
            "indicators": [],
            "magic_number": 123456,
            "license_key": "secret-key",
        }
    
    @pytest.fixture
    def allowed_schema(self):
        """Whitelist schema."""
        return {
            "editable": {
                "rsi_period": {"type": "number", "min": 5, "max": 50},
                "rsi_overbought": {"type": "number", "min": 60, "max": 90},
                "rsi_oversold": {"type": "number", "min": 10, "max": 40},
                "lot_size": {"type": "number", "min": 0.01, "max": 10.0},
                "risk_per_trade": {"type": "number", "min": 0.5, "max": 10.0},
                "take_profit_pips": {"type": "number", "min": 10, "max": 500},
                "stop_loss_pips": {"type": "number", "min": 10, "max": 200},
                "max_trades_per_day": {"type": "number", "min": 1, "max": 50},
                "enabled_symbols": {"type": "string[]"},
                "indicators": {"type": "string[]"},
            },
            "locked": [
                "magic_number",
                "license_key",
                "server_url",
            ],
        }
    
    @pytest.mark.unit
    def test_valid_patch_applied(self, base_config, allowed_schema):
        """Valid patch should be applied."""
        patch = {"rsi_period": 21}
        
        result = validate_and_sanitize_config(
            base_config, patch, allowed_schema, [], 5
        )
        
        assert result["rsi_period"] == 21
        # Other values unchanged
        assert result["rsi_overbought"] == 70
    
    @pytest.mark.unit
    def test_multiple_valid_patches(self, base_config, allowed_schema):
        """Multiple valid patches should be applied."""
        patch = {
            "rsi_period": 21,
            "lot_size": 0.05,
            "take_profit_pips": 100,
        }
        
        result = validate_and_sanitize_config(
            base_config, patch, allowed_schema, [], 5
        )
        
        assert result["rsi_period"] == 21
        assert result["lot_size"] == 0.05
        assert result["take_profit_pips"] == 100
    
    @pytest.mark.unit
    def test_locked_param_rejected(self, base_config, allowed_schema):
        """Locked parameter should be rejected."""
        patch = {"magic_number": 999999}
        
        with pytest.raises(ParamValidationError, match="locked"):
            validate_and_sanitize_config(
                base_config, patch, allowed_schema, [], 5
            )
    
    @pytest.mark.unit
    def test_unknown_param_rejected(self, base_config, allowed_schema):
        """Unknown parameter should be rejected."""
        patch = {"unknown_param": "value"}
        
        with pytest.raises(ParamValidationError, match="not allowed"):
            validate_and_sanitize_config(
                base_config, patch, allowed_schema, [], 5
            )
    
    @pytest.mark.unit
    def test_min_value_enforced(self, base_config, allowed_schema):
        """Values below minimum should be rejected."""
        patch = {"rsi_period": 2}  # Min is 5
        
        with pytest.raises(ParamValidationError, match="below minimum"):
            validate_and_sanitize_config(
                base_config, patch, allowed_schema, [], 5
            )
    
    @pytest.mark.unit
    def test_max_value_enforced(self, base_config, allowed_schema):
        """Values above maximum should be rejected."""
        patch = {"rsi_period": 100}  # Max is 50
        
        with pytest.raises(ParamValidationError, match="above maximum"):
            validate_and_sanitize_config(
                base_config, patch, allowed_schema, [], 5
            )
    
    @pytest.mark.unit
    def test_invalid_number_rejected(self, base_config, allowed_schema):
        """Non-numeric value for number field should be rejected."""
        patch = {"rsi_period": "not a number"}
        
        with pytest.raises(ParamValidationError, match="Invalid number"):
            validate_and_sanitize_config(
                base_config, patch, allowed_schema, [], 5
            )
    
    @pytest.mark.unit
    def test_string_array_validated(self, base_config, allowed_schema):
        """String array should be validated."""
        patch = {"enabled_symbols": ["EURUSD", "GBPUSD", "USDJPY"]}
        
        result = validate_and_sanitize_config(
            base_config, patch, allowed_schema, [], 5
        )
        
        assert result["enabled_symbols"] == ["EURUSD", "GBPUSD", "USDJPY"]
    
    @pytest.mark.unit
    def test_non_array_for_array_rejected(self, base_config, allowed_schema):
        """Non-array value for array field should be rejected."""
        patch = {"enabled_symbols": "EURUSD"}  # Should be list
        
        with pytest.raises(ParamValidationError, match="Expected array"):
            validate_and_sanitize_config(
                base_config, patch, allowed_schema, [], 5
            )


class TestIndicatorValidation:
    """Tests for indicator addon validation."""
    
    @pytest.fixture
    def base_config(self):
        return {"indicators": [], "rsi_period": 14}
    
    @pytest.fixture
    def allowed_schema(self):
        return {
            "editable": {
                "indicators": {"type": "string[]"},
                "rsi_period": {"type": "number", "min": 5, "max": 50},
            },
            "locked": [],
        }
    
    @pytest.mark.unit
    def test_purchased_indicator_allowed(self, base_config, allowed_schema):
        """Purchased indicator should be allowed."""
        patch = {"indicators": ["RSI", "MACD"]}
        purchased = ["RSI", "MACD", "ADX"]
        
        result = validate_and_sanitize_config(
            base_config, patch, allowed_schema, purchased, 5
        )
        
        assert result["indicators"] == ["RSI", "MACD"]
    
    @pytest.mark.unit
    def test_unpurchased_indicator_rejected(self, base_config, allowed_schema):
        """Unpurchased indicator should be rejected."""
        patch = {"indicators": ["RSI", "VWAP"]}
        purchased = ["RSI", "MACD"]  # VWAP not purchased
        
        with pytest.raises(ParamValidationError, match="not purchased: VWAP"):
            validate_and_sanitize_config(
                base_config, patch, allowed_schema, purchased, 5
            )
    
    @pytest.mark.unit
    def test_max_indicators_enforced(self, base_config, allowed_schema):
        """Max indicators limit should be enforced."""
        patch = {"indicators": ["RSI", "MACD", "ADX", "EMA", "SMA", "VWAP"]}
        purchased = ["RSI", "MACD", "ADX", "EMA", "SMA", "VWAP"]
        max_ind = 5  # Only 5 allowed
        
        with pytest.raises(ParamValidationError, match="Too many indicators"):
            validate_and_sanitize_config(
                base_config, patch, allowed_schema, purchased, max_ind
            )
    
    @pytest.mark.unit
    def test_unlimited_indicators_for_vip(self, base_config, allowed_schema):
        """VIP users should have unlimited indicators."""
        patch = {"indicators": ["RSI", "MACD", "ADX", "EMA", "SMA", "VWAP", "BB"]}
        purchased = ["RSI", "MACD", "ADX", "EMA", "SMA", "VWAP", "BB"]
        max_ind = -1  # Unlimited
        
        result = validate_and_sanitize_config(
            base_config, patch, allowed_schema, purchased, max_ind
        )
        
        assert len(result["indicators"]) == 7


class TestConfigSignature:
    """Tests for configuration signing and verification."""
    
    @pytest.fixture
    def config(self):
        return {
            "rsi_period": 14,
            "lot_size": 0.01,
            "indicators": ["RSI"],
        }
    
    @pytest.fixture
    def secret(self):
        return "test-hmac-secret-key"
    
    @pytest.mark.unit
    def test_sign_config(self, config, secret):
        """Should generate signature for config."""
        signature = sign_robot_config(config, secret)
        
        assert signature is not None
        assert len(signature) == 64  # SHA256 hex
    
    @pytest.mark.unit
    def test_verify_valid_signature(self, config, secret):
        """Should verify valid signature."""
        signature = sign_robot_config(config, secret)
        
        is_valid = verify_robot_config_signature(config, signature, secret)
        
        assert is_valid is True
    
    @pytest.mark.unit
    def test_detect_tampered_config(self, config, secret):
        """Should detect tampering."""
        signature = sign_robot_config(config, secret)
        
        # Tamper with config
        config["rsi_period"] = 999
        
        is_valid = verify_robot_config_signature(config, signature, secret)
        
        assert is_valid is False
    
    @pytest.mark.unit
    def test_detect_wrong_secret(self, config, secret):
        """Should fail with wrong secret."""
        signature = sign_robot_config(config, secret)
        
        is_valid = verify_robot_config_signature(config, signature, "wrong-secret")
        
        assert is_valid is False
    
    @pytest.mark.unit
    def test_same_config_same_signature(self, config, secret):
        """Same config should produce same signature."""
        sig1 = sign_robot_config(config, secret)
        sig2 = sign_robot_config(config, secret)
        
        assert sig1 == sig2
    
    @pytest.mark.unit
    def test_different_config_different_signature(self, config, secret):
        """Different config should produce different signature."""
        sig1 = sign_robot_config(config, secret)
        
        config2 = {**config, "rsi_period": 21}
        sig2 = sign_robot_config(config2, secret)
        
        assert sig1 != sig2


class TestSecurityEdgeCases:
    """Security edge cases for param validation."""
    
    @pytest.fixture
    def allowed_schema(self):
        return {
            "editable": {
                "safe_param": {"type": "string"},
            },
            "locked": ["dangerous_param"],
        }
    
    @pytest.mark.security
    def test_path_traversal_blocked(self, allowed_schema):
        """Path traversal attempts should be blocked."""
        base = {"safe_param": "value", "nested": {"secret": "hidden"}}
        patch = {"nested.secret": "exposed"}  # Not in editable
        
        with pytest.raises(ParamValidationError, match="not allowed"):
            validate_and_sanitize_config(base, patch, allowed_schema, [], 5)
    
    @pytest.mark.security
    def test_proto_pollution_blocked(self, allowed_schema):
        """Prototype pollution attempts should be blocked."""
        base = {"safe_param": "value"}
        patch = {"__proto__": {"admin": True}}
        
        with pytest.raises(ParamValidationError, match="not allowed"):
            validate_and_sanitize_config(base, patch, allowed_schema, [], 5)
    
    @pytest.mark.security
    def test_constructor_pollution_blocked(self, allowed_schema):
        """Constructor pollution attempts should be blocked."""
        base = {"safe_param": "value"}
        patch = {"constructor": {"prototype": {"admin": True}}}
        
        with pytest.raises(ParamValidationError, match="not allowed"):
            validate_and_sanitize_config(base, patch, allowed_schema, [], 5)
    
    @pytest.mark.security
    def test_sql_injection_in_string(self, allowed_schema):
        """SQL injection in string values should be sanitized (stored as string)."""
        base = {"safe_param": "value"}
        patch = {"safe_param": "'; DROP TABLE users; --"}
        
        result = validate_and_sanitize_config(base, patch, allowed_schema, [], 5)
        
        # Should store as string (DB layer handles escaping)
        assert result["safe_param"] == "'; DROP TABLE users; --"
    
    @pytest.mark.security
    def test_very_long_value_allowed(self, allowed_schema):
        """Very long values should be allowed (length limits are elsewhere)."""
        base = {"safe_param": "value"}
        long_value = "A" * 10000
        patch = {"safe_param": long_value}
        
        result = validate_and_sanitize_config(base, patch, allowed_schema, [], 5)
        
        assert result["safe_param"] == long_value

