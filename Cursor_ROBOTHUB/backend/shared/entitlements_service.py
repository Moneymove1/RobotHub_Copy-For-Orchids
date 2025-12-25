"""
Entitlements Service
Manages user entitlements, permissions, and access control
"""
from typing import List, Optional, Dict, Any
from datetime import datetime
from enum import Enum
from functools import wraps
import logging

logger = logging.getLogger(__name__)


class EntitlementScope(str, Enum):
    """Available entitlement scopes"""
    SIGNALS = "signals"
    ROBOT = "robot"
    VIP = "vip"
    COMMUNITY = "community"
    TERMINAL = "terminal"
    SANDBOX = "sandbox"
    ADMIN = "admin"


class EntitlementStatus(str, Enum):
    """Entitlement status values"""
    ACTIVE = "active"
    INACTIVE = "inactive"
    REVOKED = "revoked"
    EXPIRED = "expired"


class EntitlementSource(str, Enum):
    """Source of entitlement"""
    SUBSCRIPTION = "subscription"
    ORDER = "order"
    ADMIN_GRANT = "admin_grant"


class EntitlementsService:
    """
    Service for managing user entitlements and permissions
    """
    
    def __init__(self, db_pool):
        self.db = db_pool
    
    async def get_user_entitlements(self, user_id: str) -> List[Dict[str, Any]]:
        """Get all active entitlements for a user"""
        query = """
            SELECT 
                id, scope, status, source, source_ref_id,
                starts_at, ends_at, limits_json, created_at
            FROM entitlements
            WHERE user_id = $1
                AND status = 'active'
                AND starts_at <= NOW()
                AND (ends_at IS NULL OR ends_at > NOW())
            ORDER BY created_at DESC
        """
        async with self.db.acquire() as conn:
            rows = await conn.fetch(query, user_id)
            return [dict(row) for row in rows]
    
    async def get_user_addons(self, user_id: str, addon_type: str = None) -> List[Dict[str, Any]]:
        """Get user's purchased addons"""
        query = """
            SELECT id, type, name, status, meta_json, created_at
            FROM user_addons
            WHERE user_id = $1 AND status = 'active'
        """
        params = [user_id]
        if addon_type:
            query += " AND type = $2"
            params.append(addon_type)
        
        async with self.db.acquire() as conn:
            rows = await conn.fetch(query, *params)
            return [dict(row) for row in rows]
    
    async def user_has_scope(self, user_id: str, scope: EntitlementScope) -> bool:
        """Check if user has a specific entitlement scope"""
        query = """
            SELECT EXISTS (
                SELECT 1 FROM entitlements
                WHERE user_id = $1
                    AND scope = $2
                    AND status = 'active'
                    AND starts_at <= NOW()
                    AND (ends_at IS NULL OR ends_at > NOW())
            ) as has_scope
        """
        async with self.db.acquire() as conn:
            result = await conn.fetchval(query, user_id, scope.value)
            return result
    
    async def user_has_any_scope(self, user_id: str, scopes: List[EntitlementScope]) -> bool:
        """Check if user has any of the specified scopes"""
        scope_values = [s.value for s in scopes]
        query = """
            SELECT EXISTS (
                SELECT 1 FROM entitlements
                WHERE user_id = $1
                    AND scope = ANY($2::entitlement_scope[])
                    AND status = 'active'
                    AND starts_at <= NOW()
                    AND (ends_at IS NULL OR ends_at > NOW())
            ) as has_scope
        """
        async with self.db.acquire() as conn:
            result = await conn.fetchval(query, user_id, scope_values)
            
            # VIP implies all scopes
            if not result:
                vip_check = await conn.fetchval("""
                    SELECT EXISTS (
                        SELECT 1 FROM entitlements
                        WHERE user_id = $1
                            AND scope = 'vip'
                            AND status = 'active'
                            AND starts_at <= NOW()
                            AND (ends_at IS NULL OR ends_at > NOW())
                    )
                """, user_id)
                return vip_check
            
            return result
    
    async def get_user_limits(self, user_id: str) -> Dict[str, Any]:
        """Get merged limits from all user entitlements"""
        query = """
            SELECT limits_json FROM entitlements
            WHERE user_id = $1
                AND status = 'active'
                AND starts_at <= NOW()
                AND (ends_at IS NULL OR ends_at > NOW())
        """
        async with self.db.acquire() as conn:
            rows = await conn.fetch(query, user_id)
            
            # Merge all limits
            merged = {}
            for row in rows:
                if row['limits_json']:
                    merged.update(row['limits_json'])
            
            # Set defaults
            return {
                'maxRobots': merged.get('maxRobots', 1),
                'maxIndicators': merged.get('maxIndicators', 3),
                'canMultiSymbol': merged.get('canMultiSymbol', False),
                'canAccessTerminal': merged.get('canAccessTerminal', False),
                'canAccessSandbox': merged.get('canAccessSandbox', False),
                **merged
            }
    
    async def get_user_capabilities(self, user_id: str) -> Dict[str, Any]:
        """Get full capabilities for a user (for frontend)"""
        entitlements = await self.get_user_entitlements(user_id)
        addons = await self.get_user_addons(user_id, 'indicator')
        limits = await self.get_user_limits(user_id)
        
        scopes = {e['scope'] for e in entitlements}
        is_vip = 'vip' in scopes
        
        purchased_indicators = [a['name'] for a in addons]
        
        return {
            'scopes': list(scopes),
            'canViewSignals': is_vip or 'signals' in scopes,
            'canUseRobot': is_vip or 'robot' in scopes,
            'canUseTerminal': is_vip or 'terminal' in scopes or 'robot' in scopes,
            'canAccessCommunity': is_vip or 'community' in scopes or 'signals' in scopes or 'robot' in scopes,
            'canAccessSandbox': is_vip or 'sandbox' in scopes,
            'isAdmin': 'admin' in scopes,
            'isVIP': is_vip,
            'maxRobots': limits['maxRobots'],
            'maxIndicators': limits['maxIndicators'],
            'purchasedIndicators': purchased_indicators,
            'limits': limits,
        }
    
    async def grant_entitlement(
        self,
        user_id: str,
        scope: EntitlementScope,
        source: EntitlementSource,
        source_ref_id: str = None,
        limits_json: Dict = None,
        ends_at: datetime = None,
        granted_by: str = None
    ) -> Dict[str, Any]:
        """Grant an entitlement to a user"""
        query = """
            INSERT INTO entitlements (
                user_id, scope, status, source, source_ref_id,
                starts_at, ends_at, limits_json
            ) VALUES ($1, $2, 'active', $3, $4, NOW(), $5, $6)
            RETURNING id, scope, status, starts_at, ends_at, limits_json
        """
        async with self.db.acquire() as conn:
            row = await conn.fetchrow(
                query, user_id, scope.value, source.value,
                source_ref_id, ends_at, limits_json or {}
            )
            
            # Audit log
            await self._log_audit(
                conn, granted_by, 'ENTITLEMENT_GRANT',
                'entitlement', row['id'],
                {'user_id': user_id, 'scope': scope.value}
            )
            
            logger.info(f"Granted {scope.value} entitlement to user {user_id}")
            return dict(row)
    
    async def revoke_entitlement(
        self,
        entitlement_id: str,
        revoked_by: str = None
    ) -> bool:
        """Revoke an entitlement"""
        query = """
            UPDATE entitlements
            SET status = 'revoked', updated_at = NOW()
            WHERE id = $1
            RETURNING user_id, scope
        """
        async with self.db.acquire() as conn:
            row = await conn.fetchrow(query, entitlement_id)
            
            if row:
                await self._log_audit(
                    conn, revoked_by, 'ENTITLEMENT_REVOKE',
                    'entitlement', entitlement_id,
                    {'user_id': row['user_id'], 'scope': row['scope']}
                )
                logger.info(f"Revoked entitlement {entitlement_id}")
                return True
            return False
    
    async def check_indicator_access(self, user_id: str, indicator_name: str) -> bool:
        """Check if user has access to a specific indicator"""
        # Get robot definition for base indicators
        base_indicators_query = """
            SELECT allowed_params_json->'indicators'->'baseIncluded' as base
            FROM robot_definitions
            WHERE active = true
            LIMIT 1
        """
        async with self.db.acquire() as conn:
            base = await conn.fetchval(base_indicators_query)
            if base and indicator_name in base:
                return True
            
            # Check purchased addons
            addon_query = """
                SELECT EXISTS (
                    SELECT 1 FROM user_addons
                    WHERE user_id = $1
                        AND type = 'indicator'
                        AND name = $2
                        AND status = 'active'
                )
            """
            return await conn.fetchval(addon_query, user_id, indicator_name)
    
    async def _log_audit(
        self,
        conn,
        actor_user_id: str,
        action: str,
        target_type: str,
        target_id: str,
        payload: Dict = None
    ):
        """Log an audit entry"""
        await conn.execute("""
            INSERT INTO audit_logs (actor_user_id, action, target_type, target_id, payload_json)
            VALUES ($1, $2, $3, $4, $5)
        """, actor_user_id, action, target_type, target_id, payload or {})


