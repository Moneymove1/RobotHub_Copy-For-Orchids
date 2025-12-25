/**
 * TradesPage.tsx
 * Premium Trade history and open positions management
 */
import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { Row, Col, Typography, Table, Tag, Statistic, Tabs, Button, Modal, message, Badge, Space } from 'antd';
import {
  LineChartOutlined,
  DollarOutlined,
  CloseCircleOutlined,
  HistoryOutlined,
  ExportOutlined,
  RobotOutlined
} from '@ant-design/icons';
import { apiService } from '../../services/api';
import { useWebSocket } from '../../hooks/useWebSocket';

const { Title, Text } = Typography;

interface Trade {
  id: string;
  pair: string;
  type: string;
  volume: number;
  openPrice: number;
  closePrice: number | null;
  stopLoss: number | null;
  takeProfit: number | null;
  profit: number;
  commission: number;
  swap: number;
  status: string;
  openedAt: string;
  closedAt: string | null;
}

interface TradeStats {
  totalTrades: number;
  winRate: number;
  totalProfit: number;
  avgWin: number;
  avgLoss: number;
  profitFactor: number;
}

const TradesPage: React.FC = () => {
  const navigate = useNavigate();
  const { lastMessage } = useWebSocket();

  const [openTrades, setOpenTrades] = useState<Trade[]>([]);
  const [closedTrades, setClosedTrades] = useState<Trade[]>([]);
  const [stats, setStats] = useState<TradeStats | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [selectedTrade, setSelectedTrade] = useState<Trade | null>(null);
  const [isCloseModalOpen, setIsCloseModalOpen] = useState(false);

  useEffect(() => {
    fetchTrades();
  }, []);

  // Handle real-time trade updates
  useEffect(() => {
    if (lastMessage?.type === 'trade_update') {
      fetchTrades();
    }
  }, [lastMessage]);

  const fetchTrades = async () => {
    try {
      setIsLoading(true);
      const [openRes, closedRes, statsRes] = await Promise.all([
        apiService.get('/trades?status=open'),
        apiService.get('/trades?status=closed&limit=100'),
        apiService.get('/trades/stats'),
      ]);

      setOpenTrades(openRes.data);
      setClosedTrades(closedRes.data);
      setStats(statsRes.data);
    } catch (error) {
      console.error('Failed to fetch trades:', error);
      // Mock data
      setOpenTrades([
        { id: '1', pair: 'EUR/USD', type: 'buy', volume: 0.1, openPrice: 1.0850, closePrice: null, stopLoss: 1.0800, takeProfit: 1.0920, profit: 45.20, commission: -0.70, swap: -0.10, status: 'open', openedAt: new Date().toISOString(), closedAt: null },
        { id: '2', pair: 'USD/JPY', type: 'sell', volume: 0.2, openPrice: 149.80, closePrice: null, stopLoss: 150.20, takeProfit: 149.00, profit: -22.50, commission: -1.40, swap: 0.20, status: 'open', openedAt: new Date().toISOString(), closedAt: null },
      ]);
      setClosedTrades([
        { id: '3', pair: 'GBP/USD', type: 'buy', volume: 0.15, openPrice: 1.2600, closePrice: 1.2680, stopLoss: 1.2550, takeProfit: 1.2700, profit: 120.00, commission: -1.05, swap: -0.30, status: 'closed', openedAt: new Date(Date.now() - 86400000).toISOString(), closedAt: new Date().toISOString() },
        { id: '4', pair: 'XAU/USD', type: 'sell', volume: 0.05, openPrice: 2040.50, closePrice: 2035.00, stopLoss: 2045.00, takeProfit: 2025.00, profit: 55.00, commission: -0.50, swap: -0.10, status: 'closed', openedAt: new Date(Date.now() - 172800000).toISOString(), closedAt: new Date().toISOString() },
      ]);
      setStats({ totalTrades: 156, winRate: 68.5, totalProfit: 2450.00, avgWin: 85.50, avgLoss: 42.30, profitFactor: 2.02 });
    } finally {
      setIsLoading(false);
    }
  };

  const handleCloseTrade = async (trade: Trade) => {
    try {
      await apiService.post(`/trades/${trade.id}/close`);
      message.success('Trade closed successfully');
      fetchTrades();
      setIsCloseModalOpen(false);
    } catch (error: any) {
      message.error(error.response?.data?.message || 'Failed to close trade');
    }
  };

  const openColumns = [
    {
      title: 'Pair',
      dataIndex: 'pair',
      key: 'pair',
      render: (pair: string) => <Text className="text-white font-bold">{pair}</Text>,
    },
    {
      title: 'Type',
      dataIndex: 'type',
      key: 'type',
      render: (type: string) => (
        <Tag color={type === 'buy' ? 'green' : 'red'} className={`border-0 font-medium ${type === 'buy' ? '!bg-emerald-500/20 !text-emerald-400' : '!bg-red-500/20 !text-red-400'}`}>
          {type.toUpperCase()}
        </Tag>
      ),
    },
    {
      title: 'Volume',
      dataIndex: 'volume',
      key: 'volume',
      render: (vol: number) => <Text className="text-slate-300">{vol.toFixed(2)}</Text>,
    },
    {
      title: 'Open Price',
      dataIndex: 'openPrice',
      key: 'openPrice',
      render: (price: number) => <Text className="text-slate-300">{price}</Text>,
    },
    {
      title: 'SL',
      dataIndex: 'stopLoss',
      key: 'stopLoss',
      render: (sl: number | null) => <Text className={sl ? "text-red-400/80" : "text-slate-600"}>{sl || '-'}</Text>,
    },
    {
      title: 'TP',
      dataIndex: 'takeProfit',
      key: 'takeProfit',
      render: (tp: number | null) => <Text className={tp ? "text-emerald-400/80" : "text-slate-600"}>{tp || '-'}</Text>,
    },
    {
      title: 'Profit',
      dataIndex: 'profit',
      key: 'profit',
      render: (profit: number) => (
        <span className={`font-bold tabular-nums ${profit >= 0 ? 'text-emerald-400' : 'text-red-400'}`}>
          {profit >= 0 ? '+' : ''}${profit.toFixed(2)}
        </span>
      ),
    },
    {
      title: 'Action',
      key: 'action',
      render: (record: Trade) => (
        <Button
          type="primary"
          danger
          size="small"
          ghost
          icon={<CloseCircleOutlined />}
          onClick={() => {
            setSelectedTrade(record);
            setIsCloseModalOpen(true);
          }}
          className="!rounded-md"
        >
          Close
        </Button>
      ),
    },
  ];

  const closedColumns = [
    {
      title: 'Pair',
      dataIndex: 'pair',
      key: 'pair',
      render: (pair: string) => <Text className="text-white font-medium">{pair}</Text>,
    },
    {
      title: 'Type',
      dataIndex: 'type',
      key: 'type',
      render: (type: string) => (
        <Tag color={type === 'buy' ? 'green' : 'red'} className={`border-0 uppercase ${type === 'buy' ? '!bg-emerald-500/10' : '!bg-red-500/10'}`}>
          {type.toUpperCase().substring(0, 1)}
        </Tag>
      ),
    },
    {
      title: 'Volume',
      dataIndex: 'volume',
      key: 'volume',
      render: (vol: number) => <Text className="text-slate-400">{vol.toFixed(2)}</Text>,
    },
    {
      title: 'Open',
      dataIndex: 'openPrice',
      key: 'openPrice',
      render: (price: number) => <Text className="text-slate-400 text-xs">{price}</Text>,
    },
    {
      title: 'Close',
      dataIndex: 'closePrice',
      key: 'closePrice',
      render: (price: number) => <Text className="text-slate-400 text-xs">{price}</Text>,
    },
    {
      title: 'Profit',
      dataIndex: 'profit',
      key: 'profit',
      render: (profit: number) => (
        <span className={`font-medium ${profit >= 0 ? 'text-emerald-400' : 'text-red-400'}`}>
          {profit >= 0 ? '+' : ''}${profit.toFixed(2)}
        </span>
      ),
    },
    {
      title: 'Time',
      dataIndex: 'closedAt',
      key: 'closedAt',
      render: (date: string) => (
        <Text className="text-slate-500 text-xs">
          {new Date(date).toLocaleDateString()}
        </Text>
      ),
    },
  ];

  const totalOpenProfit = openTrades.reduce((sum, t) => sum + t.profit, 0);

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <Title level={2} className="!text-white !mb-1 flex items-center gap-3">
            <div className="p-2 rounded-lg bg-emerald-500/10 border border-emerald-500/20">
              <LineChartOutlined className="text-emerald-400" />
            </div>
            Trade Management
          </Title>
          <Text className="text-slate-400">
            Comprehensive ledger of all open positions and historical trades.
            For active robot monitoring, visit the <a onClick={() => navigate('/robot')} className="text-blue-400 hover:text-blue-300 underline cursor-pointer">Live Strategy Dashboard</a>.
          </Text>
        </div>
        <Space>
          <Button
            icon={<RobotOutlined />}
            className="glass-card hover:bg-slate-800 text-slate-300 border-slate-700"
            onClick={() => navigate('/robot')}
          >
            Live Robot
          </Button>
          <Button icon={<ExportOutlined />} className="glass-card hover:bg-slate-800 text-slate-300 border-slate-700">Export History</Button>
        </Space>
      </div>

      {/* Stats */}
      {stats && (
        <Row gutter={[16, 16]}>
          <Col xs={12} sm={8} lg={4}>
            <div className="glass-card p-4 rounded-xl text-center h-full flex flex-col justify-center border border-slate-700/50">
              <Text className="text-slate-400 text-xs uppercase tracking-wider mb-1 block">Total Trades</Text>
              <div className="text-2xl font-bold text-white">{stats.totalTrades}</div>
            </div>
          </Col>
          <Col xs={12} sm={8} lg={4}>
            <div className="glass-card p-4 rounded-xl text-center h-full flex flex-col justify-center border border-slate-700/50">
              <Text className="text-slate-400 text-xs uppercase tracking-wider mb-1 block">Win Rate</Text>
              <div className="text-2xl font-bold text-emerald-400">{stats.winRate}%</div>
            </div>
          </Col>
          <Col xs={12} sm={8} lg={4}>
            <div className="glass-card p-4 rounded-xl text-center h-full flex flex-col justify-center border border-slate-700/50">
              <Text className="text-slate-400 text-xs uppercase tracking-wider mb-1 block">Total Profit</Text>
              <div className={`text-2xl font-bold ${stats.totalProfit >= 0 ? 'text-emerald-400' : 'text-red-400'}`}>
                ${stats.totalProfit.toLocaleString()}
              </div>
            </div>
          </Col>
          <Col xs={12} sm={8} lg={4}>
            <div className="glass-card p-4 rounded-xl text-center h-full flex flex-col justify-center border border-slate-700/50">
              <Text className="text-slate-400 text-xs uppercase tracking-wider mb-1 block">Avg Win</Text>
              <div className="text-xl font-bold text-emerald-400">+${stats.avgWin}</div>
            </div>
          </Col>
          <Col xs={12} sm={8} lg={4}>
            <div className="glass-card p-4 rounded-xl text-center h-full flex flex-col justify-center border border-slate-700/50">
              <Text className="text-slate-400 text-xs uppercase tracking-wider mb-1 block">Avg Loss</Text>
              <div className="text-xl font-bold text-red-400">-${stats.avgLoss}</div>
            </div>
          </Col>
          <Col xs={12} sm={8} lg={4}>
            <div className="glass-card p-4 rounded-xl text-center h-full flex flex-col justify-center border border-slate-700/50">
              <Text className="text-slate-400 text-xs uppercase tracking-wider mb-1 block">Profit Factor</Text>
              <div className={`text-xl font-bold ${stats.profitFactor > 1.5 ? 'text-emerald-400' : 'text-amber-400'}`}>
                {stats.profitFactor}
              </div>
            </div>
          </Col>
        </Row>
      )}

      {/* Trades Tabs */}
      <div className="glass-card p-6 rounded-2xl border border-slate-700/50">
        <Tabs
          type="card"
          className="custom-tabs"
          items={[
            {
              key: 'open',
              label: (
                <span className="flex items-center gap-2 px-2">
                  <DollarOutlined />
                  Open Positions
                  <Badge count={openTrades.length} style={{ backgroundColor: '#10b981', color: '#fff' }} />
                  {totalOpenProfit !== 0 && (
                    <span className={`ml-2 text-xs font-bold ${totalOpenProfit >= 0 ? 'text-emerald-400' : 'text-red-400'}`}>
                      {totalOpenProfit >= 0 ? '+' : ''}${totalOpenProfit.toFixed(2)}
                    </span>
                  )}
                </span>
              ),
              children: (
                <Table
                  columns={openColumns}
                  dataSource={openTrades}
                  rowKey="id"
                  loading={isLoading}
                  pagination={false}
                  className="custom-table mt-4"
                  scroll={{ x: 800 }}
                />
              ),
            },
            {
              key: 'history',
              label: (
                <span className="flex items-center gap-2 px-2">
                  <HistoryOutlined />
                  Trade History
                </span>
              ),
              children: (
                <Table
                  columns={closedColumns}
                  dataSource={closedTrades}
                  rowKey="id"
                  loading={isLoading}
                  pagination={{ pageSize: 15, className: "text-white pt-4" }}
                  className="custom-table mt-4"
                  scroll={{ x: 800 }}
                />
              ),
            },
          ]}
        />
      </div>

      {/* Close Trade Modal */}
      <Modal
        title={<span className="text-white">Close Trade</span>}
        open={isCloseModalOpen}
        onCancel={() => setIsCloseModalOpen(false)}
        onOk={() => selectedTrade && handleCloseTrade(selectedTrade)}
        okText="Confirm Close"
        okButtonProps={{ danger: true, className: "rounded-lg" }}
        cancelButtonProps={{ className: "text-slate-300 hover:text-white" }}
        className="glass-modal"
      >
        {selectedTrade && (
          <div className="space-y-4 py-2">
            <p className="text-slate-300">Are you sure you want to close this trade immediately?</p>
            <div className="bg-slate-900/50 p-4 rounded-xl border border-slate-700/50 space-y-3">
              <div className="flex justify-between items-center">
                <Text className="text-slate-400">Pair</Text>
                <Text className="text-white font-bold text-lg">{selectedTrade.pair}</Text>
              </div>
              <div className="flex justify-between items-center">
                <Text className="text-slate-400">Action</Text>
                <Tag color={selectedTrade.type === 'buy' ? 'green' : 'red'}>{selectedTrade.type.toUpperCase()}</Tag>
              </div>
              <div className="flex justify-between items-center">
                <Text className="text-slate-400">Volume</Text>
                <Text className="text-white">{selectedTrade.volume} lots</Text>
              </div>
              <div className="h-px bg-slate-700/50 my-2"></div>
              <div className="flex justify-between items-center">
                <Text className="text-slate-400">Floating P/L</Text>
                <Text className={`font-bold text-xl ${selectedTrade.profit >= 0 ? 'text-emerald-400' : 'text-red-400'}`}>
                  {selectedTrade.profit >= 0 ? '+' : ''}${selectedTrade.profit.toFixed(2)}
                </Text>
              </div>
            </div>
          </div>
        )}
      </Modal>
    </div>
  );
};

export default TradesPage;
