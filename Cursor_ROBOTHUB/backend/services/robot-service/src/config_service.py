"""
Robot Configuration Service
Manages robot configurations with whitelist validation and HMAC signing
"""
from typing import Dict, Any, List, Optional
from datetime import datetime
import hashlib
import hmac
import json
import os
import logging
import copy

logger = logging.getLogger(__name__)

# Config signing secret (should be in env/vault)
CONFIG_SIGNING_SECRET = os.getenv("ROBOT_CONFIG_SIGNING_SECRET", "your-secret-key-here")


class ConfigValidationError(Exception):
    """Raised when config validation fails"""
    def __init__(self, message: str, field: str = None):
        self.message = message
        self.field = field
        super().__init__(message)


class IndicatorAccessError(Exception):
    """Raised when user doesn't have access to an indicator"""
    def __init__(self, indicator: str):
        self.indicator = indicator
        super().__init__(f"Indicator not purchased: {indicator}")


class LimitExceededError(Exception):
    """Raised when a limit is exceeded"""
    def __init__(self, limit_name: str, max_value: int):
        self.limit_name = limit_name
        self.max_value = max_value
        super().__init__(f"{limit_name} limit exceeded (max: {max_value})")


def canonical_json(obj: Any) -> str:
    """Create a canonical JSON string for hashing"""
    if obj is None or isinstance(obj, (bool, int, float, str)):
        return json.dumps(obj, sort_keys=True)
    
    if isinstance(obj, list):
        return '[' + ','.join(canonical_json(item) for item in obj) + ']'
    
    if isinstance(obj, dict):
        sorted_keys = sorted(obj.keys())
        pairs = ','.join(
            f'"{k}":{canonical_json(obj[k])}' for k in sorted_keys
        )
        return '{' + pairs + '}'
    
    return json.dumps(obj, sort_keys=True)


def hash_config(config: Dict[str, Any]) -> str:
    """Create SHA256 hash of config"""
    canonical = canonical_json(config)
    return hashlib.sha256(canonical.encode()).hexdigest()


def sign_config(config_hash: str) -> str:
    """Create HMAC signature for config hash"""
    return hmac.new(
        CONFIG_SIGNING_SECRET.encode(),
        config_hash.encode(),
        hashlib.sha256
    ).hexdigest()


def verify_config_signature(config: Dict[str, Any], signature: str) -> bool:
    """Verify config signature"""
    config_hash = hash_config(config)
    expected_sig = sign_config(config_hash)
    return hmac.compare_digest(signature, expected_sig)


def validate_number(value: Any, spec: Dict[str, Any], field_name: str) -> float:
    """Validate a number field"""
    if not isinstance(value, (int, float)):
        raise ConfigValidationError(f"{field_name} must be a number", field_name)
    
    if 'min' in spec and value < spec['min']:
        raise ConfigValidationError(
            f"{field_name} must be >= {spec['min']}",
            field_name
        )
    
    if 'max' in spec and value > spec['max']:
        raise ConfigValidationError(
            f"{field_name} must be <= {spec['max']}",
            field_name
        )
    
    return float(value)


def validate_int(value: Any, spec: Dict[str, Any], field_name: str) -> int:
    """Validate an integer field"""
    if not isinstance(value, (int, float)) or (isinstance(value, float) and not value.is_integer()):
        raise ConfigValidationError(f"{field_name} must be an integer", field_name)
    
    value = int(value)
    
    if 'min' in spec and value < spec['min']:
        raise ConfigValidationError(
            f"{field_name} must be >= {spec['min']}",
            field_name
        )
    
    if 'max' in spec and value > spec['max']:
        raise ConfigValidationError(
            f"{field_name} must be <= {spec['max']}",
            field_name
        )
    
    return value


def validate_enum(value: Any, spec: Dict[str, Any], field_name: str) -> str:
    """Validate an enum field"""
    if not isinstance(value, str):
        raise ConfigValidationError(f"{field_name} must be a string", field_name)
    
    allowed_values = spec.get('values', [])
    if value not in allowed_values:
        raise ConfigValidationError(
            f"{field_name} must be one of: {allowed_values}",
            field_name
        )
    
    return value


def validate_boolean(value: Any, field_name: str) -> bool:
    """Validate a boolean field"""
    if not isinstance(value, bool):
        raise ConfigValidationError(f"{field_name} must be a boolean", field_name)
    return value


def validate_string(value: Any, spec: Dict[str, Any], field_name: str) -> str:
    """Validate a string field"""
    if not isinstance(value, str):
        raise ConfigValidationError(f"{field_name} must be a string", field_name)
    
    if 'maxLen' in spec and len(value) > spec['maxLen']:
        raise ConfigValidationError(
            f"{field_name} exceeds max length of {spec['maxLen']}",
            field_name
        )
    
    return value


