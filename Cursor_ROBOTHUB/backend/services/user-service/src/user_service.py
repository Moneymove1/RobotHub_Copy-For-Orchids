"""
User Service - User Management
Handles user CRUD operations, profiles, and preferences
"""
import logging
from typing import Dict, Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))
from shared.cache_decorator import cache_result

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class UserService:
    """Service for managing users"""
    
    def __init__(self, db_session: AsyncSession, redis_client=None):
        self.db_session = db_session
        self.redis_client = redis_client
    
    async def get_user(self, user_id: str) -> Optional[Dict]:
        """Get user by ID (with caching)"""
        # Use caching decorator if redis_client is available
        if self.redis_client:
            return await self._get_user_cached(user_id)
        else:
            return await self._get_user_from_db(user_id)
    
    @cache_result(ttl=300, key_prefix="user", redis_client=None)  # Will be set dynamically
    async def _get_user_cached(self, user_id: str) -> Optional[Dict]:
        """Get user with caching"""
        return await self._get_user_from_db(user_id)
    
    async def _get_user_from_db(self, user_id: str) -> Optional[Dict]:
        """Get user from database"""
        try:
            query = text("""
                SELECT id, email, first_name, last_name, phone, country_code,
                       status, email_verified, two_factor_enabled, created_at, last_login
                FROM users
                WHERE id = :user_id AND deleted_at IS NULL
            """)
            
            result = await self.db_session.execute(query, {'user_id': user_id})
            row = result.fetchone()
            
            if not row:
                return None
            
            return {
                'id': str(row.id),
                'email': row.email,
                'first_name': row.first_name,
                'last_name': row.last_name,
                'phone': row.phone,
                'country_code': row.country_code,
                'status': row.status,
                'email_verified': row.email_verified,
                'two_factor_enabled': row.two_factor_enabled,
                'created_at': row.created_at.isoformat() if row.created_at else None,
                'last_login': row.last_login.isoformat() if row.last_login else None,
            }
        except Exception as e:
            logger.error(f"Error getting user {user_id}: {e}")
            return None
    
    async def get_user_profile(self, user_id: str) -> Optional[Dict]:
        """Get user profile (with caching)"""
        try:
            # Try cache first
            if self.redis_client:
                cache_key = f"user_profile:{user_id}"
                try:
                    import json
                    cached = await self.redis_client.get(cache_key)
                    if cached:
                        return json.loads(cached)
                except Exception:
                    pass
            
            query = text("""
                SELECT up.*, u.email
                FROM user_profiles up
                JOIN users u ON up.user_id = u.id
                WHERE up.user_id = :user_id
            """)
            
            result = await self.db_session.execute(query, {'user_id': user_id})
            row = result.fetchone()
            
            if not row:
                return None
            
            profile = {
                'user_id': str(row.user_id),
                'email': row.email,
                'date_of_birth': row.date_of_birth.isoformat() if row.date_of_birth else None,
                'address_line1': row.address_line1,
                'address_line2': row.address_line2,
                'city': row.city,
                'state': row.state,
                'postal_code': row.postal_code,
                'country': row.country,
                'kyc_status': row.kyc_status,
                'trading_experience': row.trading_experience,
                'risk_tolerance': row.risk_tolerance,
            }
            
            # Cache for 5 minutes
            if self.redis_client:
                try:
                    import json
                    await self.redis_client.setex(cache_key, 300, json.dumps(profile, default=str))
                except Exception:
                    pass
            
            return profile
        except Exception as e:
            logger.error(f"Error getting user profile {user_id}: {e}")
            return None
    
    async def get_user_preferences(self, user_id: str) -> Dict:
        """Get user preferences (with caching)"""
        try:
            # Try cache first
            if self.redis_client:
                cache_key = f"user_preferences:{user_id}"
                try:
                    import json
                    cached = await self.redis_client.get(cache_key)
                    if cached:
                        return json.loads(cached)
                except Exception:
                    pass
            
            query = text("""
                SELECT * FROM user_preferences
                WHERE user_id = :user_id
            """)
            
            result = await self.db_session.execute(query, {'user_id': user_id})
            row = result.fetchone()
            
            if not row:
                # Return default preferences
                return self._get_default_preferences()
            
            prefs = {
                'user_id': str(row.user_id),
                'theme': row.theme,
                'notifications_email': row.notifications_email,
                'notifications_push': row.notifications_push,
                'notifications_sms': row.notifications_sms,
                'notifications_trade': row.notifications_trade,
                'notifications_signal': row.notifications_signal,
                'notifications_system': row.notifications_system,
                'email_digest_frequency': row.email_digest_frequency,
                'default_chart_type': row.default_chart_type,
                'default_timeframe': row.default_timeframe,
                'default_currency': row.default_currency,
                'auto_logout_minutes': row.auto_logout_minutes,
            }
            
            # Cache for 5 minutes
            if self.redis_client:
                try:
                    import json
                    await self.redis_client.setex(cache_key, 300, json.dumps(prefs, default=str))
                except Exception:
                    pass
            
            return prefs
        except Exception as e:
            logger.error(f"Error getting user preferences {user_id}: {e}")
            return self._get_default_preferences()
    
    def _get_default_preferences(self) -> Dict:
        """Get default user preferences"""
        return {
            'theme': 'light',
            'notifications_email': True,
            'notifications_push': True,
            'notifications_sms': False,
            'notifications_trade': True,
            'notifications_signal': True,
            'notifications_system': True,
            'email_digest_frequency': 'daily',
            'default_chart_type': 'candlestick',
            'default_timeframe': '1D',
            'default_currency': 'USD',
            'auto_logout_minutes': 30,
        }
    
    async def update_user(self, user_id: str, update_data: Dict) -> Dict:
        """Update user information"""
        try:
            allowed_fields = ['first_name', 'last_name', 'phone', 'country_code']
            update_fields = []
            values = {'user_id': user_id}
            
            for field in allowed_fields:
                if field in update_data:
                    update_fields.append(f"{field} = :{field}")
                    values[field] = update_data[field]
            
            if not update_fields:
                return {'success': False, 'error': 'No valid fields to update'}
            
            query = text(f"""
                UPDATE users
                SET {', '.join(update_fields)}, updated_at = NOW()
                WHERE id = :user_id AND deleted_at IS NULL
            """)
            
            await self.db_session.execute(query, values)
            await self.db_session.commit()
            
            # Invalidate cache
            if self.redis_client:
                try:
                    await self.redis_client.delete(f"user:{user_id}")
                except Exception:
                    pass
            
            return {'success': True, 'message': 'User updated'}
        except Exception as e:
            await self.db_session.rollback()
            logger.error(f"Error updating user {user_id}: {e}")
            return {'success': False, 'error': str(e)}
    
    async def search_users(self, query: str, limit: int = 20, offset: int = 0) -> List[Dict]:
        """Search users by email or name"""
        try:
            search_query = text("""
                SELECT id, email, first_name, last_name, status, created_at
                FROM users
                WHERE (email ILIKE :search OR first_name ILIKE :search OR last_name ILIKE :search)
                AND deleted_at IS NULL
                ORDER BY created_at DESC
                LIMIT :limit OFFSET :offset
            """)
            
            result = await self.db_session.execute(search_query, {
                'search': f'%{query}%',
                'limit': limit,
                'offset': offset
            })
            
            users = []
            for row in result.fetchall():
                users.append({
                    'id': str(row.id),
                    'email': row.email,
                    'first_name': row.first_name,
                    'last_name': row.last_name,
                    'status': row.status,
                    'created_at': row.created_at.isoformat() if row.created_at else None,
                })
            
            return users
        except Exception as e:
            logger.error(f"Error searching users: {e}")
            return []
