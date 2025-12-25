/**
 * Admin Dashboard Page
 * Overview of platform metrics with premium design
 */
import React, { useState, useEffect } from 'react';
import { Row, Col, Typography, Tag, List, Avatar } from 'antd';
import {
  DashboardOutlined,
  UserOutlined,
  DollarOutlined,
  ShoppingOutlined,
  CustomerServiceOutlined,
  RiseOutlined,
  ArrowUpOutlined,
  CreditCardOutlined,
  UserAddOutlined,
  AreaChartOutlined,
} from '@ant-design/icons';
import { AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';
import { apiService } from '../../services/api';

const { Title, Text } = Typography;

interface DashboardData {
  users: { total: number; newToday: number; newMonth: number; active: number };
  revenue: { total: number; today: number; month: number };
  subscriptions: { active: number };
  support: { openTickets: number };
}

interface RecentUser {
  id: string;
  email: string;
  firstName: string;
  lastName: string;
  createdAt: string;
}

interface RecentTransaction {
  id: string;
  user: string;
  amount: number;
  product: string;
  status: string;
}

const AdminDashboardPage: React.FC = () => {
  const [data, setData] = useState<DashboardData | null>(null);
  const [recentUsers, setRecentUsers] = useState<RecentUser[]>([]);
  const [recentTransactions, setRecentTransactions] = useState<RecentTransaction[]>([]);
  const [, setIsLoading] = useState(true);

  useEffect(() => {
    fetchDashboardData();
  }, []);

  const fetchDashboardData = async () => {
    try {
      setIsLoading(true);
      const response = await apiService.get('/admin/dashboard');
      setData(response.data);
    } catch (error) {
      console.error('Failed to fetch dashboard:', error);
      // Mock data
      setData({
        users: { total: 1250, newToday: 12, newMonth: 156, active: 892 },
        revenue: { total: 245000, today: 2450, month: 28500 },
        subscriptions: { active: 342 },
        support: { openTickets: 8 },
      });
      setRecentUsers([
        { id: '1', email: 'john@example.com', firstName: 'John', lastName: 'Doe', createdAt: new Date().toISOString() },
        { id: '2', email: 'jane@example.com', firstName: 'Jane', lastName: 'Smith', createdAt: new Date().toISOString() },
        { id: '3', email: 'mike@example.com', firstName: 'Mike', lastName: 'Johnson', createdAt: new Date(Date.now() - 86400000).toISOString() },
        { id: '4', email: 'sarah@example.com', firstName: 'Sarah', lastName: 'Wilson', createdAt: new Date(Date.now() - 172800000).toISOString() },
      ]);
      setRecentTransactions([
        { id: '1', user: 'John Doe', amount: 150, product: 'Signals Monthly', status: 'completed' },
        { id: '2', user: 'Jane Smith', amount: 8000, product: 'Robot License', status: 'completed' },
        { id: '3', user: 'Mike Johnson', amount: 150, product: 'Signals Monthly', status: 'pending' },
        { id: '4', user: 'Sarah Wilson', amount: 8000, product: 'Robot License', status: 'completed' },
      ]);
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="space-y-8">
      <div className="flex items-center justify-between">
        <div>
          <Title level={2} className="!text-white !mb-1 flex items-center gap-3">
            <div className="p-2 rounded-lg bg-blue-500/10 border border-blue-500/20">
              <DashboardOutlined className="text-blue-400" />
            </div>
            Admin Dashboard
          </Title>
          <Text className="text-slate-400">
            Platform overview and key performance metrics
          </Text>
        </div>
      </div>

      {/* Stats */}
      <Row gutter={[20, 20]}>
        <Col xs={24} sm={12} lg={6}>
          <div className="glass-card p-6 h-full relative overflow-hidden group">
            <div className="absolute top-0 right-0 p-4 opacity-10 group-hover:scale-110 transition-transform duration-500">
              <UserOutlined className="text-5xl text-blue-400" />
            </div>
            <div className="relative z-10">
              <div className="flex items-center gap-2 mb-2">
                <div className="p-1.5 rounded-md bg-blue-500/20 text-blue-400"><UserOutlined /></div>
                <Text className="text-slate-400 font-medium">Total Users</Text>
              </div>
              <div className="text-2xl font-bold text-white mb-1">
                {data?.users.total.toLocaleString() || 0}
              </div>
              <div className="flex items-center gap-1.5 text-xs">
                <Tag color="blue" className="!bg-blue-500/20 !text-blue-400 !border-0 font-medium m-0">
                  +{data?.users.newToday || 0} today
                </Tag>
                <Text className="text-slate-500">
                  +{data?.users.newMonth || 0} this month
                </Text>
              </div>
            </div>
            <div className="absolute bottom-0 left-0 w-full h-1 bg-gradient-to-r from-blue-500 to-transparent opacity-50" />
          </div>
        </Col>
        <Col xs={24} sm={12} lg={6}>
          <div className="glass-card p-6 h-full relative overflow-hidden group">
            <div className="absolute top-0 right-0 p-4 opacity-10 group-hover:scale-110 transition-transform duration-500">
              <DollarOutlined className="text-5xl text-emerald-400" />
            </div>
            <div className="relative z-10">
              <div className="flex items-center gap-2 mb-2">
                <div className="p-1.5 rounded-md bg-emerald-500/20 text-emerald-400"><DollarOutlined /></div>
                <Text className="text-slate-400 font-medium">Monthly Revenue</Text>
              </div>
              <div className="text-2xl font-bold text-white mb-1">
                ${data?.revenue.month.toLocaleString() || 0}
              </div>
              <div className="flex items-center gap-1.5 text-xs">
                <Text className="text-emerald-400 flex items-center font-medium">
                  <ArrowUpOutlined className="mr-0.5" /> +12.5%
                </Text>
                <Text className="text-slate-500">
                  vs last month
                </Text>
              </div>
            </div>
            <div className="absolute bottom-0 left-0 w-full h-1 bg-gradient-to-r from-emerald-500 to-transparent opacity-50" />
          </div>
        </Col>
        <Col xs={24} sm={12} lg={6}>
          <div className="glass-card p-6 h-full relative overflow-hidden group">
            <div className="absolute top-0 right-0 p-4 opacity-10 group-hover:scale-110 transition-transform duration-500">
              <ShoppingOutlined className="text-5xl text-purple-400" />
            </div>
            <div className="relative z-10">
              <div className="flex items-center gap-2 mb-2">
                <div className="p-1.5 rounded-md bg-purple-500/20 text-purple-400"><ShoppingOutlined /></div>
                <Text className="text-slate-400 font-medium">Active Subs</Text>
              </div>
              <div className="text-2xl font-bold text-white mb-1">
                {data?.subscriptions.active.toLocaleString() || 0}
              </div>
              <div className="flex items-center gap-1.5 text-xs">
                <Text className="text-slate-500">
                  Generating recurring revenue
                </Text>
              </div>
            </div>
            <div className="absolute bottom-0 left-0 w-full h-1 bg-gradient-to-r from-purple-500 to-transparent opacity-50" />
          </div>
        </Col>
        <Col xs={24} sm={12} lg={6}>
          <div className="glass-card p-6 h-full relative overflow-hidden group">
            <div className="absolute top-0 right-0 p-4 opacity-10 group-hover:scale-110 transition-transform duration-500">
              <CustomerServiceOutlined className="text-5xl text-orange-400" />
            </div>
            <div className="relative z-10">
              <div className="flex items-center gap-2 mb-2">
                <div className="p-1.5 rounded-md bg-orange-500/20 text-orange-400"><CustomerServiceOutlined /></div>
                <Text className="text-slate-400 font-medium">Support</Text>
              </div>
              <div className="text-2xl font-bold text-white mb-1">
                {data?.support.openTickets || 0}
              </div>
              <div className="flex items-center gap-1.5 text-xs">
                <Text className="text-orange-400 font-medium">
                  Open Tickets
                </Text>
                <Text className="text-slate-500">
                  pending action
                </Text>
              </div>
            </div>
            <div className="absolute bottom-0 left-0 w-full h-1 bg-gradient-to-r from-orange-500 to-transparent opacity-50" />
          </div>
        </Col>
      </Row>

      <Row gutter={[24, 24]}>
        {/* Recent Users */}
        <Col xs={24} lg={12}>
          <div className="glass-card p-6 h-full">
            <div className="flex items-center justify-between mb-6">
              <Title level={4} className="!text-white !mb-0 !text-lg flex items-center gap-2">
                <UserAddOutlined className="text-blue-400" /> Recent Registrations
              </Title>
              <Tag color="blue" className="!bg-blue-500/10 !text-blue-400 border-blue-500/20 rounded-full px-3">Live</Tag>
            </div>

            <List
              dataSource={recentUsers}
              split={false}
              renderItem={(user: RecentUser) => (
                <List.Item className="!p-0 !mb-3">
                  <div className="flex items-center justify-between w-full p-3 rounded-xl bg-slate-800/50 border border-slate-700/50 hover:bg-slate-800 transition-colors">
                    <div className="flex items-center gap-3">
                      <Avatar icon={<UserOutlined />} className="bg-gradient-to-br from-blue-500 to-blue-600" size={40} />
                      <div>
                        <Text className="text-white block font-medium">{user.firstName} {user.lastName}</Text>
                        <Text className="text-slate-400 text-xs">{user.email}</Text>
                      </div>
                    </div>
                    <Text className="text-slate-500 text-xs text-right">
                      {new Date(user.createdAt).toLocaleDateString()}
                    </Text>
                  </div>
                </List.Item>
              )}
            />
          </div>
        </Col>

        {/* Recent Transactions */}
        <Col xs={24} lg={12}>
          <div className="glass-card p-6 h-full">
            <div className="flex items-center justify-between mb-6">
              <Title level={4} className="!text-white !mb-0 !text-lg flex items-center gap-2">
                <CreditCardOutlined className="text-emerald-400" /> Recent Transactions
              </Title>
              <Text className="text-emerald-400 text-sm font-medium hover:text-emerald-300 cursor-pointer">View All</Text>
            </div>
            <List
              dataSource={recentTransactions}
              split={false}
              renderItem={(tx: RecentTransaction) => (
                <List.Item className="!p-0 !mb-3">
                  <div className="flex items-center justify-between w-full p-3 rounded-xl bg-slate-800/50 border border-slate-700/50 hover:bg-slate-800 transition-colors">
                    <div className="flex items-center gap-3">
                      <div className={`p-2 rounded-lg ${tx.status === 'completed' ? 'bg-emerald-500/10 text-emerald-400' : 'bg-amber-500/10 text-amber-400'}`}>
                        <DollarOutlined />
                      </div>
                      <div>
                        <Text className="text-white block font-medium">{tx.user}</Text>
                        <Text className="text-slate-400 text-xs">{tx.product}</Text>
                      </div>
                    </div>
                    <div className="text-right">
                      <Text className="text-white font-bold block">${tx.amount.toLocaleString()}</Text>
                      <Tag
                        color={tx.status === 'completed' ? 'green' : 'gold'}
                        className="!mr-0 !text-[10px] uppercase font-bold border-0 mt-1"
                      >
                        {tx.status}
                      </Tag>
                    </div>
                  </div>
                </List.Item>
              )}
            />
          </div>
        </Col>
      </Row>

      {/* Activity Chart */}
      <div className="glass-card p-6 rounded-3xl relative overflow-hidden">
        <div className="flex items-center justify-between mb-8">
          <div>
            <Title level={4} className="!text-white !mb-1 flex items-center gap-2">
              <RiseOutlined className="text-purple-400" /> Platform Transaction Activity
            </Title>
            <Text className="text-slate-400 text-sm">Volume of trades and subscriptions across the platform</Text>
          </div>
          <div className="flex gap-2 bg-slate-800/50 p-1 rounded-xl border border-slate-700/50">
            <Tag className="cursor-pointer bg-blue-500 !text-white border-0 m-0 px-4 rounded-lg">Daily</Tag>
            <Tag className="cursor-pointer bg-transparent text-slate-500 border-0 hover:text-white m-0 px-4">Weekly</Tag>
          </div>
        </div>

        <div className="h-[300px] w-full mt-4">
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart
              data={[
                { date: '2023-11-01', volume: 450 },
                { date: '2023-11-02', volume: 520 },
                { date: '2023-11-03', volume: 480 },
                { date: '2023-11-04', volume: 610 },
                { date: '2023-11-05', volume: 590 },
                { date: '2023-11-06', volume: 750 },
                { date: '2023-11-07', volume: 820 },
              ]}
            >
              <defs>
                <linearGradient id="colorActivity" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#8b5cf6" stopOpacity={0.3} />
                  <stop offset="95%" stopColor="#8b5cf6" stopOpacity={0} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" vertical={false} />
              <XAxis
                dataKey="date"
                stroke="#64748b"
                fontSize={12}
                tickLine={false}
                axisLine={false}
                tickFormatter={(str) => str.split('-')[2]}
              />
              <YAxis
                stroke="#64748b"
                fontSize={12}
                tickLine={false}
                axisLine={false}
              />
              <Tooltip
                contentStyle={{
                  backgroundColor: 'rgba(15, 23, 42, 0.9)',
                  borderColor: '#1e293b',
                  borderRadius: '12px',
                  color: '#fff',
                  backdropFilter: 'blur(8px)'
                }}
                itemStyle={{ color: '#8b5cf6' }}
              />
              <Area
                type="monotone"
                dataKey="volume"
                stroke="#8b5cf6"
                strokeWidth={3}
                fillOpacity={1}
                fill="url(#colorActivity)"
                animationDuration={1500}
              />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      </div>
    </div>
  );
};

export default AdminDashboardPage;
