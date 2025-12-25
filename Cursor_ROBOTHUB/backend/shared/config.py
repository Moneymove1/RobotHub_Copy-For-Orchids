"""
Configuration management
"""
import os
from typing import Optional
from pydantic import BaseSettings


class Settings(BaseSettings):
    """Application settings"""
    
    # Database
    database_url: str = os.getenv(
        'DATABASE_URL',
        'postgresql+asyncpg://trading_user:trading_pass@localhost:5432/trading_platform'
    )
    
    # Redis
    redis_url: str = os.getenv('REDIS_URL', 'redis://localhost:6379')
    
    # JWT
    jwt_secret: str = os.getenv('JWT_SECRET', 'your-secret-key-change-in-production')
    jwt_algorithm: str = os.getenv('JWT_ALGORITHM', 'HS256')
    access_token_expiry_minutes: int = int(os.getenv('ACCESS_TOKEN_EXPIRY_MINUTES', '15'))
    refresh_token_expiry_days: int = int(os.getenv('REFRESH_TOKEN_EXPIRY_DAYS', '7'))
    
    # Encryption
    encryption_key: str = os.getenv('ENCRYPTION_KEY', '')
    
    # Services
    auth_service_url: str = os.getenv('AUTH_SERVICE_URL', 'http://localhost:3001')
    user_service_url: str = os.getenv('USER_SERVICE_URL', 'http://localhost:3002')
    trading_service_url: str = os.getenv('TRADING_SERVICE_URL', 'http://localhost:3003')
    robot_service_url: str = os.getenv('ROBOT_SERVICE_URL', 'http://localhost:3004')
    signal_service_url: str = os.getenv('SIGNAL_SERVICE_URL', 'http://localhost:3005')
    payment_service_url: str = os.getenv('PAYMENT_SERVICE_URL', 'http://localhost:3006')
    mt5_service_url: str = os.getenv('MT5_SERVICE_URL', 'http://localhost:3007')
    notification_service_url: str = os.getenv('NOTIFICATION_SERVICE_URL', 'http://localhost:3008')
    analytics_service_url: str = os.getenv('ANALYTICS_SERVICE_URL', 'http://localhost:3009')
    compliance_service_url: str = os.getenv('COMPLIANCE_SERVICE_URL', 'http://localhost:3010')
    
    # Stripe
    stripe_secret_key: Optional[str] = os.getenv('STRIPE_SECRET_KEY')
    stripe_publishable_key: Optional[str] = os.getenv('STRIPE_PUBLISHABLE_KEY')
    stripe_webhook_secret: Optional[str] = os.getenv('STRIPE_WEBHOOK_SECRET')
    
    # SendGrid
    sendgrid_api_key: Optional[str] = os.getenv('SENDGRID_API_KEY')
    email_from: str = os.getenv('EMAIL_FROM', 'noreply@robottraderhub.com')
    
    # CORS
    allowed_origins: list = os.getenv('ALLOWED_ORIGINS', 'http://localhost:3001').split(',')
    
    # Environment
    environment: str = os.getenv('ENVIRONMENT', 'development')
    debug: bool = os.getenv('DEBUG', 'False').lower() == 'true'
    log_level: str = os.getenv('LOG_LEVEL', 'INFO')
    
    class Config:
        env_file = '.env'
        case_sensitive = False


settings = Settings()

