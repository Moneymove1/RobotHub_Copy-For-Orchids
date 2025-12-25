"""
CORS Configuration
Centralized CORS settings for Python services
"""
import os
from typing import List

def get_cors_origins() -> List[str]:
    """
    Get allowed CORS origins from environment variables
    Defaults to empty list (no CORS) in production
    """
    origins_env = os.getenv('CORS_ORIGINS', '')
    if origins_env:
        return [origin.strip() for origin in origins_env.split(',')]
    return []

def get_cors_credentials() -> bool:
    """Whether to allow credentials in CORS requests"""
    return os.getenv('CORS_CREDENTIALS', 'true').lower() == 'true'

def get_cors_methods() -> List[str]:
    """Allowed HTTP methods for CORS"""
    methods_env = os.getenv('CORS_METHODS', 'GET,POST,PUT,DELETE,OPTIONS,PATCH')
    return [method.strip() for method in methods_env.split(',')]

def get_cors_headers() -> List[str]:
    """Allowed headers for CORS"""
    headers_env = os.getenv('CORS_HEADERS', 'Content-Type,Authorization,X-Requested-With')
    default_headers = ['Content-Type', 'Authorization', 'X-Requested-With']
    if headers_env:
        return [header.strip() for header in headers_env.split(',')]
    return default_headers

