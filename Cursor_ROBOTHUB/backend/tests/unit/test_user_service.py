"""
Unit tests for User Service.
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime
import uuid

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))


class TestUserService:
    """Tests for user service."""

    @pytest.mark.unit
    async def test_get_user(self, mock_db_session, mock_redis_client, create_mock_row, sample_user):
        """Test retrieving a user by ID."""
        from services.user_service.src.user_service import UserService
        
        mock_db_session.execute.return_value = MagicMock(
            fetchone=MagicMock(return_value=create_mock_row(sample_user))
        )
        
        service = UserService(db_session=mock_db_session, redis_client=mock_redis_client)
        
        result = await service.get_user(sample_user['id'])
        
        assert result is not None
        assert result['id'] == sample_user['id']
        assert result['email'] == sample_user['email']

    @pytest.mark.unit
    async def test_get_user_by_email(self, mock_db_session, mock_redis_client, create_mock_row, sample_user):
        """Test retrieving a user by email."""
        from services.user_service.src.user_service import UserService
        
        mock_db_session.execute.return_value = MagicMock(
            fetchone=MagicMock(return_value=create_mock_row(sample_user))
        )
        
        service = UserService(db_session=mock_db_session, redis_client=mock_redis_client)
        
        result = await service.get_user_by_email(sample_user['email'])
        
        assert result is not None
        assert result['email'] == sample_user['email']

    @pytest.mark.unit
    async def test_get_user_not_found(self, mock_db_session, mock_redis_client):
        """Test retrieving non-existent user."""
        from services.user_service.src.user_service import UserService
        
        mock_db_session.execute.return_value = MagicMock(
            fetchone=MagicMock(return_value=None)
        )
        
        service = UserService(db_session=mock_db_session, redis_client=mock_redis_client)
        
        result = await service.get_user(str(uuid.uuid4()))
        
        assert result is None

    @pytest.mark.unit
    async def test_update_user_profile(self, mock_db_session, mock_redis_client, sample_user):
        """Test updating user profile."""
        from services.user_service.src.user_service import UserService
        
        service = UserService(db_session=mock_db_session, redis_client=mock_redis_client)
        
        result = await service.update_profile(sample_user['id'], {
            'first_name': 'Updated',
            'last_name': 'Name',
            'phone': '+1234567890',
        })
        
        assert result['success'] is True
        mock_db_session.execute.assert_called()
        mock_db_session.commit.assert_called()

    @pytest.mark.unit
    async def test_get_user_profile(self, mock_db_session, mock_redis_client, create_mock_row, sample_user, sample_user_profile):
        """Test retrieving user profile."""
        from services.user_service.src.user_service import UserService
        
        mock_db_session.execute.return_value = MagicMock(
            fetchone=MagicMock(return_value=create_mock_row(sample_user_profile))
        )
        
        service = UserService(db_session=mock_db_session, redis_client=mock_redis_client)
        
        result = await service.get_user_profile(sample_user['id'])
        
        assert result is not None
        assert result['phone'] == sample_user_profile['phone']

    @pytest.mark.unit
    async def test_update_user_preferences(self, mock_db_session, mock_redis_client, sample_user):
        """Test updating user preferences."""
        from services.user_service.src.user_service import UserService
        
        service = UserService(db_session=mock_db_session, redis_client=mock_redis_client)
        
        result = await service.update_preferences(sample_user['id'], {
            'email_notifications': True,
            'trade_alerts': True,
            'theme': 'dark',
        })
        
        assert result['success'] is True

    @pytest.mark.unit
    async def test_list_users_admin(self, mock_db_session, mock_redis_client, create_mock_row, sample_user, sample_admin_user):
        """Test listing users (admin function)."""
        from services.user_service.src.user_service import UserService
        
        users = [sample_user, sample_admin_user]
        
        mock_db_session.execute.side_effect = [
            MagicMock(fetchall=MagicMock(return_value=[create_mock_row(u) for u in users])),
            MagicMock(scalar=MagicMock(return_value=2)),
        ]
        
        service = UserService(db_session=mock_db_session, redis_client=mock_redis_client)
        
        result = await service.list_users(page=1, per_page=10)
        
        assert result['total'] == 2
        assert len(result['users']) == 2

    @pytest.mark.unit
    async def test_suspend_user(self, mock_db_session, mock_redis_client, sample_user):
        """Test suspending a user."""
        from services.user_service.src.user_service import UserService
        
        service = UserService(db_session=mock_db_session, redis_client=mock_redis_client)
        
        result = await service.update_user_status(sample_user['id'], 'suspended')
        
        assert result['success'] is True
        mock_db_session.execute.assert_called()

    @pytest.mark.unit
    async def test_activate_user(self, mock_db_session, mock_redis_client, sample_user):
        """Test activating a user."""
        from services.user_service.src.user_service import UserService
        
        service = UserService(db_session=mock_db_session, redis_client=mock_redis_client)
        
        result = await service.update_user_status(sample_user['id'], 'active')
        
        assert result['success'] is True

    @pytest.mark.unit
    async def test_delete_user(self, mock_db_session, mock_redis_client, sample_user):
        """Test deleting a user (soft delete)."""
        from services.user_service.src.user_service import UserService
        
        service = UserService(db_session=mock_db_session, redis_client=mock_redis_client)
        
        result = await service.delete_user(sample_user['id'])
        
        assert result['success'] is True

    @pytest.mark.unit
    async def test_search_users(self, mock_db_session, mock_redis_client, create_mock_row, sample_user):
        """Test searching users."""
        from services.user_service.src.user_service import UserService
        
        mock_db_session.execute.return_value = MagicMock(
            fetchall=MagicMock(return_value=[create_mock_row(sample_user)])
        )
        
        service = UserService(db_session=mock_db_session, redis_client=mock_redis_client)
        
        result = await service.search_users("test@example")
        
        assert len(result) == 1
        assert result[0]['email'] == sample_user['email']

    @pytest.mark.unit
    async def test_get_user_statistics(self, mock_db_session, mock_redis_client, create_mock_row, sample_user):
        """Test getting user statistics."""
        from services.user_service.src.user_service import UserService
        
        stats_row = create_mock_row({
            'total_users': 100,
            'active_users': 80,
            'suspended_users': 5,
            'new_users_30d': 15,
        })
        
        mock_db_session.execute.return_value = MagicMock(
            fetchone=MagicMock(return_value=stats_row)
        )
        
        service = UserService(db_session=mock_db_session, redis_client=mock_redis_client)
        
        result = await service.get_user_statistics()
        
        assert result['total_users'] == 100
        assert result['active_users'] == 80

