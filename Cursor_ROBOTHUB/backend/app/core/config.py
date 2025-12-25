"""
Application Configuration
Environment-based settings management
"""
from pydantic_settings import BaseSettings
from typing import List, Optional
from functools import lru_cache
import os


class Settings(BaseSettings):
    """Application settings from environment variables"""
    
    # Application
    APP_NAME: str = "RobotTraderHub"
    APP_ENV: str = "development"
    DEBUG: bool = True
    SECRET_KEY: str = "your-super-secret-key-change-in-production"
    
    # API
    API_V1_PREFIX: str = "/api/v1"
    ALLOWED_ORIGINS: List[str] = ["http://localhost:3000", "http://localhost:5173"]
    
    # Database
    DATABASE_URL: str = "postgresql://postgres:postgres@localhost:5432/robottraderhub"
    DATABASE_POOL_SIZE: int = 10
    DATABASE_MAX_OVERFLOW: int = 20
    
    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"
    REDIS_PASSWORD: Optional[str] = None
    
    # JWT Authentication
    JWT_SECRET_KEY: str = "jwt-secret-key-change-in-production"
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    JWT_REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    
    # Encryption
    ENCRYPTION_KEY: str = "32-byte-encryption-key-here!!"  # Must be 32 bytes
    
    # Email (SendGrid)
    SENDGRID_API_KEY: Optional[str] = None
    EMAIL_FROM: str = "noreply@robottraderhub.com"
    EMAIL_FROM_NAME: str = "RobotTraderHub"
    
    # Stripe
    STRIPE_SECRET_KEY: Optional[str] = None
    STRIPE_PUBLISHABLE_KEY: Optional[str] = None
    STRIPE_WEBHOOK_SECRET: Optional[str] = None
    
    # PayPal
    PAYPAL_CLIENT_ID: Optional[str] = None
    PAYPAL_CLIENT_SECRET: Optional[str] = None
    PAYPAL_MODE: str = "sandbox"  # sandbox or live
    
    # MetaAPI (MT5 Cloud)
    METAAPI_TOKEN: Optional[str] = None
    
    # Guacamole (Terminal)
    GUACAMOLE_URL: str = "http://localhost:8080/guacamole"
    GUACAMOLE_SECRET: Optional[str] = None
    
    # Rate Limiting
    RATE_LIMIT_REQUESTS: int = 100
    RATE_LIMIT_WINDOW: int = 60  # seconds
    
    # File Upload
    MAX_UPLOAD_SIZE: int = 10 * 1024 * 1024  # 10MB
    ALLOWED_UPLOAD_TYPES: List[str] = ["image/jpeg", "image/png", "image/gif", "application/pdf"]
    
    # 2FA
    TOTP_ISSUER: str = "RobotTraderHub"
    
    # Server
    HOST: str = "0.0.0.0"
    PORT: int = 3001
    
    # Additional Database
    DATABASE_FALLBACK: str = "sqlite+aiosqlite:///./robottraderhub_dev.db"
    
    # JWT Extended
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    
    # SendGrid Extended
    SENDGRID_FROM_EMAIL: str = "support@robottraderhub.com"
    SENDGRID_FROM_NAME: str = "RobotTraderHub"
    
    # CORS
    CORS_ORIGINS: str = "http://localhost:3000,http://localhost:3002,http://localhost:5173"
    
    # PyTrader
    PYTRADER_HOST: str = "localhost"
    PYTRADER_PORT: int = 5555
    PYTRADER_ENABLED: bool = False
    
    # MT5 VM Configuration
    MT5_VM_HOST: str = "mt5-vm.internal"
    MT5_VM_PORT: int = 3389
    MT5_VM_POOL_SIZE: int = 10
    
    # AWS EC2 Configuration
    AWS_ACCESS_KEY_ID: Optional[str] = None
    AWS_SECRET_ACCESS_KEY: Optional[str] = None
    AWS_REGION: str = "us-east-1"
    AWS_AMI_ID: Optional[str] = None  # Windows AMI with MT5 pre-installed
    AWS_SUBNET_ID: Optional[str] = None
    AWS_SECURITY_GROUP_ID: Optional[str] = None
    AWS_INSTANCE_TYPE: str = "t3.medium"
    
    # Logging
    LOG_LEVEL: str = "INFO"
    
    # MetaAPI
    METAAPI_API_TOKEN: Optional[str] = None
    
    # Environment
    ENVIRONMENT: str = "development"
    
    class Config:
        env_file = ".env"
        case_sensitive = True
        extra = "allow"  # Allow extra fields from .env


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance"""
    return Settings()


settings = get_settings()

