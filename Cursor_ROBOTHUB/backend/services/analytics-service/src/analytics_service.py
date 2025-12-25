"""
Analytics Service
Provides analytics, reporting, and metrics
"""
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class AnalyticsService:
    """Service for analytics and reporting"""
    
    def __init__(self, db_session: AsyncSession):
        self.db_session = db_session
    
    async def get_user_dashboard_stats(self, user_id: str) -> Dict:
        """Get dashboard statistics for a user"""
        try:
            # Get robot stats
            robot_query = text("""
                SELECT 
                    COUNT(*) as total_robots,
                    COUNT(*) FILTER (WHERE status = 'active') as active_robots,
                    SUM(total_pnl) as total_pnl
                FROM robots
                WHERE user_id = :user_id
            """)
            robot_result = await self.db_session.execute(robot_query, {'user_id': user_id})
            robot_stats = robot_result.fetchone()
            
            # Get trade stats
            trade_query = text("""
                SELECT 
                    COUNT(*) as total_trades,
                    COUNT(*) FILTER (WHERE status = 'open') as open_trades,
                    SUM(pnl) FILTER (WHERE status = 'closed') as total_pnl,
                    AVG(pnl) FILTER (WHERE status = 'closed') as avg_pnl
                FROM trades
                WHERE user_id = :user_id
            """)
            trade_result = await self.db_session.execute(trade_query, {'user_id': user_id})
            trade_stats = trade_result.fetchone()
            
            # Get subscription stats
            sub_query = text("""
                SELECT COUNT(*) as active_subscriptions
                FROM subscriptions
                WHERE user_id = :user_id AND status = 'active'
            """)
            sub_result = await self.db_session.execute(sub_query, {'user_id': user_id})
            sub_stats = sub_result.fetchone()
            
            return {
                'robots': {
                    'total': robot_stats.total_robots or 0,
                    'active': robot_stats.active_robots or 0,
                    'total_pnl': float(robot_stats.total_pnl or 0)
                },
                'trades': {
                    'total': trade_stats.total_trades or 0,
                    'open': trade_stats.open_trades or 0,
                    'total_pnl': float(trade_stats.total_pnl or 0),
                    'avg_pnl': float(trade_stats.avg_pnl or 0)
                },
                'subscriptions': {
                    'active': sub_stats.active_subscriptions or 0
                }
            }
            
        except Exception as e:
            logger.error(f"Error getting dashboard stats: {e}")
            return {}
    
    async def get_performance_chart_data(self, user_id: str, days: int = 30) -> List[Dict]:
        """Get performance chart data for a user"""
        try:
            from_date = datetime.utcnow() - timedelta(days=days)
            
            query = text("""
                SELECT 
                    DATE(exit_time) as date,
                    SUM(pnl) as daily_pnl,
                    COUNT(*) as daily_trades
                FROM trades
                WHERE user_id = :user_id 
                AND status = 'closed'
                AND exit_time >= :from_date
                GROUP BY DATE(exit_time)
                ORDER BY date ASC
            """)
            
            result = await self.db_session.execute(query, {
                'user_id': user_id,
                'from_date': from_date
            })
            
            chart_data = []
            cumulative_pnl = 0
            
            for row in result.fetchall():
                daily_pnl = float(row.daily_pnl or 0)
                cumulative_pnl += daily_pnl
                
                chart_data.append({
                    'date': row.date.isoformat() if row.date else None,
                    'daily_pnl': daily_pnl,
                    'cumulative_pnl': cumulative_pnl,
                    'trades': row.daily_trades or 0
                })
            
            return chart_data
            
        except Exception as e:
            logger.error(f"Error getting performance chart data: {e}")
            return []
    
    async def get_robot_performance_report(self, robot_id: str, period_days: int = 30) -> Dict:
        """Get performance report for a robot"""
        try:
            from_date = datetime.utcnow() - timedelta(days=period_days)
            
            query = text("""
                SELECT 
                    COUNT(*) as total_trades,
                    COUNT(*) FILTER (WHERE status = 'closed') as closed_trades,
                    COUNT(*) FILTER (WHERE status = 'open') as open_trades,
                    SUM(pnl) FILTER (WHERE status = 'closed') as total_pnl,
                    AVG(pnl) FILTER (WHERE status = 'closed') as avg_pnl,
                    MAX(pnl) FILTER (WHERE status = 'closed') as max_pnl,
                    MIN(pnl) FILTER (WHERE status = 'closed') as min_pnl,
                    COUNT(*) FILTER (WHERE status = 'closed' AND pnl > 0) as winning_trades,
                    COUNT(*) FILTER (WHERE status = 'closed' AND pnl < 0) as losing_trades
                FROM trades
                WHERE robot_id = :robot_id
                AND entry_time >= :from_date
            """)
            
            result = await self.db_session.execute(query, {
                'robot_id': robot_id,
                'from_date': from_date
            })
            row = result.fetchone()
            
            closed_trades = row.closed_trades or 0
            winning_trades = row.winning_trades or 0
            win_rate = (winning_trades / closed_trades * 100) if closed_trades > 0 else 0
            
            return {
                'total_trades': row.total_trades or 0,
                'closed_trades': closed_trades,
                'open_trades': row.open_trades or 0,
                'total_pnl': float(row.total_pnl or 0),
                'avg_pnl': float(row.avg_pnl or 0),
                'max_pnl': float(row.max_pnl or 0),
                'min_pnl': float(row.min_pnl or 0),
                'win_rate': round(win_rate, 2),
                'winning_trades': winning_trades,
                'losing_trades': row.losing_trades or 0,
                'period_days': period_days
            }
            
        except Exception as e:
            logger.error(f"Error getting robot performance report: {e}")
            return {}
    
    async def get_global_statistics(self) -> Dict:
        """Get global platform statistics"""
        try:
            # User stats
            user_query = text("SELECT COUNT(*) as total_users FROM users WHERE status = 'active'")
            user_result = await self.db_session.execute(user_query)
            total_users = user_result.scalar_one() or 0
            
            # Robot stats
            robot_query = text("""
                SELECT 
                    COUNT(*) as total_robots,
                    COUNT(*) FILTER (WHERE status = 'active') as active_robots
                FROM robots
            """)
            robot_result = await self.db_session.execute(robot_query)
            robot_row = robot_result.fetchone()
            
            # Trade stats
            trade_query = text("""
                SELECT 
                    COUNT(*) as total_trades,
                    SUM(pnl) FILTER (WHERE status = 'closed') as total_pnl
                FROM trades
            """)
            trade_result = await self.db_session.execute(trade_query)
            trade_row = trade_result.fetchone()
            
            return {
                'users': {
                    'total': total_users
                },
                'robots': {
                    'total': robot_row.total_robots or 0,
                    'active': robot_row.active_robots or 0
                },
                'trades': {
                    'total': trade_row.total_trades or 0,
                    'total_pnl': float(trade_row.total_pnl or 0)
                }
            }
            
        except Exception as e:
            logger.error(f"Error getting global statistics: {e}")
            return {}

