"""
Compliance Service
Handles KYC/AML checks and compliance verification
"""
import logging
from datetime import datetime
from typing import Dict, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
import hashlib
import requests

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ComplianceService:
    """Service for compliance and KYC/AML checks"""
    
    def __init__(self, db_session: AsyncSession):
        self.db_session = db_session
        # In production, these would be real API endpoints
        self.kyc_api_url = None  # Placeholder for KYC API
        self.aml_api_url = None  # Placeholder for AML API
    
    async def initiate_kyc(self, user_id: str, kyc_data: Dict) -> Dict:
        """Initiate KYC verification for a user"""
        try:
            # Create KYC record
            query = text("""
                INSERT INTO kyc_verifications (
                    user_id, verification_type, status, submitted_at, created_at
                ) VALUES (
                    :user_id, :verification_type, 'pending', NOW(), NOW()
                )
                RETURNING id
            """)
            
            result = await self.db_session.execute(query, {
                'user_id': user_id,
                'verification_type': kyc_data.get('type', 'identity')
            })
            kyc_id = result.scalar_one()
            
            # Store KYC documents/data
            await self.store_kyc_documents(kyc_id, kyc_data)
            
            # In production, this would call external KYC service
            # For now, simulate verification
            verification_result = await self._perform_kyc_check(kyc_data)
            
            # Update status
            await self.update_kyc_status(kyc_id, verification_result['status'], verification_result.get('notes'))
            
            await self.db_session.commit()
            
            return {
                'success': True,
                'kyc_id': str(kyc_id),
                'status': verification_result['status']
            }
            
        except Exception as e:
            await self.db_session.rollback()
            logger.error(f"Error initiating KYC: {e}")
            return {'success': False, 'error': str(e)}
    
    async def _perform_kyc_check(self, kyc_data: Dict) -> Dict:
        """Perform KYC verification check"""
        # In production, this would integrate with a real KYC provider
        # For now, simulate basic checks
        
        # Basic validation
        if not kyc_data.get('first_name') or not kyc_data.get('last_name'):
            return {'status': 'rejected', 'notes': 'Missing required information'}
        
        if not kyc_data.get('date_of_birth'):
            return {'status': 'rejected', 'notes': 'Date of birth required'}
        
        # Simulate successful verification
        return {'status': 'approved', 'notes': 'Verification completed'}
    
    async def store_kyc_documents(self, kyc_id: str, kyc_data: Dict):
        """Store KYC documents"""
        try:
            # In production, documents would be stored securely (e.g., S3, encrypted storage)
            query = text("""
                INSERT INTO kyc_documents (kyc_verification_id, document_type, document_hash, created_at)
                VALUES (:kyc_id, :doc_type, :doc_hash, NOW())
            """)
            
            # Hash document data (in production, hash actual file)
            doc_hash = hashlib.sha256(str(kyc_data).encode()).hexdigest()
            
            await self.db_session.execute(query, {
                'kyc_id': kyc_id,
                'doc_type': kyc_data.get('document_type', 'identity'),
                'doc_hash': doc_hash
            })
            
        except Exception as e:
            logger.error(f"Error storing KYC documents: {e}")
    
    async def update_kyc_status(self, kyc_id: str, status: str, notes: str = None):
        """Update KYC verification status"""
        try:
            query = text("""
                UPDATE kyc_verifications
                SET status = :status, verified_at = NOW(), notes = :notes, updated_at = NOW()
                WHERE id = :kyc_id
            """)
            await self.db_session.execute(query, {
                'kyc_id': kyc_id,
                'status': status,
                'notes': notes
            })
            
            # If approved, update user profile
            if status == 'approved':
                kyc_query = text("SELECT user_id FROM kyc_verifications WHERE id = :kyc_id")
                kyc_result = await self.db_session.execute(kyc_query, {'kyc_id': kyc_id})
                user_id = kyc_result.scalar_one()
                
                profile_query = text("""
                    UPDATE user_profiles
                    SET kyc_status = 'verified', kyc_verified_at = NOW()
                    WHERE user_id = :user_id
                """)
                await self.db_session.execute(profile_query, {'user_id': user_id})
            
        except Exception as e:
            logger.error(f"Error updating KYC status: {e}")
    
    async def perform_aml_check(self, user_id: str) -> Dict:
        """Perform AML (Anti-Money Laundering) check"""
        try:
            # Get user data
            query = text("""
                SELECT u.first_name, u.last_name, u.email, up.country
                FROM users u
                LEFT JOIN user_profiles up ON u.id = up.user_id
                WHERE u.id = :user_id
            """)
            result = await self.db_session.execute(query, {'user_id': user_id})
            user = result.fetchone()
            
            if not user:
                return {'success': False, 'error': 'User not found'}
            
            # In production, this would call external AML service
            # For now, simulate check
            aml_result = await self._perform_aml_screening(user)
            
            # Log AML check
            log_query = text("""
                INSERT INTO aml_checks (user_id, status, checked_at, created_at)
                VALUES (:user_id, :status, NOW(), NOW())
            """)
            await self.db_session.execute(log_query, {
                'user_id': user_id,
                'status': aml_result['status']
            })
            await self.db_session.commit()
            
            return {
                'success': True,
                'status': aml_result['status'],
                'risk_level': aml_result.get('risk_level', 'low')
            }
            
        except Exception as e:
            await self.db_session.rollback()
            logger.error(f"Error performing AML check: {e}")
            return {'success': False, 'error': str(e)}
    
    async def _perform_aml_screening(self, user_data) -> Dict:
        """Perform AML screening (simulated)"""
        # In production, this would integrate with AML databases
        # For now, simulate low-risk result
        return {
            'status': 'cleared',
            'risk_level': 'low'
        }
    
    async def get_compliance_status(self, user_id: str) -> Dict:
        """Get compliance status for a user"""
        try:
            # Get KYC status
            kyc_query = text("""
                SELECT status, verified_at, notes
                FROM kyc_verifications
                WHERE user_id = :user_id
                ORDER BY created_at DESC
                LIMIT 1
            """)
            kyc_result = await self.db_session.execute(kyc_query, {'user_id': user_id})
            kyc = kyc_result.fetchone()
            
            # Get AML status
            aml_query = text("""
                SELECT status, checked_at
                FROM aml_checks
                WHERE user_id = :user_id
                ORDER BY checked_at DESC
                LIMIT 1
            """)
            aml_result = await self.db_session.execute(aml_query, {'user_id': user_id})
            aml = aml_result.fetchone()
            
            return {
                'kyc': {
                    'status': kyc.status if kyc else 'not_started',
                    'verified_at': kyc.verified_at.isoformat() if kyc and kyc.verified_at else None,
                    'notes': kyc.notes if kyc else None
                },
                'aml': {
                    'status': aml.status if aml else 'not_checked',
                    'checked_at': aml.checked_at.isoformat() if aml and aml.checked_at else None
                }
            }
            
        except Exception as e:
            logger.error(f"Error getting compliance status: {e}")
            return {}

