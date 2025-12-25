/**
 * Referral Page
 * User referral program
 */
import React, { useState, useEffect } from 'react';
import { Card, Row, Col, Typography, Button, Statistic, Table, Tag, Input, message, Divider, Progress } from 'antd';
import { GiftOutlined, CopyOutlined, ShareAltOutlined, DollarOutlined, TeamOutlined } from '@ant-design/icons';
import { apiService } from '../../services/api';
import { useAuth } from '../../hooks/useAuth';

const { Title, Text } = Typography;

interface ReferralStats {
  totalReferrals: number;
  activeReferrals: number;
  totalEarnings: number;
  pendingEarnings: number;
  referralCode: string;
}

interface Referral {
  id: string;
  referredEmail: string;
  status: string;
  productPurchased: string | null;
  commissionEarned: number;
  createdAt: string;
}

const ReferralPage: React.FC = () => {
  const { user } = useAuth();
  const [stats, setStats] = useState<ReferralStats | null>(null);
  const [referrals, setReferrals] = useState<Referral[]>([]);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    fetchReferralData();
  }, []);

  const fetchReferralData = async () => {
    try {
      setIsLoading(true);
      const [statsRes, referralsRes] = await Promise.all([
        apiService.get('/referrals/stats'),
        apiService.get('/referrals'),
      ]);
      setStats(statsRes.data);
      setReferrals(referralsRes.data);
    } catch (error) {
      console.error('Failed to fetch referral data:', error);
      // Mock data
      setStats({
        totalReferrals: 12,
        activeReferrals: 8,
        totalEarnings: 1250,
        pendingEarnings: 150,
        referralCode: 'JOHN2024',
      });
      setReferrals([
        { id: '1', referredEmail: 'friend1@example.com', status: 'converted', productPurchased: 'Signals Monthly', commissionEarned: 15, createdAt: new Date().toISOString() },
        { id: '2', referredEmail: 'friend2@example.com', status: 'pending', productPurchased: null, commissionEarned: 0, createdAt: new Date().toISOString() },
        { id: '3', referredEmail: 'friend3@example.com', status: 'converted', productPurchased: 'Robot License', commissionEarned: 800, createdAt: new Date(Date.now() - 86400000).toISOString() },
      ]);
    } finally {
      setIsLoading(false);
    }
  };

  const handleCopyCode = () => {
    if (stats?.referralCode) {
      navigator.clipboard.writeText(stats.referralCode);
      message.success('Referral code copied!');
    }
  };

  const handleCopyLink = () => {
    const link = `${window.location.origin}/register?ref=${stats?.referralCode}`;
    navigator.clipboard.writeText(link);
    message.success('Referral link copied!');
  };

  const handleRequestPayout = async () => {
    try {
      await apiService.post('/referrals/payout');
      message.success('Payout requested successfully');
      fetchReferralData();
    } catch (error: any) {
      message.error(error.response?.data?.message || 'Failed to request payout');
    }
  };

  const columns = [
    {
      title: 'Referred User',
      dataIndex: 'referredEmail',
      key: 'referredEmail',
      render: (email: string) => (
        <Text className="text-white">{email.replace(/(.{3}).*(@.*)/, '$1***$2')}</Text>
      ),
    },
    {
      title: 'Status',
      dataIndex: 'status',
      key: 'status',
      render: (status: string) => (
        <Tag color={status === 'converted' ? 'green' : status === 'pending' ? 'orange' : 'default'}>
          {status.toUpperCase()}
        </Tag>
      ),
    },
    {
      title: 'Product',
      dataIndex: 'productPurchased',
      key: 'productPurchased',
      render: (product: string | null) => (
        product ? <Text className="text-white">{product}</Text> : <Text className="text-slate-400">-</Text>
      ),
    },
    {
      title: 'Commission',
      dataIndex: 'commissionEarned',
      key: 'commissionEarned',
      render: (amount: number) => (
        amount > 0 ? (
          <Text className="text-emerald-400">${amount}</Text>
        ) : (
          <Text className="text-slate-400">-</Text>
        )
      ),
    },
    {
      title: 'Date',
      dataIndex: 'createdAt',
      key: 'createdAt',
      render: (date: string) => new Date(date).toLocaleDateString(),
    },
  ];

  return (
    <div className="space-y-6">
      <div>
        <Title level={2} className="!text-white !mb-1">
          <GiftOutlined className="mr-3" />
          Referral Program
        </Title>
        <Text className="text-slate-400">
          Earn 10% commission on every referral purchase
        </Text>
      </div>

      {/* Stats */}
      <Row gutter={[16, 16]}>
        <Col xs={12} sm={6}>
          <Card className="bg-gradient-to-br from-blue-500/20 to-blue-600/10 border-blue-500/30">
            <Statistic
              title={<Text className="text-blue-300">Total Referrals</Text>}
              value={stats?.totalReferrals || 0}
              prefix={<TeamOutlined />}
              valueStyle={{ color: '#3b82f6' }}
            />
          </Card>
        </Col>
        <Col xs={12} sm={6}>
          <Card className="bg-gradient-to-br from-emerald-500/20 to-emerald-600/10 border-emerald-500/30">
            <Statistic
              title={<Text className="text-emerald-300">Active</Text>}
              value={stats?.activeReferrals || 0}
              prefix={<CheckCircleOutlined />}
              valueStyle={{ color: '#10b981' }}
            />
          </Card>
        </Col>
        <Col xs={12} sm={6}>
          <Card className="bg-gradient-to-br from-purple-500/20 to-purple-600/10 border-purple-500/30">
            <Statistic
              title={<Text className="text-purple-300">Total Earned</Text>}
              value={stats?.totalEarnings || 0}
              prefix="$"
              valueStyle={{ color: '#a855f7' }}
            />
          </Card>
        </Col>
        <Col xs={12} sm={6}>
          <Card className="bg-gradient-to-br from-orange-500/20 to-orange-600/10 border-orange-500/30">
            <Statistic
              title={<Text className="text-orange-300">Pending</Text>}
              value={stats?.pendingEarnings || 0}
              prefix="$"
              valueStyle={{ color: '#f97316' }}
            />
          </Card>
        </Col>
      </Row>

      <Row gutter={[24, 24]}>
        {/* Share */}
        <Col xs={24} lg={8}>
          <Card className="bg-slate-800 border-slate-700 h-full" title={<Text className="text-white">Your Referral Code</Text>}>
            <div className="text-center space-y-4">
              <div className="bg-slate-900 p-4 rounded-lg">
                <Text className="text-3xl font-bold text-emerald-400 tracking-widest">
                  {stats?.referralCode}
                </Text>
              </div>
              <div className="flex gap-2">
                <Button icon={<CopyOutlined />} block onClick={handleCopyCode}>
                  Copy Code
                </Button>
                <Button icon={<ShareAltOutlined />} block onClick={handleCopyLink}>
                  Copy Link
                </Button>
              </div>
            </div>
            
            <Divider className="!border-slate-700" />
            
            <div className="space-y-3">
              <div className="flex justify-between">
                <Text className="text-slate-400">Commission Rate</Text>
                <Text className="text-emerald-400 font-bold">10%</Text>
              </div>
              <div className="flex justify-between">
                <Text className="text-slate-400">Pending Balance</Text>
                <Text className="text-white">${stats?.pendingEarnings || 0}</Text>
              </div>
              <Button
                type="primary"
                icon={<DollarOutlined />}
                block
                onClick={handleRequestPayout}
                disabled={(stats?.pendingEarnings || 0) < 50}
                className="!bg-emerald-500 !border-emerald-500"
              >
                Request Payout
              </Button>
              <Text className="text-slate-400 text-xs block text-center">
                Minimum payout: $50
              </Text>
            </div>
          </Card>
        </Col>

        {/* How it works */}
        <Col xs={24} lg={16}>
          <Card className="bg-slate-800 border-slate-700 mb-6" title={<Text className="text-white">How It Works</Text>}>
            <Row gutter={[24, 24]}>
              {[
                { step: 1, title: 'Share Your Code', desc: 'Share your unique referral code with friends' },
                { step: 2, title: 'They Sign Up', desc: 'When they register using your code' },
                { step: 3, title: 'They Purchase', desc: 'When they buy any product or subscription' },
                { step: 4, title: 'You Earn', desc: 'Get 10% commission on their purchase' },
              ].map((item) => (
                <Col xs={12} sm={6} key={item.step}>
                  <div className="text-center">
                    <div className="w-12 h-12 bg-emerald-500/20 rounded-full flex items-center justify-center mx-auto mb-3">
                      <Text className="text-emerald-400 text-xl font-bold">{item.step}</Text>
                    </div>
                    <Text className="text-white block font-medium">{item.title}</Text>
                    <Text className="text-slate-400 text-sm">{item.desc}</Text>
                  </div>
                </Col>
              ))}
            </Row>
          </Card>

          <Card className="bg-slate-800 border-slate-700" title={<Text className="text-white">Your Referrals</Text>}>
            <Table
              columns={columns}
              dataSource={referrals}
              rowKey="id"
              loading={isLoading}
              pagination={{ pageSize: 5 }}
              className="custom-table"
            />
          </Card>
        </Col>
      </Row>
    </div>
  );
};

export default ReferralPage;
