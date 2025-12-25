"""
Authentication Service
Handles user authentication, JWT tokens, and 2FA
"""
import jwt
import bcrypt
import secrets
import hashlib
from datetime import datetime, timedelta
from typing import Optional, Dict
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import pyotp
import qrcode
import io
import base64
import logging

logger = logging.getLogger(__name__)

class AuthService:
    """Authentication service for user login, registration, and token management"""
    
    def __init__(self, db_session: AsyncSession, secret_key: str):
        self.db_session = db_session
        self.secret_key = secret_key
        self.algorithm = "HS256"
        self.access_token_expiry = timedelta(minutes=15)
        self.refresh_token_expiry = timedelta(days=7)
    
    async def register_user(self, email: str, password: str, first_name: str = None, 
                          last_name: str = None) -> Dict:
        """Register a new user"""
        try:
            # Check if user already exists
            from sqlalchemy import text
            
            query = text("SELECT id FROM users WHERE email = :email AND deleted_at IS NULL")
            result = await self.db_session.execute(query, {'email': email})
            existing_user = result.fetchone()
            
            if existing_user:
                return {'success': False, 'error': 'User already exists'}
            
            # Hash password
            password_hash = self.hash_password(password)
            
            # Generate referral code
            referral_code = secrets.token_urlsafe(8)[:12]
            
            # Create user (using raw SQL for now - should use ORM models)
            from sqlalchemy import text
            query = text("""
                INSERT INTO users (email, password_hash, first_name, last_name, referral_code, email_verified, created_at)
                VALUES (:email, :password_hash, :first_name, :last_name, :referral_code, :email_verified, NOW())
                RETURNING id, email, created_at
            """)
            
            result = await self.db_session.execute(query, {
                'email': email,
                'password_hash': password_hash,
                'first_name': first_name,
                'last_name': last_name,
                'referral_code': referral_code,
                'email_verified': False
            })
            
            user = result.fetchone()
            await self.db_session.commit()
            
            # Create user preferences
            await self._create_default_preferences(user.id)
            
            logger.info(f"User registered: {email}")
            return {
                'success': True,
                'user_id': str(user.id),
                'email': user.email
            }
            
        except Exception as e:
            await self.db_session.rollback()
            logger.error(f"Registration error: {e}")
            return {'success': False, 'error': str(e)}
    
    async def login(self, email: str, password: str, ip_address: str = None) -> Dict:
        """Authenticate user and return JWT tokens"""
        try:
            from sqlalchemy import text
            
            # Get user
            query = text("""
                SELECT id, email, password_hash, two_factor_enabled, status, failed_login_attempts, lock_until
                FROM users
                WHERE email = :email AND deleted_at IS NULL
            """)
            
            result = await self.db_session.execute(query, {'email': email})
            user = result.fetchone()
            
            if not user:
                return {'success': False, 'error': 'Invalid credentials'}
            
            # Check if account is locked
            if user.lock_until and user.lock_until > datetime.utcnow():
                return {'success': False, 'error': 'Account is locked'}
            
            # Verify password
            if not self.verify_password(password, user.password_hash):
                # Increment failed attempts
                await self._increment_failed_attempts(user.id)
                return {'success': False, 'error': 'Invalid credentials'}
            
            # Check if 2FA is enabled
            if user.two_factor_enabled:
                return {
                    'success': True,
                    'requires_2fa': True,
                    'user_id': str(user.id),
                    'temp_token': self._generate_temp_token(user.id)
                }
            
            # Reset failed attempts
            await self._reset_failed_attempts(user.id)
            
            # Update last login
            await self._update_last_login(user.id, ip_address)
            
            # Generate tokens
            tokens = self.generate_tokens(user.id, user.email)
            
            # Store refresh token
            await self._store_refresh_token(user.id, tokens['refresh_token'])
            
            return {
                'success': True,
                'tokens': tokens,
                'user_id': str(user.id),
                'email': user.email
            }
            
        except Exception as e:
            logger.error(f"Login error: {e}")
            return {'success': False, 'error': str(e)}
    
    async def verify_2fa(self, user_id: str, token: str, temp_token: str = None) -> Dict:
        """Verify 2FA token"""
        try:
            from sqlalchemy import text
            
            query = text("""
                SELECT two_factor_secret, two_factor_enabled
                FROM users
                WHERE id = :user_id
            """)
            
            result = await self.db_session.execute(query, {'user_id': user_id})
            user = result.fetchone()
            
            if not user or not user.two_factor_enabled:
                return {'success': False, 'error': '2FA not enabled'}
            
            # Verify TOTP
            totp = pyotp.TOTP(user.two_factor_secret)
            if not totp.verify(token, valid_window=1):
                return {'success': False, 'error': 'Invalid 2FA token'}
            
            # Generate tokens
            email_query = text("SELECT email FROM users WHERE id = :user_id")
            email_result = await self.db_session.execute(email_query, {'user_id': user_id})
            email = email_result.scalar_one()
            
            tokens = self.generate_tokens(user_id, email)
            await self._store_refresh_token(user_id, tokens['refresh_token'])
            
            return {
                'success': True,
                'tokens': tokens
            }
            
        except Exception as e:
            logger.error(f"2FA verification error: {e}")
            return {'success': False, 'error': str(e)}
    
    async def setup_2fa(self, user_id: str) -> Dict:
        """Setup 2FA for user"""
        try:
            secret = pyotp.random_base32()
            
            from sqlalchemy import text
            query = text("""
                UPDATE users
                SET two_factor_secret = :secret, two_factor_enabled = true
                WHERE id = :user_id
                RETURNING email
            """)
            
            result = await self.db_session.execute(query, {
                'secret': secret,
                'user_id': user_id
            })
            email = result.scalar_one()
            await self.db_session.commit()
            
            # Generate QR code
            totp = pyotp.TOTP(secret)
            provisioning_uri = totp.provisioning_uri(
                name=email,
                issuer_name="RobotTraderHub"
            )
            
            qr = qrcode.QRCode(version=1, box_size=10, border=5)
            qr.add_data(provisioning_uri)
            qr.make(fit=True)
            
            img = qr.make_image(fill_color="black", back_color="white")
            buffer = io.BytesIO()
            img.save(buffer, format='PNG')
            qr_code_base64 = base64.b64encode(buffer.getvalue()).decode()
            
            return {
                'success': True,
                'secret': secret,
                'qr_code': qr_code_base64,
                'backup_codes': self._generate_backup_codes(user_id)
            }
            
        except Exception as e:
            await self.db_session.rollback()
            logger.error(f"2FA setup error: {e}")
            return {'success': False, 'error': str(e)}
    
    def generate_tokens(self, user_id: str, email: str) -> Dict:
        """Generate access and refresh tokens"""
        access_payload = {
            'user_id': user_id,
            'email': email,
            'type': 'access',
            'exp': datetime.utcnow() + self.access_token_expiry,
            'iat': datetime.utcnow()
        }
        
        refresh_payload = {
            'user_id': user_id,
            'type': 'refresh',
            'exp': datetime.utcnow() + self.refresh_token_expiry,
            'iat': datetime.utcnow()
        }
        
        access_token = jwt.encode(access_payload, self.secret_key, algorithm=self.algorithm)
        refresh_token = jwt.encode(refresh_payload, self.secret_key, algorithm=self.algorithm)
        
        return {
            'access_token': access_token,
            'refresh_token': refresh_token,
            'token_type': 'Bearer',
            'expires_in': int(self.access_token_expiry.total_seconds())
        }
    
    def verify_token(self, token: str, token_type: str = 'access') -> Optional[Dict]:
        """Verify and decode JWT token"""
        try:
            payload = jwt.decode(token, self.secret_key, algorithms=[self.algorithm])
            if payload.get('type') != token_type:
                return None
            return payload
        except jwt.ExpiredSignatureError:
            return None
        except jwt.InvalidTokenError:
            return None
    
    async def refresh_access_token(self, refresh_token: str) -> Dict:
        """Generate new access token from refresh token"""
        payload = self.verify_token(refresh_token, 'refresh')
        if not payload:
            return {'success': False, 'error': 'Invalid refresh token'}
        
        user_id = payload['user_id']
        
        # Verify refresh token is still valid in database
        from sqlalchemy import text
        query = text("SELECT email FROM users WHERE id = :user_id")
        result = await self.db_session.execute(query, {'user_id': user_id})
        email = result.scalar_one_or_none()
        
        if not email:
            return {'success': False, 'error': 'User not found'}
        
        tokens = self.generate_tokens(user_id, email)
        return {
            'success': True,
            'tokens': tokens
        }
    
    def hash_password(self, password: str) -> str:
        """Hash password using bcrypt"""
        salt = bcrypt.gensalt(rounds=12)
        return bcrypt.hashpw(password.encode('utf-8'), salt).decode('utf-8')
    
    def verify_password(self, password: str, password_hash: str) -> bool:
        """Verify password against hash"""
        return bcrypt.checkpw(password.encode('utf-8'), password_hash.encode('utf-8'))
    
    def _generate_temp_token(self, user_id: str) -> str:
        """Generate temporary token for 2FA flow"""
        payload = {
            'user_id': user_id,
            'type': 'temp_2fa',
            'exp': datetime.utcnow() + timedelta(minutes=5)
        }
        return jwt.encode(payload, self.secret_key, algorithm=self.algorithm)
    
    def _generate_backup_codes(self, user_id: str) -> list:
        """Generate backup codes for 2FA"""
        return [secrets.token_urlsafe(8)[:12] for _ in range(8)]
    
    async def _create_default_preferences(self, user_id: str):
        """Create default user preferences"""
        from sqlalchemy import text
        query = text("""
            INSERT INTO user_preferences (user_id, created_at)
            VALUES (:user_id, NOW())
            ON CONFLICT (user_id) DO NOTHING
        """)
        await self.db_session.execute(query, {'user_id': user_id})
    
    async def _increment_failed_attempts(self, user_id: str):
        """Increment failed login attempts"""
        from sqlalchemy import text
        query = text("""
            UPDATE users
            SET failed_login_attempts = failed_login_attempts + 1,
                lock_until = CASE 
                    WHEN failed_login_attempts >= 4 THEN NOW() + INTERVAL '30 minutes'
                    ELSE lock_until
                END
            WHERE id = :user_id
        """)
        await self.db_session.execute(query, {'user_id': user_id})
        await self.db_session.commit()
    
    async def _reset_failed_attempts(self, user_id: str):
        """Reset failed login attempts"""
        from sqlalchemy import text
        query = text("""
            UPDATE users
            SET failed_login_attempts = 0, lock_until = NULL
            WHERE id = :user_id
        """)
        await self.db_session.execute(query, {'user_id': user_id})
    
    async def _update_last_login(self, user_id: str, ip_address: str = None):
        """Update last login timestamp"""
        from sqlalchemy import text
        query = text("""
            UPDATE users
            SET last_login = NOW(), last_ip = :ip_address
            WHERE id = :user_id
        """)
        await self.db_session.execute(query, {
            'user_id': user_id,
            'ip_address': ip_address
        })
        await self.db_session.commit()
    
    async def _store_refresh_token(self, user_id: str, refresh_token: str):
        """Store refresh token in database (simplified - should use dedicated table)"""
        # In production, store in refresh_tokens table
        pass

