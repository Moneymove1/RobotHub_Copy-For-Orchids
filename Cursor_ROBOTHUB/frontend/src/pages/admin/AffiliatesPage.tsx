import React, { useState, useEffect } from 'react';
import {
  Card,
  Table,
  Button,
  Tag,
  Space,
  Row,
  Col,
  Modal,
  message,
  Input,
  Tabs,
  Badge,
  Avatar,
  Tooltip,
  Progress,
  Typography,
} from 'antd';
import {
  DollarOutlined,
  UserOutlined,
  TrophyOutlined,
  CheckCircleOutlined,
  ClockCircleOutlined,
  CloseCircleOutlined,
  SearchOutlined,
  ExportOutlined,
  EyeOutlined,
  TeamOutlined,
  RiseOutlined,
  BankOutlined,
} from '@ant-design/icons';
import type { ColumnsType } from 'antd/es/table';
import api from '../../services/api';

const { Title, Text } = Typography;

interface Affiliate {
  id: string;
  user_id: string;
  email: string;
  first_name: string;
  last_name: string;
  code: string;
  uses: number;
  total_earnings: number;
  total_referrals: number;
  converted_referrals: number;
  is_active: boolean;
  created_at: string;
}

interface Payout {
  id: string;
  user_id: string;
  amount: number;
  payment_method: string;
  status: 'pending' | 'processing' | 'completed' | 'failed';
  created_at: string;
  processed_at?: string;
}

interface Stats {
  total_affiliates: number;
  total_referrals: number;
  converted_referrals: number;
  total_commissions: number;
  pending_commissions: number;
  total_paid: number;
}

const getTier = (converted: number): { name: string; color: string; icon: React.ReactNode } => {
  if (converted >= 100) return { name: 'Platinum', color: 'purple', icon: <TrophyOutlined /> };
  if (converted >= 50) return { name: 'Gold', color: 'gold', icon: <TrophyOutlined /> };
  if (converted >= 10) return { name: 'Silver', color: 'cyan', icon: <TrophyOutlined /> };
  return { name: 'Bronze', color: 'orange', icon: <TrophyOutlined /> };
};

