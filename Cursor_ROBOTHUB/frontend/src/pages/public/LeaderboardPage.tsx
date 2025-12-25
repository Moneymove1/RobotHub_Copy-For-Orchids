import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import {
  Card,
  Table,
  Avatar,
  Tag,
  Select,
  Statistic,
  Row,
  Col,
  Button,
  Tooltip,
  Progress,
} from 'antd';
import {
  TrophyOutlined,
  UserOutlined,
  RiseOutlined,
  FallOutlined,
  TeamOutlined,
  ArrowRightOutlined,
  CrownOutlined,
} from '@ant-design/icons';
import type { ColumnsType } from 'antd/es/table';

interface LeaderboardEntry {
  rank: number;
  id: string;
  name: string;
  avatar?: string;
  profit_percent: number;
  win_rate: number;
  total_trades: number;
  followers: number;
  max_drawdown: number;
  risk_level: 'low' | 'medium' | 'high';
  country?: string;
}

const LeaderboardPage: React.FC = () => {
  const [leaders, setLeaders] = useState<LeaderboardEntry[]>([]);
  const [loading, setLoading] = useState(true);
  const [period, setPeriod] = useState<string>('month');

  useEffect(() => {
    fetchLeaderboard();
  }, [period]);

  const fetchLeaderboard = async () => {
    setLoading(true);
    // Mock data
    setTimeout(() => {
      setLeaders([
        {
          rank: 1,
          id: '1',
          name: 'ProTrader Mike',
          profit_percent: 312.5,
          win_rate: 78.2,
          total_trades: 1542,
          followers: 1243,
          max_drawdown: 8.5,
          risk_level: 'medium',
          country: 'US',
        },
        {
          rank: 2,
          id: '2',
          name: 'TradingMaster',
          profit_percent: 256.8,
          win_rate: 72.1,
          total_trades: 2103,
          followers: 892,
          max_drawdown: 12.3,
          risk_level: 'medium',
          country: 'UK',
        },
        {
          rank: 3,
          id: '3',
          name: 'ForexKing',
          profit_percent: 198.4,
          win_rate: 81.5,
          total_trades: 876,
          followers: 654,
          max_drawdown: 5.2,
          risk_level: 'low',
          country: 'DE',
        },
        {
          rank: 4,
          id: '4',
          name: 'SafeTrader Sarah',
          profit_percent: 145.2,
          win_rate: 85.3,
          total_trades: 534,
          followers: 423,
          max_drawdown: 4.1,
          risk_level: 'low',
          country: 'CA',
        },
        {
          rank: 5,
          id: '5',
          name: 'AggressiveAlex',
          profit_percent: 132.7,
          win_rate: 58.9,
          total_trades: 3241,
          followers: 312,
          max_drawdown: 28.5,
          risk_level: 'high',
          country: 'AU',
        },
        {
          rank: 6,
          id: '6',
          name: 'ScalperPro',
          profit_percent: 98.4,
          win_rate: 65.2,
          total_trades: 5432,
          followers: 287,
          max_drawdown: 15.2,
          risk_level: 'high',
          country: 'JP',
        },
        {
          rank: 7,
          id: '7',
          name: 'SwingMaster',
          profit_percent: 87.6,
          win_rate: 74.8,
          total_trades: 342,
          followers: 198,
          max_drawdown: 9.8,
          risk_level: 'medium',
          country: 'FR',
        },
        {
          rank: 8,
          id: '8',
          name: 'GoldTrader',
          profit_percent: 76.3,
          win_rate: 69.4,
          total_trades: 876,
          followers: 156,
          max_drawdown: 11.2,
          risk_level: 'medium',
          country: 'CH',
        },
        {
          rank: 9,
          id: '9',
          name: 'ConsistentCarl',
          profit_percent: 65.8,
          win_rate: 82.1,
          total_trades: 423,
          followers: 134,
          max_drawdown: 6.5,
          risk_level: 'low',
          country: 'NL',
        },
        {
          rank: 10,
          id: '10',
          name: 'TrendFollower',
          profit_percent: 54.2,
          win_rate: 71.3,
          total_trades: 654,
          followers: 112,
          max_drawdown: 10.3,
          risk_level: 'medium',
          country: 'SG',
        },
      ]);
      setLoading(false);
    }, 500);
  };

  const getRankIcon = (rank: number) => {
    if (rank === 1) return <CrownOutlined className="text-yellow-500 text-xl" />;
    if (rank === 2) return <TrophyOutlined className="text-gray-400 text-lg" />;
    if (rank === 3) return <TrophyOutlined className="text-amber-600 text-lg" />;
    return <span className="text-gray-500">#{rank}</span>;
  };

  const getRiskColor = (risk: string) => {
    switch (risk) {
      case 'low': return 'green';
      case 'medium': return 'orange';
      case 'high': return 'red';
      default: return 'default';
    }
  };

  const columns: ColumnsType<LeaderboardEntry> = [
    {
      title: 'Rank',
      key: 'rank',
      width: 80,
      align: 'center',
      render: (_, record) => getRankIcon(record.rank),
    },
    {
      title: 'Trader',
      key: 'trader',
      render: (_, record) => (
        <div className="flex items-center gap-3">
          <Avatar size={40} icon={<UserOutlined />} />
          <div>
            <div className="font-semibold">{record.name}</div>
            <Tag color={getRiskColor(record.risk_level)} className="text-xs">
              {record.risk_level.toUpperCase()}
            </Tag>
          </div>
        </div>
      ),
    },
    {
      title: 'Profit',
      dataIndex: 'profit_percent',
      key: 'profit',
      sorter: (a, b) => a.profit_percent - b.profit_percent,
      render: (val) => (
        <span className={`font-bold ${val >= 0 ? 'text-green-600' : 'text-red-600'}`}>
          {val >= 0 ? <RiseOutlined /> : <FallOutlined />} {val.toFixed(1)}%
        </span>
      ),
    },
    {
      title: 'Win Rate',
      dataIndex: 'win_rate',
      key: 'win_rate',
      render: (val) => (
        <Tooltip title={`${val}% winning trades`}>
          <Progress percent={val} size="small" strokeColor="#52c41a" />
        </Tooltip>
      ),
    },
    {
      title: 'Trades',
      dataIndex: 'total_trades',
      key: 'trades',
      render: (val) => val.toLocaleString(),
    },
    {
      title: 'Followers',
      dataIndex: 'followers',
      key: 'followers',
      render: (val) => (
        <span className="flex items-center gap-1">
          <TeamOutlined /> {val.toLocaleString()}
        </span>
      ),
    },
    {
      title: 'Max DD',
      dataIndex: 'max_drawdown',
      key: 'drawdown',
      render: (val) => <span className="text-red-500">{val}%</span>,
    },
  ];

  return (
    <div className="min-h-screen bg-gradient-to-b from-gray-900 to-gray-800">
      {/* Header */}
      <header className="bg-transparent">
        <div className="max-w-7xl mx-auto px-4 py-4 flex justify-between items-center">
          <Link to="/" className="text-2xl font-bold text-white">
            RobotTraderHub
          </Link>
          <div className="flex items-center gap-4">
            <Link to="/login">
              <Button ghost>Login</Button>
            </Link>
            <Link to="/register">
              <Button type="primary">Get Started</Button>
            </Link>
          </div>
        </div>
      </header>

      {/* Hero */}
      <section className="py-16 text-center text-white">
        <div className="max-w-4xl mx-auto px-4">
          <TrophyOutlined className="text-6xl text-yellow-500 mb-4" />
          <h1 className="text-4xl md:text-5xl font-bold mb-4">
            Top Traders Leaderboard
          </h1>
          <p className="text-xl text-gray-300 mb-8">
            Discover and copy the best performing traders on our platform
          </p>
        </div>
      </section>

      {/* Stats */}
      <section className="py-8">
        <div className="max-w-7xl mx-auto px-4">
          <Row gutter={16} justify="center">
            <Col xs={12} md={6}>
              <Card className="text-center bg-gray-800 border-gray-700">
                <Statistic
                  title={<span className="text-gray-400">Total Traders</span>}
                  value={2547}
                  valueStyle={{ color: '#fff' }}
                />
              </Card>
            </Col>
            <Col xs={12} md={6}>
              <Card className="text-center bg-gray-800 border-gray-700">
                <Statistic
                  title={<span className="text-gray-400">Avg. Monthly Return</span>}
                  value={24.5}
                  suffix="%"
                  valueStyle={{ color: '#52c41a' }}
                />
              </Card>
            </Col>
            <Col xs={12} md={6}>
              <Card className="text-center bg-gray-800 border-gray-700">
                <Statistic
                  title={<span className="text-gray-400">Copy Traders</span>}
                  value={12453}
                  valueStyle={{ color: '#fff' }}
                />
              </Card>
            </Col>
            <Col xs={12} md={6}>
              <Card className="text-center bg-gray-800 border-gray-700">
                <Statistic
                  title={<span className="text-gray-400">Total Copied Volume</span>}
                  value={45.2}
                  suffix="M"
                  prefix="$"
                  valueStyle={{ color: '#1890ff' }}
                />
              </Card>
            </Col>
          </Row>
        </div>
      </section>

      {/* Leaderboard */}
      <section className="py-8 pb-24">
        <div className="max-w-7xl mx-auto px-4">
          <Card className="shadow-xl">
            <div className="flex justify-between items-center mb-6">
              <h2 className="text-xl font-bold m-0">Top Performers</h2>
              <Select
                value={period}
                onChange={setPeriod}
                style={{ width: 150 }}
                options={[
                  { value: 'week', label: 'This Week' },
                  { value: 'month', label: 'This Month' },
                  { value: 'quarter', label: 'This Quarter' },
                  { value: 'year', label: 'This Year' },
                  { value: 'all', label: 'All Time' },
                ]}
              />
            </div>

            <Table
              columns={columns}
              dataSource={leaders}
              rowKey="id"
              loading={loading}
              pagination={false}
              className="leaderboard-table"
            />

            <div className="mt-8 text-center">
              <Link to="/register">
                <Button type="primary" size="large" icon={<ArrowRightOutlined />}>
                  Start Copy Trading
                </Button>
              </Link>
            </div>
          </Card>
        </div>
      </section>

      {/* Footer */}
      <footer className="bg-gray-900 text-white py-8 border-t border-gray-700">
        <div className="max-w-7xl mx-auto px-4 text-center">
          <p className="text-gray-400">
            &copy; 2024 RobotTraderHub. All rights reserved.
          </p>
        </div>
      </footer>
    </div>
  );
};

export default LeaderboardPage;

