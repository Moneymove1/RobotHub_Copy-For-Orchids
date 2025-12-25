"""
Input Sanitization Utilities
Protect against XSS, SQL injection, and other attacks
"""
import re
import html
from typing import Any, Union
import logging

logger = logging.getLogger(__name__)


def sanitize_string(value: str, max_length: int = None) -> str:
    """
    Sanitize a string input
    - Escape HTML entities
    - Remove dangerous characters
    - Trim whitespace
    """
    if not isinstance(value, str):
        return str(value)
    
    # Escape HTML entities
    sanitized = html.escape(value)
    
    # Remove null bytes
    sanitized = sanitized.replace('\x00', '')
    
    # Trim whitespace
    sanitized = sanitized.strip()
    
    # Limit length
    if max_length and len(sanitized) > max_length:
        sanitized = sanitized[:max_length]
        logger.warning(f"String truncated to {max_length} characters")
    
    return sanitized


def sanitize_email(email: str) -> str:
    """
    Sanitize and validate email address
    """
    if not email:
        return ""
    
    email = email.strip().lower()
    
    # Basic email validation
    email_pattern = re.compile(
        r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    )
    
    if not email_pattern.match(email):
        raise ValueError("Invalid email format")
    
    return email


def sanitize_url(url: str) -> str:
    """
    Sanitize URL input
    """
    if not url:
        return ""
    
    url = url.strip()
    
    # Only allow http, https, ftp protocols
    allowed_protocols = ['http', 'https', 'ftp']
    url_pattern = re.compile(r'^([a-zA-Z]+)://')
    match = url_pattern.match(url)
    
    if match and match.group(1).lower() not in allowed_protocols:
        raise ValueError("Invalid URL protocol")
    
    return url


def sanitize_sql_identifier(identifier: str) -> str:
    """
    Sanitize SQL identifier (table name, column name, etc.)
    Only allow alphanumeric characters and underscores
    """
    if not identifier:
        return ""
    
    # Only allow alphanumeric and underscore
    if not re.match(r'^[a-zA-Z_][a-zA-Z0-9_]*$', identifier):
        raise ValueError("Invalid SQL identifier")
    
    return identifier


def sanitize_numeric(value: Any, min_value: float = None, max_value: float = None) -> float:
    """
    Sanitize numeric input
    """
    try:
        numeric_value = float(value)
        
        if min_value is not None and numeric_value < min_value:
            raise ValueError(f"Value must be >= {min_value}")
        
        if max_value is not None and numeric_value > max_value:
            raise ValueError(f"Value must be <= {max_value}")
        
        return numeric_value
    except (ValueError, TypeError):
        raise ValueError("Invalid numeric value")


def sanitize_dict(data: dict, schema: dict) -> dict:
    """
    Sanitize dictionary input based on schema
    Schema format: {field_name: (sanitizer_function, required: bool, default)}
    """
    sanitized = {}
    
    for field, config in schema.items():
        if isinstance(config, tuple):
            sanitizer, required, default = config
        else:
            sanitizer, required, default = config, True, None
        
        value = data.get(field, default)
        
        if value is None and required:
            raise ValueError(f"Required field missing: {field}")
        
        if value is not None:
            try:
                sanitized[field] = sanitizer(value)
            except Exception as e:
                logger.error(f"Sanitization error for field {field}: {e}")
                raise ValueError(f"Invalid value for {field}: {str(e)}")
    
    return sanitized


def remove_sql_injection_patterns(value: str) -> str:
    """
    Remove common SQL injection patterns
    Note: This is a basic check. Always use parameterized queries!
    """
    if not isinstance(value, str):
        return str(value)
    
    dangerous_patterns = [
        r'(\bOR\b|\bAND\b)\s*\d+\s*=\s*\d+',  # OR 1=1, AND 1=1
        r'(\bOR\b|\bAND\b)\s*[\'"]?\w+[\'"]?\s*=\s*[\'"]?\w+[\'"]?',  # OR 'a'='a'
        r'(\bUNION\b|\bSELECT\b|\bINSERT\b|\bUPDATE\b|\bDELETE\b|\bDROP\b)',
        r'--',  # SQL comments
        r'/\*.*?\*/',  # SQL comments
        r';\s*(DROP|DELETE|UPDATE|INSERT)',  # Command chaining
    ]
    
    for pattern in dangerous_patterns:
        value = re.sub(pattern, '', value, flags=re.IGNORECASE)
    
    return value