def require_entitlement(*scopes: EntitlementScope):
    """Decorator to require entitlement for route handlers"""
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            # This is a placeholder - actual implementation depends on framework
            # For FastAPI, you'd use Depends() with a custom dependency
            return await func(*args, **kwargs)
        
        wrapper._required_scopes = scopes
        return wrapper
    return decorator


# FastAPI Dependency for entitlement checking
class EntitlementChecker:
    """FastAPI dependency for checking entitlements"""
    
    def __init__(self, required_scopes: List[EntitlementScope]):
        self.required_scopes = required_scopes
    
    async def __call__(
        self,
        current_user: Dict = None,  # Depends(get_current_user)
        entitlements_service: EntitlementsService = None  # Depends(get_entitlements_service)
    ):
        if not current_user:
            from fastapi import HTTPException
            raise HTTPException(status_code=401, detail="Not authenticated")
        
        # Admin bypass
        if current_user.get('role') in ('admin', 'super_admin'):
            return True
        
        user_id = current_user['id']
        has_access = await entitlements_service.user_has_any_scope(user_id, self.required_scopes)
        
        if not has_access:
            from fastapi import HTTPException
            raise HTTPException(
                status_code=403,
                detail=f"Requires one of: {[s.value for s in self.required_scopes]}"
            )
        
        return True


# Shorthand dependencies
RequireSignals = EntitlementChecker([EntitlementScope.SIGNALS, EntitlementScope.VIP])
RequireRobot = EntitlementChecker([EntitlementScope.ROBOT, EntitlementScope.VIP])
RequireTerminal = EntitlementChecker([EntitlementScope.TERMINAL, EntitlementScope.ROBOT, EntitlementScope.VIP])
RequireVIP = EntitlementChecker([EntitlementScope.VIP])
RequireAdmin = EntitlementChecker([EntitlementScope.ADMIN])

