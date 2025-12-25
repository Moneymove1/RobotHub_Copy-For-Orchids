"""
Unit tests for Robot Execution Service.
"""
import pytest
from unittest.mock import AsyncMock, MagicMock
from datetime import datetime
import uuid

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))


class TestRobotExecutionService:
    """Tests for robot execution service."""

    @pytest.mark.unit
    @pytest.mark.robot
    async def test_get_robot(self, mock_db_session, mock_redis_client, create_mock_row, sample_robot):
        """Test retrieving a robot by ID."""
        from services.robot_execution_service.src.robot_service import RobotService
        
        mock_db_session.execute.return_value = MagicMock(
            fetchone=MagicMock(return_value=create_mock_row(sample_robot))
        )
        
        service = RobotService(db_session=mock_db_session, redis_client=mock_redis_client)
        
        result = await service.get_robot(sample_robot['id'])
        
        assert result is not None
        assert result['id'] == sample_robot['id']
        assert result['name'] == 'Test Robot'

    @pytest.mark.unit
    @pytest.mark.robot
    async def test_get_user_robots(self, mock_db_session, mock_redis_client, create_mock_row, sample_user, sample_robot):
        """Test retrieving robots for a user."""
        from services.robot_execution_service.src.robot_service import RobotService
        
        robots = [sample_robot, {**sample_robot, 'id': str(uuid.uuid4()), 'name': 'Robot 2'}]
        
        mock_db_session.execute.return_value = MagicMock(
            fetchall=MagicMock(return_value=[create_mock_row(r) for r in robots])
        )
        
        service = RobotService(db_session=mock_db_session, redis_client=mock_redis_client)
        
        result = await service.get_user_robots(sample_user['id'])
        
        assert len(result) == 2

    @pytest.mark.unit
    @pytest.mark.robot
    async def test_start_robot(self, mock_db_session, mock_redis_client, create_mock_row, sample_robot):
        """Test starting a robot."""
        from services.robot_execution_service.src.robot_service import RobotService
        
        # Mock get_robot
        mock_db_session.execute.side_effect = [
            MagicMock(fetchone=MagicMock(return_value=create_mock_row(sample_robot))),
            MagicMock(),  # update
        ]
        
        service = RobotService(db_session=mock_db_session, redis_client=mock_redis_client)
        
        result = await service.start_robot(sample_robot['id'])
        
        assert result['success'] is True

    @pytest.mark.unit
    @pytest.mark.robot
    async def test_stop_robot(self, mock_db_session, mock_redis_client, create_mock_row, sample_robot):
        """Test stopping a robot."""
        from services.robot_execution_service.src.robot_service import RobotService
        
        running_robot = {**sample_robot, 'status': 'running'}
        
        mock_db_session.execute.side_effect = [
            MagicMock(fetchone=MagicMock(return_value=create_mock_row(running_robot))),
            MagicMock(),  # update
        ]
        
        service = RobotService(db_session=mock_db_session, redis_client=mock_redis_client)
        
        result = await service.stop_robot(sample_robot['id'])
        
        assert result['success'] is True

    @pytest.mark.unit
    @pytest.mark.robot
    async def test_update_robot_settings(self, mock_db_session, mock_redis_client, sample_robot):
        """Test updating robot settings."""
        from services.robot_execution_service.src.robot_service import RobotService
        
        service = RobotService(db_session=mock_db_session, redis_client=mock_redis_client)
        
        result = await service.update_robot_settings(sample_robot['id'], {
            'risk_level': 'low',
            'max_positions': 3,
            'lot_size': 0.05,
        })
        
        assert result['success'] is True

    @pytest.mark.unit
    @pytest.mark.robot
    async def test_get_robot_metrics(self, mock_db_session, mock_redis_client, create_mock_row, sample_robot):
        """Test retrieving robot performance metrics."""
        from services.robot_execution_service.src.robot_service import RobotService
        
        metrics_row = create_mock_row({
            'total_trades': 150,
            'winning_trades': 100,
            'losing_trades': 50,
            'total_pnl': 2500.0,
            'max_drawdown': -500.0,
            'sharpe_ratio': 1.5,
            'profit_factor': 2.0,
        })
        
        mock_db_session.execute.return_value = MagicMock(
            fetchone=MagicMock(return_value=metrics_row)
        )
        
        service = RobotService(db_session=mock_db_session, redis_client=mock_redis_client)
        
        result = await service.get_robot_metrics(sample_robot['id'])
        
        assert result['total_trades'] == 150
        assert result['win_rate'] == 66.67  # 100/150 * 100

    @pytest.mark.unit
    @pytest.mark.robot
    async def test_robot_health_check(self, mock_db_session, mock_redis_client, create_mock_row, sample_robot):
        """Test robot health check."""
        from services.robot_execution_service.src.robot_service import RobotService
        
        running_robot = {**sample_robot, 'status': 'running', 'last_heartbeat': datetime.utcnow()}
        
        mock_db_session.execute.return_value = MagicMock(
            fetchone=MagicMock(return_value=create_mock_row(running_robot))
        )
        
        service = RobotService(db_session=mock_db_session, redis_client=mock_redis_client)
        
        result = await service.check_robot_health(sample_robot['id'])
        
        assert result['healthy'] is True

    @pytest.mark.unit
    @pytest.mark.robot
    async def test_robot_publishes_status_update(self, mock_db_session, mock_redis_client, create_mock_row, sample_robot):
        """Test that robot status changes publish to Redis."""
        from services.robot_execution_service.src.robot_service import RobotService
        
        mock_db_session.execute.side_effect = [
            MagicMock(fetchone=MagicMock(return_value=create_mock_row(sample_robot))),
            MagicMock(),  # update
        ]
        
        service = RobotService(db_session=mock_db_session, redis_client=mock_redis_client)
        
        await service.start_robot(sample_robot['id'])
        
        mock_redis_client.publish.assert_called()

    @pytest.mark.unit
    @pytest.mark.robot
    async def test_get_all_running_robots(self, mock_db_session, mock_redis_client, create_mock_row, sample_robot):
        """Test getting all running robots (admin)."""
        from services.robot_execution_service.src.robot_service import RobotService
        
        running_robots = [
            {**sample_robot, 'status': 'running'},
            {**sample_robot, 'id': str(uuid.uuid4()), 'name': 'Robot 2', 'status': 'running'},
        ]
        
        mock_db_session.execute.return_value = MagicMock(
            fetchall=MagicMock(return_value=[create_mock_row(r) for r in running_robots])
        )
        
        service = RobotService(db_session=mock_db_session, redis_client=mock_redis_client)
        
        result = await service.get_all_running_robots()
        
        assert len(result) == 2
        assert all(r['status'] == 'running' for r in result)

    @pytest.mark.unit
    @pytest.mark.robot
    async def test_restart_robot(self, mock_db_session, mock_redis_client, create_mock_row, sample_robot):
        """Test restarting a robot."""
        from services.robot_execution_service.src.robot_service import RobotService
        
        running_robot = {**sample_robot, 'status': 'running'}
        
        mock_db_session.execute.side_effect = [
            MagicMock(fetchone=MagicMock(return_value=create_mock_row(running_robot))),  # get for stop
            MagicMock(),  # update stop
            MagicMock(fetchone=MagicMock(return_value=create_mock_row({**sample_robot, 'status': 'stopped'}))),  # get for start
            MagicMock(),  # update start
        ]
        
        service = RobotService(db_session=mock_db_session, redis_client=mock_redis_client)
        
        result = await service.restart_robot(sample_robot['id'])
        
        assert result['success'] is True

    @pytest.mark.unit
    @pytest.mark.robot
    async def test_validate_robot_settings(self, mock_db_session, mock_redis_client):
        """Test robot settings validation."""
        from services.robot_execution_service.src.robot_service import RobotService
        
        service = RobotService(db_session=mock_db_session, redis_client=mock_redis_client)
        
        # Valid settings
        valid_settings = {
            'risk_level': 'medium',
            'max_positions': 5,
            'lot_size': 0.1,
        }
        assert service._validate_settings(valid_settings) is True
        
        # Invalid risk level
        invalid_settings = {
            'risk_level': 'extreme',
            'max_positions': 5,
            'lot_size': 0.1,
        }
        assert service._validate_settings(invalid_settings) is False
        
        # Invalid lot size
        invalid_settings = {
            'risk_level': 'medium',
            'max_positions': 5,
            'lot_size': 100,  # Too high
        }
        assert service._validate_settings(invalid_settings) is False

