"""
Robot Execution Service
Manages Docker container execution and monitoring of trading robots
"""
import asyncio
import docker
import json
import logging
from datetime import datetime
from typing import Dict, List, Optional, Any
from enum import Enum
import redis.asyncio as redis
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class RobotStatus(str, Enum):
    INACTIVE = "inactive"
    STARTING = "starting"
    RUNNING = "running"
    PAUSED = "paused"
    STOPPING = "stopping"
    ERROR = "error"


class RobotInstance:
    """Represents an active robot instance"""
    def __init__(self, robot_id: str, user_id: str, config: Dict):
        self.robot_id = robot_id
        self.user_id = user_id
        self.config = config
        self.container_id: Optional[str] = None
        self.status = RobotStatus.INACTIVE
        self.started_at: Optional[datetime] = None
        self.last_heartbeat: Optional[datetime] = None
        self.metrics = {
            'cpu_percent': 0.0,
            'memory_percent': 0.0,
            'trades_per_minute': 0
        }
        self.error_count = 0
        self.errors: List[Dict] = []
        self.last_trade_time: Optional[datetime] = None


class RobotExecutionService:
    """Service for managing robot execution in Docker containers"""
    
    def __init__(self, db_session: AsyncSession, redis_client: redis.Redis, docker_client: docker.DockerClient):
        self.db_session = db_session
        self.redis = redis_client
        self.docker_client = docker_client
        self.active_robots: Dict[str, RobotInstance] = {}
        self.health_check_interval = 30  # seconds
        self._monitoring_tasks: Dict[str, asyncio.Task] = {}
    
    async def start_robot(self, robot_id: str, user_id: str, config: Dict = None) -> Dict:
        """Start a robot in a Docker container"""
        try:
            # Check if robot is already running
            if robot_id in self.active_robots:
                return {'success': False, 'error': 'Robot already running'}
            
            # Get robot from database
            robot_data = await self.get_robot_from_db(robot_id)
            if not robot_data:
                return {'success': False, 'error': 'Robot not found'}
            
            # Check subscription
            if not await self.check_subscription_active(user_id):
                return {'success': False, 'error': 'Subscription required'}
            
            # Get robot settings from database
            robot_settings = await self.get_robot_settings(robot_id)
            trading_account_id = robot_data.get('trading_account_id')
            
            if not trading_account_id:
                return {'success': False, 'error': 'No trading account linked'}
            
            mt5_credentials = await self.get_mt5_credentials(trading_account_id, user_id)
            
            # Prepare Docker configuration
            docker_config = await self.prepare_docker_config(
                robot_id, user_id, robot_settings, mt5_credentials, robot_data
            )
            
            # Deploy container
            container = await self.deploy_robot_container(docker_config)
            
            # Create robot instance
            robot_instance = RobotInstance(robot_id, user_id, config or {})
            robot_instance.container_id = container.id
            robot_instance.status = RobotStatus.RUNNING
            robot_instance.started_at = datetime.utcnow()
            robot_instance.last_heartbeat = datetime.utcnow()
            
            self.active_robots[robot_id] = robot_instance
            
            # Update database
            await self.update_robot_status_in_db(robot_id, 'active')
            
            # Start monitoring
            await self.start_robot_monitoring(robot_id)
            
            logger.info(f"Robot {robot_id} started successfully")
            return {
                'success': True,
                'robot_id': robot_id,
                'container_id': container.id,
                'status': 'running'
            }
            
        except Exception as e:
            logger.error(f"Error starting robot {robot_id}: {e}")
            return {'success': False, 'error': str(e)}
    
    async def stop_robot(self, robot_id: str, force: bool = False) -> Dict:
        """Stop a running robot"""
        try:
            if robot_id not in self.active_robots:
                return {'success': False, 'error': 'Robot not running'}
            
            robot = self.active_robots[robot_id]
            robot.status = RobotStatus.STOPPING
            
            # Stop container
            if robot.container_id:
                try:
                    container = self.docker_client.containers.get(robot.container_id)
                    if force:
                        container.kill()
                    else:
                        container.stop(timeout=30)
                except docker.errors.NotFound:
                    logger.warning(f"Container {robot.container_id} not found")
            
            # Update database
            await self.update_robot_status_in_db(robot_id, 'inactive')
            
            # Stop monitoring
            await self.stop_robot_monitoring(robot_id)
            
            # Remove from active robots
            del self.active_robots[robot_id]
            
            logger.info(f"Robot {robot_id} stopped")
            return {'success': True, 'message': 'Robot stopped'}
            
        except Exception as e:
            logger.error(f"Error stopping robot {robot_id}: {e}")
            return {'success': False, 'error': str(e)}
    
    async def pause_robot(self, robot_id: str) -> Dict:
        """Pause a running robot"""
        try:
            if robot_id not in self.active_robots:
                return {'success': False, 'error': 'Robot not running'}
            
            robot = self.active_robots[robot_id]
            robot.status = RobotStatus.PAUSED
            
            # Pause container
            if robot.container_id:
                container = self.docker_client.containers.get(robot.container_id)
                container.pause()
            
            # Update database
            await self.update_robot_status_in_db(robot_id, 'paused')
            
            # Notify via Redis
            await self.redis.publish(
                f'robot:{robot_id}:control',
                json.dumps({'action': 'pause'})
            )
            
            return {'success': True, 'message': 'Robot paused'}
            
        except Exception as e:
            logger.error(f"Error pausing robot {robot_id}: {e}")
            return {'success': False, 'error': str(e)}
    
    async def resume_robot(self, robot_id: str) -> Dict:
        """Resume a paused robot"""
        try:
            if robot_id not in self.active_robots:
                return {'success': False, 'error': 'Robot not running'}
            
            robot = self.active_robots[robot_id]
            robot.status = RobotStatus.RUNNING
            
            # Unpause container
            if robot.container_id:
                container = self.docker_client.containers.get(robot.container_id)
                container.unpause()
            
            # Update database
            await self.update_robot_status_in_db(robot_id, 'running')
            
            # Notify via Redis
            await self.redis.publish(
                f'robot:{robot_id}:control',
                json.dumps({'action': 'resume'})
            )
            
            return {'success': True, 'message': 'Robot resumed'}
            
        except Exception as e:
            logger.error(f"Error resuming robot {robot_id}: {e}")
            return {'success': False, 'error': str(e)}
    
    async def get_robot_status(self, robot_id: str) -> Dict:
        """Get current status of a robot"""
        if robot_id in self.active_robots:
            robot = self.active_robots[robot_id]
            return {
                'robot_id': robot_id,
                'status': robot.status.value,
                'container_id': robot.container_id,
                'started_at': robot.started_at.isoformat() if robot.started_at else None,
                'last_heartbeat': robot.last_heartbeat.isoformat() if robot.last_heartbeat else None,
                'metrics': robot.metrics,
                'error_count': robot.error_count
            }
        else:
            # Try to get from database
            robot_data = await self.get_robot_from_db(robot_id)
            return {
                'robot_id': robot_id,
                'status': 'inactive',
                'robot_data': robot_data
            }
    
    async def prepare_docker_config(self, robot_id: str, user_id: str, 
                                   robot_settings: Dict, mt5_credentials: Dict,
                                   robot_data: Dict) -> Dict:
        """Prepare Docker container configuration"""
        import os
        
        docker_config = {
            'image': os.getenv('ROBOT_IMAGE', 'trading-robot:latest'),
            'environment': {
                'ROBOT_ID': robot_id,
                'USER_ID': user_id,
                'MT5_LOGIN': mt5_credentials.get('account_number', ''),
                'MT5_PASSWORD': mt5_credentials.get('password_encrypted', ''),
                'MT5_SERVER': mt5_credentials.get('server', ''),
                'RSI_PERIOD': str(robot_settings.get('rsi_period', 14)),
                'RSI_OVERBOUGHT': str(robot_settings.get('rsi_overbought', 70)),
                'RSI_OVERSOLD': str(robot_settings.get('rsi_oversold', 30)),
                'MAX_TRADES_PER_DAY': str(robot_settings.get('max_trades_per_day', 10)),
                'RISK_PER_TRADE': str(robot_settings.get('risk_per_trade', 2.0)),
                'ENABLED_SYMBOLS': ','.join(robot_settings.get('enabled_symbols', ['EURUSD', 'GBPUSD'])),
            },
            'name': f'robot-{robot_id[:8]}',
            'restart_policy': {'Name': 'unless-stopped'},
            'detach': True
        }
        
        return docker_config
    
    async def deploy_robot_container(self, docker_config: Dict) -> docker.models.containers.Container:
        """Deploy a Docker container for the robot"""
        try:
            # Pull image if needed
            try:
                image = self.docker_client.images.get(docker_config['image'])
            except docker.errors.ImageNotFound:
                logger.info(f"Pulling image {docker_config['image']}")
                image = self.docker_client.images.pull(docker_config['image'])
            
            # Create and start container
            container = self.docker_client.containers.create(
                image=docker_config['image'],
                name=docker_config['name'],
                environment=docker_config['environment'],
                restart_policy=docker_config['restart_policy'],
                detach=True
            )
            
            container.start()
            
            # Wait for container to be ready
            for _ in range(30):
                container.reload()
                if container.status == 'running':
                    logs = container.logs(tail=10).decode('utf-8')
                    if 'Robot initialized' in logs or 'Ready' in logs:
                        break
                await asyncio.sleep(1)
            else:
                raise TimeoutError("Container failed to start")
            
            return container
            
        except Exception as e:
            logger.error(f"Failed to deploy container: {e}")
            raise
    
    async def start_robot_monitoring(self, robot_id: str):
        """Start monitoring task for a robot"""
        if robot_id in self._monitoring_tasks:
            return
        
        async def monitor():
            while robot_id in self.active_robots:
                try:
                    robot = self.active_robots[robot_id]
                    
                    # Update heartbeat
                    robot.last_heartbeat = datetime.utcnow()
                    
                    # Get container stats
                    if robot.container_id:
                        stats = await self.get_container_stats(robot.container_id)
                        robot.metrics.update(stats)
                    
                    # Publish metrics to Redis
                    await self.redis.publish(
                        f'robot:{robot_id}:metrics',
                        json.dumps({
                            'robot_id': robot_id,
                            'timestamp': datetime.utcnow().isoformat(),
                            'metrics': robot.metrics,
                            'status': robot.status.value
                        })
                    )
                    
                    await asyncio.sleep(30)  # Update every 30 seconds
                    
                except Exception as e:
                    logger.error(f"Monitoring error for robot {robot_id}: {e}")
                    await asyncio.sleep(60)
        
        task = asyncio.create_task(monitor())
        self._monitoring_tasks[robot_id] = task
    
    async def stop_robot_monitoring(self, robot_id: str):
        """Stop monitoring task for a robot"""
        if robot_id in self._monitoring_tasks:
            task = self._monitoring_tasks[robot_id]
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass
            del self._monitoring_tasks[robot_id]
    
    async def get_container_stats(self, container_id: str) -> Dict:
        """Get container resource usage statistics"""
        try:
            container = self.docker_client.containers.get(container_id)
            stats = container.stats(stream=False)
            
            # Calculate CPU usage
            cpu_stats = stats['cpu_stats']
            precpu_stats = stats['precpu_stats']
            
            cpu_delta = cpu_stats['cpu_usage']['total_usage'] - precpu_stats['cpu_usage']['total_usage']
            system_delta = cpu_stats['system_cpu_usage'] - precpu_stats['system_cpu_usage']
            
            cpu_percent = 0.0
            if system_delta > 0 and cpu_delta > 0:
                cpu_percent = (cpu_delta / system_delta) * 100.0
            
            # Calculate memory usage
            memory_stats = stats['memory_stats']
            memory_usage = memory_stats['usage']
            memory_limit = memory_stats['limit']
            memory_percent = (memory_usage / memory_limit) * 100.0
            
            return {
                'cpu_percent': round(cpu_percent, 2),
                'memory_percent': round(memory_percent, 2),
                'memory_usage_mb': round(memory_usage / 1024 / 1024, 2)
            }
        except Exception as e:
            logger.error(f"Error getting container stats: {e}")
            return {'cpu_percent': 0.0, 'memory_percent': 0.0, 'memory_usage_mb': 0.0}
    
    # Database methods - NOW IMPLEMENTED
    async def check_subscription_active(self, user_id: str) -> bool:
        """Check if user has active subscription"""
        try:
            query = text("""
                SELECT COUNT(*) as count
                FROM subscriptions
                WHERE user_id = :user_id
                AND status = 'active'
                AND current_period_end > NOW()
            """)
            result = await self.db_session.execute(query, {'user_id': user_id})
            row = result.fetchone()
            return row.count > 0 if row else False
        except Exception as e:
            logger.error(f"Error checking subscription: {e}")
            return False
    
    async def get_robot_settings(self, robot_id: str) -> Dict:
        """Get robot settings from database"""
        try:
            query = text("""
                SELECT 
                    rsi_period, rsi_overbought, rsi_oversold, rsi_timeframe,
                    lot_size, risk_per_trade, take_profit_pips, stop_loss_pips,
                    max_trades_per_day, max_trades_per_symbol,
                    daily_loss_limit, daily_profit_limit, max_drawdown_limit,
                    enabled_symbols
                FROM robot_settings
                WHERE robot_id = :robot_id
            """)
            result = await self.db_session.execute(query, {'robot_id': robot_id})
            row = result.fetchone()
            
            if row:
                return {
                    'rsi_period': row.rsi_period,
                    'rsi_overbought': row.rsi_overbought,
                    'rsi_oversold': row.rsi_oversold,
                    'rsi_timeframe': row.rsi_timeframe,
                    'risk_per_trade': float(row.risk_per_trade),
                    'max_trades_per_day': row.max_trades_per_day,
                    'enabled_symbols': row.enabled_symbols or []
                }
            else:
                # Return defaults
                return {
                    'rsi_period': 14,
                    'rsi_overbought': 70,
                    'rsi_oversold': 30,
                    'risk_per_trade': 2.0,
                    'max_trades_per_day': 10,
                    'enabled_symbols': ['EURUSD', 'GBPUSD', 'USDJPY']
                }
        except Exception as e:
            logger.error(f"Error getting robot settings: {e}")
            return {
                'rsi_period': 14,
                'rsi_overbought': 70,
                'rsi_oversold': 30,
                'risk_per_trade': 2.0,
                'max_trades_per_day': 10,
                'enabled_symbols': ['EURUSD', 'GBPUSD']
            }
    
    async def get_mt5_credentials(self, account_id: str, user_id: str) -> Dict:
        """Get MT5 credentials from database"""
        try:
            import sys
            from pathlib import Path
            sys.path.insert(0, str(Path(__file__).parent.parent.parent))
            from shared.encryption import EncryptionService
            encryption = EncryptionService()
            
            query = text("""
                SELECT account_number, credentials_encrypted, server
                FROM trading_accounts
                WHERE id = :account_id AND user_id = :user_id
            """)
            result = await self.db_session.execute(query, {
                'account_id': account_id,
                'user_id': user_id
            })
            row = result.fetchone()
            
            if row:
                # Decrypt credentials
                credentials = encryption.decrypt_dict(row.credentials_encrypted)
                return {
                    'account_number': row.account_number,
                    'password_encrypted': row.credentials_encrypted,  # Keep encrypted for container
                    'server': row.server
                }
            else:
                return {}
        except Exception as e:
            logger.error(f"Error getting MT5 credentials: {e}")
            return {}
    
    async def update_robot_status_in_db(self, robot_id: str, status: str):
        """Update robot status in database"""
        try:
            query = text("""
                UPDATE robots
                SET status = :status, updated_at = NOW()
                WHERE id = :robot_id
            """)
            await self.db_session.execute(query, {
                'status': status,
                'robot_id': robot_id
            })
            await self.db_session.commit()
        except Exception as e:
            logger.error(f"Error updating robot status: {e}")
            await self.db_session.rollback()
    
    async def get_robot_from_db(self, robot_id: str) -> Optional[Dict]:
        """Get robot data from database"""
        try:
            query = text("""
                SELECT id, user_id, trading_account_id, name, version, status,
                    execution_mode, container_id
                FROM robots
                WHERE id = :robot_id
            """)
            result = await self.db_session.execute(query, {'robot_id': robot_id})
            row = result.fetchone()
            
            if row:
                return {
                    'id': str(row.id),
                    'user_id': str(row.user_id),
                    'trading_account_id': str(row.trading_account_id) if row.trading_account_id else None,
                    'name': row.name,
                    'version': row.version,
                    'status': row.status,
                    'execution_mode': row.execution_mode,
                    'container_id': row.container_id
                }
            return None
        except Exception as e:
            logger.error(f"Error getting robot from database: {e}")
            return None