const AffiliatesPage: React.FC = () => {
  const [affiliates, setAffiliates] = useState<Affiliate[]>([]);
  const [payouts, setPayouts] = useState<Payout[]>([]);
  const [stats, setStats] = useState<Stats | null>(null);
  const [loading, setLoading] = useState(true);
  const [searchTerm, setSearchTerm] = useState('');
  const [selectedPayout, setSelectedPayout] = useState<Payout | null>(null);
  const [payoutModalVisible, setPayoutModalVisible] = useState(false);

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    setLoading(true);
    try {
      const [affiliatesRes, payoutsRes, statsRes] = await Promise.all([
        api.get('/admin/affiliates'),
        api.get('/admin/payouts'),
        api.get('/admin/referrals/stats'),
      ]);
      setAffiliates(affiliatesRes.data);
      setPayouts(payoutsRes.data);
      setStats(statsRes.data);
    } catch (error) {
      console.error('Failed to load affiliate data:', error);
      // Mock data for demo
      setStats({
        total_affiliates: 124,
        total_referrals: 1540,
        converted_referrals: 890,
        total_commissions: 125000,
        pending_commissions: 4500,
        total_paid: 120500,
      });
      setAffiliates([
        {
          id: '1',
          user_id: 'u1',
          email: 'top_partner@example.com',
          first_name: 'Alex',
          last_name: 'Trader',
          code: 'ALEXTRADE',
          uses: 450,
          total_earnings: 12400,
          total_referrals: 500,
          converted_referrals: 350,
          is_active: true,
          created_at: new Date().toISOString(),
        }
      ]);
      setPayouts([
        {
          id: 'p1',
          user_id: 'u1',
          amount: 500,
          payment_method: 'paypal',
          status: 'pending',
          created_at: new Date().toISOString(),
        }
      ]);
    } finally {
      setLoading(false);
    }
  };

  const handleProcessPayout = async (action: 'approve' | 'reject') => {
    if (!selectedPayout) return;

    try {
      await api.post(`/admin/payouts/${selectedPayout.id}/process?action=${action}`);
      message.success(`Payout ${action === 'approve' ? 'approved' : 'rejected'}`);
      setPayoutModalVisible(false);
      fetchData();
    } catch (error) {
      // Mock success
      message.success(`Payout ${action === 'approve' ? 'approved' : 'rejected'} (Mock)`);
      setPayoutModalVisible(false);
    }
  };

  const affiliateColumns: ColumnsType<Affiliate> = [
    {
      title: 'Affiliate',
      key: 'affiliate',
      render: (_, record) => (
        <Space>
          <Avatar icon={<UserOutlined />} className="bg-slate-700" />
          <div>
            <div className="font-medium text-white">{record.first_name} {record.last_name}</div>
            <div className="text-slate-400 text-xs">{record.email}</div>
          </div>
        </Space>
      ),
    },
    {
      title: 'Code',
      dataIndex: 'code',
      key: 'code',
      render: (code) => <Tag color="blue" className="!bg-blue-500/10 !border-blue-500/20 text-blue-300 font-mono">{code}</Tag>,
    },
    {
      title: 'Tier',
      key: 'tier',
      render: (_, record) => {
        const tier = getTier(record.converted_referrals);
        return (
          <Tag color={tier.color} icon={tier.icon} className={`!bg-${tier.color === 'default' ? 'slate' : tier.color}-500/10 !border-${tier.color === 'default' ? 'slate' : tier.color}-500/20 uppercase`}>
            {tier.name}
          </Tag>
        );
      },
    },
    {
      title: 'Referrals',
      key: 'referrals',
      render: (_, record) => (
        <Tooltip title={`${record.converted_referrals} converted / ${record.total_referrals} total`}>
          <Space direction="vertical" size={0} className="w-24">
            <div className="flex justify-between text-xs mb-1">
              <span className="text-white">{record.converted_referrals}</span>
              <span className="text-slate-500">/ {record.total_referrals}</span>
            </div>
            <Progress
              percent={record.total_referrals > 0 ? (record.converted_referrals / record.total_referrals) * 100 : 0}
              size="small"
              showInfo={false}
              strokeColor="#10b981"
              trailColor="rgba(255,255,255,0.1)"
            />
          </Space>
        </Tooltip>
      ),
    },
    {
      title: 'Earnings',
      dataIndex: 'total_earnings',
      key: 'earnings',
      render: (val) => <span className="font-bold text-emerald-400">${val.toFixed(2)}</span>,
      sorter: (a, b) => a.total_earnings - b.total_earnings,
    },
    {
      title: 'Status',
      dataIndex: 'is_active',
      key: 'status',
      render: (active) => (
        <Tag color={active ? 'success' : 'error'} className={active ? '!bg-emerald-500/10 !border-emerald-500/20 text-emerald-300' : '!bg-red-500/10 !border-red-500/20 text-red-300'}>
          {active ? 'ACTIVE' : 'INACTIVE'}
        </Tag>
      ),
    },
    {
      title: 'Actions',
      key: 'actions',
      render: () => (
        <Space>
          <Tooltip title="View Details">
            <Button type="text" icon={<EyeOutlined className="text-slate-400 hover:text-white" />} size="small" />
          </Tooltip>
        </Space>
      ),
    },
  ];

  const payoutColumns: ColumnsType<Payout> = [
    {
      title: 'Date',
      dataIndex: 'created_at',
      key: 'date',
      render: (date) => <Text className="text-slate-300">{new Date(date).toLocaleDateString()}</Text>,
    },
    {
      title: 'Amount',
      dataIndex: 'amount',
      key: 'amount',
      render: (val) => <span className="font-bold text-white">${val.toFixed(2)}</span>,
    },
    {
      title: 'Method',
      dataIndex: 'payment_method',
      key: 'method',
      render: (method) => <Tag className="uppercase !bg-slate-700 !border-slate-600 text-slate-300">{method}</Tag>,
    },
    {
      title: 'Status',
      dataIndex: 'status',
      key: 'status',
      render: (status) => {
        const config: Record<string, { color: string; icon: React.ReactNode }> = {
          pending: { color: 'warning', icon: <ClockCircleOutlined /> },
          processing: { color: 'processing', icon: <ClockCircleOutlined /> },
          completed: { color: 'success', icon: <CheckCircleOutlined /> },
          failed: { color: 'error', icon: <CloseCircleOutlined /> },
        };
        const { color, icon } = config[status] || { color: 'default', icon: null };
        return (
          <Tag color={color} icon={icon} className="uppercase">
            {status}
          </Tag>
        );
      },
    },
    {
      title: 'Actions',
      key: 'actions',
      render: (_, record) => (
        record.status === 'pending' && (
          <Button
            size="small"
            type="primary"
            onClick={() => {
              setSelectedPayout(record);
              setPayoutModalVisible(true);
            }}
            className="!bg-emerald-500 !border-emerald-500"
          >
            Process
          </Button>
        )
      ),
    },
  ];

  const pendingPayouts = payouts.filter(p => p.status === 'pending').length;

  return (
    <div className="space-y-6">
      <div className="flex justify-between items-center">
        <div>
          <Title level={2} className="!text-white !mb-1 flex items-center gap-3">
            <div className="p-2 rounded-lg bg-emerald-500/10 border border-emerald-500/20">
              <TeamOutlined className="text-emerald-400" />
            </div>
            Affiliate Management
          </Title>
          <Text className="text-slate-400">Manage partners, referrals, and payouts</Text>
        </div>
        <Button icon={<ExportOutlined />} className="!bg-slate-800 !border-slate-700 !text-slate-300 hover:!text-white hover:!border-emerald-500">Export Report</Button>
      </div>

      {/* Stats */}
      <Row gutter={[16, 16]}>
        <Col xs={24} sm={12} lg={4}>
          <div className="glass-card p-4 h-full relative overflow-hidden group">
            <div className="absolute top-0 right-0 w-24 h-24 bg-blue-500/5 rounded-full blur-xl -translate-y-1/2 translate-x-1/2 group-hover:bg-blue-500/10 transition-all" />
            <div className="text-slate-400 text-xs uppercase font-medium mb-1">Total Affiliates</div>
            <div className="text-2xl font-bold text-white mb-2">{stats?.total_affiliates || 0}</div>
            <div className="text-blue-400 text-sm flex items-center gap-1"><UserOutlined /> Partners</div>
          </div>
        </Col>
        <Col xs={24} sm={12} lg={4}>
          <div className="glass-card p-4 h-full relative overflow-hidden group">
            <div className="absolute top-0 right-0 w-24 h-24 bg-purple-500/5 rounded-full blur-xl -translate-y-1/2 translate-x-1/2 group-hover:bg-purple-500/10 transition-all" />
            <div className="text-slate-400 text-xs uppercase font-medium mb-1">Total Referrals</div>
            <div className="text-2xl font-bold text-white mb-2">{stats?.total_referrals || 0}</div>
            <div className="text-purple-400 text-sm flex items-center gap-1"><TeamOutlined /> Users</div>
          </div>
        </Col>
        <Col xs={24} sm={12} lg={4}>
          <div className="glass-card p-4 h-full relative overflow-hidden group">
            <div className="absolute top-0 right-0 w-24 h-24 bg-emerald-500/5 rounded-full blur-xl -translate-y-1/2 translate-x-1/2 group-hover:bg-emerald-500/10 transition-all" />
            <div className="text-slate-400 text-xs uppercase font-medium mb-1">Converted</div>
            <div className="text-2xl font-bold text-emerald-400 mb-2">{stats?.converted_referrals || 0}</div>
            <div className="text-emerald-500 text-sm flex items-center gap-1"><RiseOutlined /> {(stats && stats.total_referrals > 0 ? (stats.converted_referrals / stats.total_referrals * 100).toFixed(1) : 0)}% Conv.</div>
          </div>
        </Col>
        <Col xs={24} sm={12} lg={4}>
          <div className="glass-card p-4 h-full relative overflow-hidden group">
            <div className="absolute top-0 right-0 w-24 h-24 bg-amber-500/5 rounded-full blur-xl -translate-y-1/2 translate-x-1/2 group-hover:bg-amber-500/10 transition-all" />
            <div className="text-slate-400 text-xs uppercase font-medium mb-1">Total Commissions</div>
            <div className="text-2xl font-bold text-amber-400 mb-2">${(stats?.total_commissions || 0).toFixed(2)}</div>
            <div className="text-amber-500 text-sm flex items-center gap-1"><DollarOutlined /> Earned</div>
          </div>
        </Col>
        <Col xs={24} sm={12} lg={4}>
          <div className="glass-card p-4 h-full relative overflow-hidden group">
            <div className="absolute top-0 right-0 w-24 h-24 bg-orange-500/5 rounded-full blur-xl -translate-y-1/2 translate-x-1/2 group-hover:bg-orange-500/10 transition-all" />
            <div className="text-slate-400 text-xs uppercase font-medium mb-1">Pending Payouts</div>
            <div className="text-2xl font-bold text-orange-400 mb-2">${(stats?.pending_commissions || 0).toFixed(2)}</div>
            <div className="text-orange-500 text-sm flex items-center gap-1"><ClockCircleOutlined /> Waiting</div>
          </div>
        </Col>
        <Col xs={24} sm={12} lg={4}>
          <div className="glass-card p-4 h-full relative overflow-hidden group">
            <div className="absolute top-0 right-0 w-24 h-24 bg-green-500/5 rounded-full blur-xl -translate-y-1/2 translate-x-1/2 group-hover:bg-green-500/10 transition-all" />
            <div className="text-slate-400 text-xs uppercase font-medium mb-1">Total Paid</div>
            <div className="text-2xl font-bold text-green-400 mb-2">${(stats?.total_paid || 0).toFixed(2)}</div>
            <div className="text-green-500 text-sm flex items-center gap-1"><CheckCircleOutlined /> Paid</div>
          </div>
        </Col>
      </Row>

      {/* Tabs */}
      <Card className="glass-card !border-slate-800">
        <Tabs
          defaultActiveKey="affiliates"
          className="custom-tabs"
          items={[
            {
              key: 'affiliates',
              label: (
                <span className="flex items-center gap-2 px-2">
                  <TeamOutlined /> Affiliates
                </span>
              ),
              children: (
                <>
                  <div className="mb-4">
                    <Input
                      placeholder="Search affiliates..."
                      prefix={<SearchOutlined className="text-slate-400" />}
                      value={searchTerm}
                      onChange={(e) => setSearchTerm(e.target.value)}
                      style={{ width: 300 }}
                      className="input-modern"
                    />
                  </div>
                  <Table
                    columns={affiliateColumns}
                    dataSource={affiliates.filter(
                      a => a.email.toLowerCase().includes(searchTerm.toLowerCase()) ||
                        a.code.toLowerCase().includes(searchTerm.toLowerCase())
                    )}
                    rowKey="id"
                    loading={loading}
                    pagination={{ pageSize: 10, className: "text-white" }}
                    className="custom-table"
                  />
                </>
              ),
            },
            {
              key: 'payouts',
              label: (
                <span className="flex items-center gap-2 px-2">
                  <BankOutlined /> Payouts
                  {pendingPayouts > 0 && (
                    <Badge count={pendingPayouts} className="ml-2" />
                  )}
                </span>
              ),
              children: (
                <Table
                  columns={payoutColumns}
                  dataSource={payouts}
                  rowKey="id"
                  loading={loading}
                  pagination={{ pageSize: 10, className: "text-white" }}
                  className="custom-table"
                />
              ),
            },
          ]}
        />
      </Card>

      {/* Payout Modal */}
      <Modal
        title={<span className="text-lg font-bold">Process Payout</span>}
        open={payoutModalVisible}
        onCancel={() => setPayoutModalVisible(false)}
        footer={[
          <Button key="cancel" onClick={() => setPayoutModalVisible(false)} className="!border-slate-600 !text-slate-300 hover:!text-white hover:!border-slate-500">
            Cancel
          </Button>,
          <Button key="reject" danger onClick={() => handleProcessPayout('reject')}>
            Reject
          </Button>,
          <Button key="approve" type="primary" onClick={() => handleProcessPayout('approve')} className="!bg-emerald-500 !border-emerald-500">
            Approve
          </Button>,
        ]}
        className="glass-modal"
      >
        {selectedPayout && (
          <div className="space-y-4">
            <div className="p-4 bg-slate-800/50 rounded-lg border border-slate-700">
              <div className="flex justify-between items-center mb-4">
                <span className="text-slate-400">Payout ID</span>
                <span className="font-mono text-xs text-slate-500">{selectedPayout.id}</span>
              </div>
              <div className="flex justify-between items-center mb-2">
                <span className="text-slate-400">Amount</span>
                <span className="font-bold text-2xl text-white">${selectedPayout.amount.toFixed(2)}</span>
              </div>
              <div className="flex justify-between items-center">
                <span className="text-slate-400">Method</span>
                <Tag className="!m-0 uppercase">{selectedPayout.payment_method}</Tag>
              </div>
            </div>

            <div className="flex justify-between items-center text-sm">
              <span className="text-slate-400 font-medium">Requested On</span>
              <span className="text-slate-300">{new Date(selectedPayout.created_at).toLocaleString()}</span>
            </div>
          </div>
        )}
      </Modal>
    </div>
  );
};

export default AffiliatesPage;

