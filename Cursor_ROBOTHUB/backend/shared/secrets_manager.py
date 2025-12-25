"""
Secrets Manager
Wrapper for AWS Secrets Manager and HashiCorp Vault
"""
import os
import json
import logging
from typing import Optional, Dict, Any

logger = logging.getLogger(__name__)

# Try to import AWS Secrets Manager
try:
    import boto3
    from botocore.exceptions import ClientError
    AWS_AVAILABLE = True
except ImportError:
    AWS_AVAILABLE = False
    logger.warning("boto3 not available. AWS Secrets Manager will not work.")

# Try to import HashiCorp Vault
try:
    import hvac
    VAULT_AVAILABLE = True
except ImportError:
    VAULT_AVAILABLE = False
    logger.warning("hvac not available. HashiCorp Vault will not work.")


class SecretsManager:
    """Unified secrets manager supporting multiple backends"""
    
    def __init__(self, backend: str = None):
        """
        Initialize secrets manager
        
        Args:
            backend: 'aws', 'vault', or 'env' (default: 'env')
        """
        self.backend = backend or os.getenv('SECRETS_BACKEND', 'env')
        self._cache: Dict[str, Any] = {}
        
        if self.backend == 'aws' and AWS_AVAILABLE:
            self.aws_client = boto3.client(
                'secretsmanager',
                region_name=os.getenv('AWS_REGION', 'us-east-1')
            )
        elif self.backend == 'vault' and VAULT_AVAILABLE:
            vault_url = os.getenv('VAULT_ADDR', 'http://localhost:8200')
            vault_token = os.getenv('VAULT_TOKEN')
            self.vault_client = hvac.Client(url=vault_url, token=vault_token)
    
    def get_secret(self, secret_name: str, use_cache: bool = True) -> Optional[str]:
        """
        Get a secret value
        
        Args:
            secret_name: Name of the secret
            use_cache: Use cached value if available
        
        Returns:
            Secret value or None
        """
        # Check cache first
        if use_cache and secret_name in self._cache:
            return self._cache[secret_name]
        
        value = None
        
        try:
            if self.backend == 'aws':
                value = self._get_aws_secret(secret_name)
            elif self.backend == 'vault':
                value = self._get_vault_secret(secret_name)
            else:  # env (default)
                value = os.getenv(secret_name)
        except Exception as e:
            logger.error(f"Error retrieving secret {secret_name}: {e}")
            # Fallback to environment variable
            value = os.getenv(secret_name)
        
        # Cache the value
        if value and use_cache:
            self._cache[secret_name] = value
        
        return value
    
    def _get_aws_secret(self, secret_name: str) -> Optional[str]:
        """Get secret from AWS Secrets Manager"""
        if not AWS_AVAILABLE:
            raise RuntimeError("AWS Secrets Manager not available")
        
        try:
            response = self.aws_client.get_secret_value(SecretId=secret_name)
            
            # Secrets Manager can store secrets as JSON or plain text
            if 'SecretString' in response:
                secret = response['SecretString']
                try:
                    # Try to parse as JSON
                    secret_dict = json.loads(secret)
                    # If it's a dict with a single key, return that value
                    if len(secret_dict) == 1:
                        return list(secret_dict.values())[0]
                    return secret
                except json.JSONDecodeError:
                    return secret
            else:
                # Binary secret
                import base64
                return base64.b64decode(response['SecretBinary']).decode('utf-8')
        
        except ClientError as e:
            logger.error(f"AWS Secrets Manager error: {e}")
            return None
    
    def _get_vault_secret(self, secret_path: str) -> Optional[str]:
        """Get secret from HashiCorp Vault"""
        if not VAULT_AVAILABLE:
            raise RuntimeError("HashiCorp Vault not available")
        
        try:
            # Vault path format: secret/path/to/secret
            secret_data = self.vault_client.secrets.kv.v2.read_secret_version(path=secret_path)
            
            if 'data' in secret_data and 'data' in secret_data['data']:
                data = secret_data['data']['data']
                # If single key, return value; otherwise return JSON string
                if len(data) == 1:
                    return list(data.values())[0]
                return json.dumps(data)
            
            return None
        except Exception as e:
            logger.error(f"Vault error: {e}")
            return None
    
    def get_secret_json(self, secret_name: str) -> Optional[Dict[str, Any]]:
        """Get secret as JSON object"""
        secret_value = self.get_secret(secret_name)
        if not secret_value:
            return None
        
        try:
            return json.loads(secret_value)
        except json.JSONDecodeError:
            logger.error(f"Secret {secret_name} is not valid JSON")
            return None
    
    def invalidate_cache(self, secret_name: Optional[str] = None):
        """Invalidate cached secrets"""
        if secret_name:
            self._cache.pop(secret_name, None)
        else:
            self._cache.clear()


# Global secrets manager instance
_secrets_manager: Optional[SecretsManager] = None


def get_secrets_manager() -> SecretsManager:
    """Get global secrets manager instance"""
    global _secrets_manager
    if _secrets_manager is None:
        _secrets_manager = SecretsManager()
    return _secrets_manager


def get_secret(secret_name: str, default: Optional[str] = None) -> Optional[str]:
    """Convenience function to get a secret"""
    manager = get_secrets_manager()
    return manager.get_secret(secret_name) or default

