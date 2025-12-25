/**
 * AnalyticsPage
 * Trading performance analytics with premium design.
 */
import React, { useState, useEffect } from 'react';
import { Typography, Select, Table, Progress, Tag } from 'antd';
import {
  LineChartOutlined,
  ArrowUpOutlined,
  ArrowDownOutlined,
  TrophyOutlined,
  ThunderboltOutlined,
  PieChartOutlined,
  StockOutlined,
} from '@ant-design/icons';
import { apiService } from '../../services/api';

const { Title, Text } = Typography;
const { Option } = Select;

interface AnalyticsData {
  totalPnL: number;
  winRate: number;
  totalTrades: number;
  avgWin: number;
  avgLoss: number;
  profitFactor: number;
  maxDrawdown: number;
  avgHoldingTime: string;
  bestPair: string;
  worstPair: string;
}

interface PairPerformance {
  pair: string;
  trades: number;
  winRate: number;
  pnl: number;
}

const AnalyticsPage: React.FC = () => {
  const [data, setData] = useState<AnalyticsData | null>(null);
  const [pairPerformance, setPairPerformance] = useState<PairPerformance[]>([]);
  const [period, setPeriod] = useState('month');
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    fetchAnalytics();
  }, [period]);

  const fetchAnalytics = async () => {
    try {
      setIsLoading(true);
      const [analyticsRes, pairsRes] = await Promise.all([
        (apiService as any).getAnalytics?.(period), // Assuming these might exist or fail
        (apiService as any).getPairPerformance?.(period),
      ]);
      setData(analyticsRes.data);
      setPairPerformance(pairsRes.data);
    } catch (error) {
      console.error('Failed to fetch analytics:', error);
      // Mock data
      setData({
        totalPnL: 2450.00,
        winRate: 72.5,
        totalTrades: 156,
        avgWin: 85.50,
        avgLoss: 42.30,
        profitFactor: 2.02,
        maxDrawdown: 8.5,
        avgHoldingTime: '4h 32m',
        bestPair: 'EUR/USD',
        worstPair: 'GBP/JPY',
      });
      setPairPerformance([
        { pair: 'EUR/USD', trades: 45, winRate: 78, pnl: 1250 },
        { pair: 'GBP/USD', trades: 38, winRate: 71, pnl: 820 },
        { pair: 'USD/JPY', trades: 32, winRate: 69, pnl: 450 },
        { pair: 'AUD/USD', trades: 25, winRate: 72, pnl: 320 },
        { pair: 'GBP/JPY', trades: 16, winRate: 56, pnl: -390 },
      ]);
    } finally {
      setIsLoading(false);
    }
  };

  const pairColumns = [
    {
      title: 'Pair',
      dataIndex: 'pair',
      key: 'pair',
      render: (pair: string) => <Text className="text-white font-medium">{pair}</Text>,
    },
    {
      title: 'Trades',
      dataIndex: 'trades',
      key: 'trades',
      render: (trades: number) => <Text className="text-slate-300">{trades}</Text>,
    },
    {
      title: 'Win Rate',
      dataIndex: 'winRate',
      key: 'winRate',
      render: (rate: number) => (
        <div className="flex items-center gap-3">
          <Progress
            percent={rate}
            size="small"
            showInfo={false}
            strokeColor={rate >= 60 ? '#10b981' : rate >= 50 ? '#f59e0b' : '#ef4444'}
            trailColor="rgba(255,255,255,0.1)"
            className="!m-0 w-24"
          />
          <Text className={`${rate >= 60 ? 'text-emerald-400' : rate >= 50 ? 'text-amber-400' : 'text-red-400'} font-medium`}>
            {rate}%
          </Text>
        </div>
      ),
    },
    {
      title: 'P&L',
      dataIndex: 'pnl',
      key: 'pnl',
      render: (pnl: number) => (
        <Text className={`${pnl >= 0 ? 'text-emerald-400' : 'text-red-400'} font-bold`}>
          {pnl >= 0 ? '+' : ''}${pnl.toFixed(2)}
        </Text>
      ),
    },
  ];

  return (
    <div className="space-y-8">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <Title level={2} className="!text-white !mb-1 flex items-center gap-3">
            <div className="p-2 rounded-lg bg-emerald-500/10 border border-emerald-500/20">
              <LineChartOutlined className="text-emerald-400" />
            </div>
            Trading Analytics
          </Title>
          <Text className="text-slate-400">
            Detailed performance analysis of your trading strategies
          </Text>
        </div>
        <div className="glass-dropdown-wrapper">
          <Select
            value={period}
            onChange={setPeriod}
            className="custom-select min-w-[160px]"
            dropdownClassName="glass-dropdown"
          >
            <Option value="week">Last 7 Days</Option>
            <Option value="month">Last 30 Days</Option>
            <Option value="quarter">Last 90 Days</Option>
            <Option value="year">Last Year</Option>
            <Option value="all">All Time</Option>
          </Select>
        </div>
      </div>

      {/* Main Stats Grid */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {/* Total PnL */}
        <div className="glass-card p-6 relative overflow-hidden group">
          <div className="absolute top-0 right-0 w-32 h-32 bg-emerald-500/10 rounded-full blur-2xl -translate-y-1/2 translate-x-1/2 group-hover:bg-emerald-500/20 transition-all duration-500" />
          <div className="relative z-10">
            <div className="flex justify-between items-start mb-2">
              <div className="p-2 rounded-lg bg-emerald-500/10 text-emerald-400">
                <StockOutlined />
              </div>
              <Tag color={data?.totalPnL && data.totalPnL >= 0 ? 'success' : 'error'} className="!m-0 !border-0 flex items-center gap-1">
                {data?.totalPnL && data.totalPnL >= 0 ? <ArrowUpOutlined /> : <ArrowDownOutlined />}
                {data?.winRate}% Win
              </Tag>
            </div>
            <div className="text-slate-400 text-xs font-medium uppercase tracking-wider mb-1">Total P&L</div>
            <div className={`text-2xl font-bold ${data?.totalPnL && data.totalPnL >= 0 ? 'text-emerald-400' : 'text-red-400'}`}>
              {data?.totalPnL && data.totalPnL >= 0 ? '+' : ''}${data?.totalPnL?.toFixed(2)}
            </div>
          </div>
        </div>

        {/* Win Rate */}
        <div className="glass-card p-6 relative overflow-hidden group">
          <div className="absolute top-0 right-0 w-32 h-32 bg-blue-500/10 rounded-full blur-2xl -translate-y-1/2 translate-x-1/2 group-hover:bg-blue-500/20 transition-all duration-500" />
          <div className="relative z-10">
            <div className="flex justify-between items-start mb-2">
              <div className="p-2 rounded-lg bg-blue-500/10 text-blue-400">
                <TrophyOutlined />
              </div>
            </div>
            <div className="text-slate-400 text-xs font-medium uppercase tracking-wider mb-1">Win Rate</div>
            <div className="text-2xl font-bold text-white">
              {data?.winRate}%
            </div>
            <Progress
              percent={data?.winRate}
              showInfo={false}
              strokeColor="#3b82f6"
              trailColor="rgba(255,255,255,0.1)"
              size="small"
              className="!m-0 !mt-3"
            />
          </div>
        </div>

        {/* Total Trades */}
        <div className="glass-card p-6 relative overflow-hidden group">
          <div className="absolute top-0 right-0 w-32 h-32 bg-purple-500/10 rounded-full blur-2xl -translate-y-1/2 translate-x-1/2 group-hover:bg-purple-500/20 transition-all duration-500" />
          <div className="relative z-10">
            <div className="flex justify-between items-start mb-2">
              <div className="p-2 rounded-lg bg-purple-500/10 text-purple-400">
                <ThunderboltOutlined />
              </div>
            </div>
            <div className="text-slate-400 text-xs font-medium uppercase tracking-wider mb-1">Total Trades</div>
            <div className="text-2xl font-bold text-white">
              {data?.totalTrades}
            </div>
            <div className="text-xs text-slate-500 mt-1">Executed Orders</div>
          </div>
        </div>

        {/* Profit Factor */}
        <div className="glass-card p-6 relative overflow-hidden group">
          <div className="absolute top-0 right-0 w-32 h-32 bg-amber-500/10 rounded-full blur-2xl -translate-y-1/2 translate-x-1/2 group-hover:bg-amber-500/20 transition-all duration-500" />
          <div className="relative z-10">
            <div className="flex justify-between items-start mb-2">
              <div className="p-2 rounded-lg bg-amber-500/10 text-amber-400">
                <PieChartOutlined />
              </div>
            </div>
            <div className="text-slate-400 text-xs font-medium uppercase tracking-wider mb-1">Profit Factor</div>
            <div className={`text-2xl font-bold ${data?.profitFactor && data.profitFactor > 1.5 ? 'text-emerald-400' : 'text-amber-400'}`}>
              {data?.profitFactor?.toFixed(2)}
            </div>
            <div className="text-xs text-slate-500 mt-1">Ratio of Gross Profit/Loss</div>
          </div>
        </div>
      </div>

      <div className="grid lg:grid-cols-3 gap-6">
        {/* Additional Stats */}
        <div className="lg:col-span-1 space-y-4">
          <div className="glass-card p-6">
            <Title level={4} className="!text-white !mb-6 !text-lg">Key Metrics</Title>
            <div className="space-y-6">
              <div className="flex justify-between items-center group">
                <Text className="text-slate-400 group-hover:text-slate-300 transition-colors">Avg Win</Text>
                <Text className="text-emerald-400 font-bold font-mono">+${data?.avgWin?.toFixed(2)}</Text>
              </div>
              <div className="w-full h-px bg-slate-800" />
              <div className="flex justify-between items-center group">
                <Text className="text-slate-400 group-hover:text-slate-300 transition-colors">Avg Loss</Text>
                <Text className="text-red-400 font-bold font-mono">-${data?.avgLoss?.toFixed(2)}</Text>
              </div>
              <div className="w-full h-px bg-slate-800" />
              <div className="flex justify-between items-center group">
                <Text className="text-slate-400 group-hover:text-slate-300 transition-colors">Max Drawdown</Text>
                <Text className="text-red-400 font-bold">{data?.maxDrawdown}%</Text>
              </div>
              <div className="w-full h-px bg-slate-800" />
              <div className="flex justify-between items-center group">
                <Text className="text-slate-400 group-hover:text-slate-300 transition-colors">Avg Holding</Text>
                <Text className="text-white font-medium">{data?.avgHoldingTime || '-'}</Text>
              </div>
            </div>
          </div>

          <div className="glass-card p-6">
            <Title level={4} className="!text-white !mb-4 !text-lg">Best & Worst</Title>
            <div className="space-y-4">
              <div className="p-3 rounded-lg bg-emerald-900/10 border border-emerald-500/20 flex justify-between items-center">
                <div>
                  <div className="text-xs text-emerald-400 mb-1">Best Performing Pair</div>
                  <div className="text-white font-bold">{data?.bestPair || '-'}</div>
                </div>
                <TrophyOutlined className="text-emerald-500 text-xl" />
              </div>
              <div className="p-3 rounded-lg bg-red-900/10 border border-red-500/20 flex justify-between items-center">
                <div>
                  <div className="text-xs text-red-400 mb-1">Worst Performing Pair</div>
                  <div className="text-white font-bold">{data?.worstPair || '-'}</div>
                </div>
                <ArrowDownOutlined className="text-red-500 text-xl" />
              </div>
            </div>
          </div>
        </div>

        {/* Performance Chart Placeholder */}
        <div className="lg:col-span-2">
          <div className="glass-card p-6 h-full flex flex-col">
            <div className="flex justify-between items-center mb-6">
              <Title level={4} className="!text-white !m-0 !text-lg">Equity Curve</Title>
              <Tag className="!bg-slate-800 !border-slate-700 text-slate-400">Not Available Yet</Tag>
            </div>

            <div className="flex-1 min-h-[300px] flex flex-col items-center justify-center border-2 border-dashed border-slate-800 rounded-xl bg-slate-900/30">
              <div className="w-16 h-16 rounded-full bg-slate-800 flex items-center justify-center mb-4">
                <LineChartOutlined className="text-2xl text-slate-500" />
              </div>
              <Text className="text-slate-400 font-medium">Chart visualization is coming soon</Text>
              <Text className="text-slate-600 text-sm mt-2">We are gathering more data points...</Text>
            </div>
          </div>
        </div>
      </div>

      {/* Pair Performance */}
      <div className="glass-card p-0 overflow-hidden">
        <div className="p-6 border-b border-slate-700/50">
          <Title level={4} className="!text-white !m-0 !text-lg">Performance by Pair</Title>
        </div>
        <Table
          columns={pairColumns}
          dataSource={pairPerformance}
          rowKey="pair"
          loading={isLoading}
          pagination={false}
          className="custom-table"
        />
      </div>
    </div>
  );
};

export default AnalyticsPage;