def sanitize_and_validate_config(
    base_config: Dict[str, Any],
    user_patch: Dict[str, Any],
    allowed_params: Dict[str, Any],
    purchased_indicators: List[str],
    max_indicators: int
) -> Dict[str, Any]:
    """
    Sanitize and validate user config patch against whitelist.
    Returns the new validated config.
    """
    if not user_patch or not isinstance(user_patch, dict):
        raise ConfigValidationError("Invalid config payload")
    
    # Start with a copy of base config
    next_config = copy.deepcopy(base_config)
    
    # Get whitelist definitions
    editable = allowed_params.get('editable', {})
    locked = allowed_params.get('locked', [])
    indicators_spec = allowed_params.get('indicators', {})
    
    # Check for locked fields in patch
    for locked_field in locked:
        if locked_field in user_patch:
            raise ConfigValidationError(
                f"Field '{locked_field}' is locked and cannot be modified",
                locked_field
            )
    
    # Process each editable field in the patch
    for field_name, spec in editable.items():
        if field_name not in user_patch:
            continue
        
        value = user_patch[field_name]
        field_type = spec.get('type', 'string')
        
        # Validate based on type
        if field_type == 'number':
            next_config[field_name] = validate_number(value, spec, field_name)
        elif field_type == 'int':
            next_config[field_name] = validate_int(value, spec, field_name)
        elif field_type == 'enum':
            next_config[field_name] = validate_enum(value, spec, field_name)
        elif field_type == 'boolean':
            next_config[field_name] = validate_boolean(value, field_name)
        elif field_type == 'string':
            next_config[field_name] = validate_string(value, spec, field_name)
        else:
            logger.warning(f"Unknown field type: {field_type} for {field_name}")
    
    # Handle indicators specially
    if 'indicators' in user_patch and indicators_spec:
        requested = user_patch['indicators']
        
        if not isinstance(requested, list):
            raise ConfigValidationError("indicators must be an array", "indicators")
        
        base_included = indicators_spec.get('baseIncluded', [])
        optional = indicators_spec.get('optional', [])
        all_valid = base_included + optional
        
        # Validate each requested indicator
        for ind in requested:
            if ind not in all_valid:
                raise ConfigValidationError(f"Unknown indicator: {ind}", "indicators")
        
        # Check optional indicators are purchased
        for ind in requested:
            if ind not in base_included and ind not in purchased_indicators:
                raise IndicatorAccessError(ind)
        
        # Check limit
        if len(requested) > max_indicators:
            raise LimitExceededError("indicators", max_indicators)
        
        next_config['indicators'] = requested
    
    return next_config


class RobotConfigService:
    """Service for managing robot configurations"""
    
    def __init__(self, db_pool, entitlements_service):
        self.db = db_pool
        self.entitlements = entitlements_service
    
    async def get_user_robot(self, user_id: str, user_robot_id: str) -> Optional[Dict]:
        """Get a user's robot with definition"""
        async with self.db.acquire() as conn:
            row = await conn.fetchrow("""
                SELECT ur.*, rd.code as robot_code, rd.name as robot_name,
                       rd.default_config_json, rd.allowed_params_json
                FROM user_robots ur
                JOIN robot_definitions rd ON rd.id = ur.robot_definition_id
                WHERE ur.id = $1 AND ur.user_id = $2
            """, user_robot_id, user_id)
            
            return dict(row) if row else None
    
    async def get_active_config(self, user_id: str, user_robot_id: str) -> Dict[str, Any]:
        """Get the active configuration for a robot"""
        robot = await self.get_user_robot(user_id, user_robot_id)
        if not robot:
            raise ValueError("Robot not found")
        
        async with self.db.acquire() as conn:
            active = await conn.fetchrow("""
                SELECT id, version, config_json, config_hash, signed_payload, created_at
                FROM robot_config_versions
                WHERE user_robot_id = $1 AND active = true
                ORDER BY version DESC
                LIMIT 1
            """, user_robot_id)
            
            if active:
                return {
                    'user_robot_id': user_robot_id,
                    'robot_code': robot['robot_code'],
                    'version': active['version'],
                    'config': active['config_json'],
                    'config_hash': active['config_hash'],
                    'config_sig': active['signed_payload'],
                    'source': f"version:{active['version']}",
                }
            
            # No active config, use default
            default_config = robot['default_config_json']
            config_hash = hash_config(default_config)
            
            return {
                'user_robot_id': user_robot_id,
                'robot_code': robot['robot_code'],
                'version': 0,
                'config': default_config,
                'config_hash': config_hash,
                'config_sig': sign_config(config_hash),
                'source': 'base',
            }
    
    async def get_config_versions(self, user_id: str, user_robot_id: str) -> List[Dict]:
        """List all config versions for a robot"""
        robot = await self.get_user_robot(user_id, user_robot_id)
        if not robot:
            raise ValueError("Robot not found")
        
        async with self.db.acquire() as conn:
            rows = await conn.fetch("""
                SELECT id, version, active, config_hash, created_at, created_by_user_id
                FROM robot_config_versions
                WHERE user_robot_id = $1
                ORDER BY version DESC
            """, user_robot_id)
            
            return [dict(row) for row in rows]
    
    async def create_config_version(
        self,
        user_id: str,
        user_robot_id: str,
        patch: Dict[str, Any],
        activate_now: bool = True
    ) -> Dict[str, Any]:
        """Create a new config version"""
        robot = await self.get_user_robot(user_id, user_robot_id)
        if not robot:
            raise ValueError("Robot not found")
        
        # Get current config as base
        current = await self.get_active_config(user_id, user_robot_id)
        base_config = current['config']
        
        # Get allowed params
        allowed_params = robot['allowed_params_json']
        if not allowed_params or 'editable' not in allowed_params:
            raise ValueError("Robot definition missing allowed_params_json")
        
        # Get user's limits and purchased indicators
        limits = await self.entitlements.get_user_limits(user_id)
        max_indicators = limits.get('maxIndicators', 3)
        
        addons = await self.entitlements.get_user_addons(user_id, 'indicator')
        purchased_indicators = [a['name'] for a in addons]
        
        # Validate and sanitize
        new_config = sanitize_and_validate_config(
            base_config=base_config,
            user_patch=patch,
            allowed_params=allowed_params,
            purchased_indicators=purchased_indicators,
            max_indicators=max_indicators
        )
        
        # Hash and sign
        config_hash = hash_config(new_config)
        config_sig = sign_config(config_hash)
        
        async with self.db.acquire() as conn:
            async with conn.transaction():
                # Get next version number
                last = await conn.fetchval("""
                    SELECT MAX(version) FROM robot_config_versions
                    WHERE user_robot_id = $1
                """, user_robot_id)
                next_version = (last or 0) + 1
                
                # Deactivate previous if activating now
                if activate_now:
                    await conn.execute("""
                        UPDATE robot_config_versions
                        SET active = false
                        WHERE user_robot_id = $1 AND active = true
                    """, user_robot_id)
                
                # Create new version
                row = await conn.fetchrow("""
                    INSERT INTO robot_config_versions (
                        user_robot_id, version, config_json, config_hash,
                        signed_payload, created_by_user_id, active
                    ) VALUES ($1, $2, $3, $4, $5, $6, $7)
                    RETURNING id, version, active, created_at
                """, user_robot_id, next_version, new_config, config_hash,
                    config_sig, user_id, activate_now)
                
                # Audit log
                await conn.execute("""
                    INSERT INTO audit_logs (actor_user_id, action, target_type, target_id, payload_json)
                    VALUES ($1, 'ROBOT_CONFIG_CREATE', 'robot_config_version', $2, $3)
                """, user_id, row['id'], {'version': next_version, 'activated': activate_now})
                
                logger.info(f"Created config version {next_version} for robot {user_robot_id}")
                
                return {
                    'id': row['id'],
                    'version': row['version'],
                    'active': row['active'],
                    'config_hash': config_hash,
                    'config_sig': config_sig,
                    'created_at': row['created_at'],
                }
    
    async def activate_version(
        self,
        user_id: str,
        user_robot_id: str,
        version_id: str
    ) -> bool:
        """Activate a specific config version"""
        robot = await self.get_user_robot(user_id, user_robot_id)
        if not robot:
            raise ValueError("Robot not found")
        
        async with self.db.acquire() as conn:
            # Verify version exists
            version = await conn.fetchrow("""
                SELECT id, version FROM robot_config_versions
                WHERE id = $1 AND user_robot_id = $2
            """, version_id, user_robot_id)
            
            if not version:
                raise ValueError("Version not found")
            
            async with conn.transaction():
                # Deactivate all
                await conn.execute("""
                    UPDATE robot_config_versions
                    SET active = false
                    WHERE user_robot_id = $1
                """, user_robot_id)
                
                # Activate target
                await conn.execute("""
                    UPDATE robot_config_versions
                    SET active = true
                    WHERE id = $1
                """, version_id)
                
                # Audit log
                await conn.execute("""
                    INSERT INTO audit_logs (actor_user_id, action, target_type, target_id, payload_json)
                    VALUES ($1, 'ROBOT_CONFIG_ACTIVATE', 'robot_config_version', $2, $3)
                """, user_id, version_id, {'version': version['version']})
            
            return True

