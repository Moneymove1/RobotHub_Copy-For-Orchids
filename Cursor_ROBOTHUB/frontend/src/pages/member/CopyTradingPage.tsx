/**
 * Copy Trading Page
 * Follow and copy other traders
 */
import React, { useState, useEffect } from 'react';
import { Card, Row, Col, Typography, Button, Table, Tag, Avatar, Statistic, Switch, Slider, InputNumber, Space, Modal, Form, message, Tabs } from 'antd';
import { TeamOutlined, UserOutlined, TrophyOutlined, SettingOutlined } from '@ant-design/icons';
import { apiService } from '../../services/api';
import { useCapabilities } from '../../hooks/useCapabilities';
import LockedCard from '../../components/common/LockedCard';

const { Title, Text } = Typography;

interface Master {
  id: string;
  name: string;
  avatar?: string;
  winRate: number;
  totalProfit: number;
  followers: number;
  monthlyReturn: number;
  riskLevel: string;
  isFollowing: boolean;
}

interface CopySettings {
  riskMultiplier: number;
  maxDrawdown: number;
  copyStopLoss: boolean;
  copyTakeProfit: boolean;
  enabled: boolean;
}

const CopyTradingPage: React.FC = () => {
  const { hasCapability } = useCapabilities();
  const [masters, setMasters] = useState<Master[]>([]);
  const [myMasters, setMyMasters] = useState<Master[]>([]);
  const [settings, setSettings] = useState<CopySettings>({
    riskMultiplier: 1,
    maxDrawdown: 20,
    copyStopLoss: true,
    copyTakeProfit: true,
    enabled: true,
  });
  const [isLoading, setIsLoading] = useState(true);
  const [isSettingsModalOpen, setIsSettingsModalOpen] = useState(false);
  const [selectedMaster, setSelectedMaster] = useState<Master | null>(null);

  useEffect(() => {
    if (hasCapability('copy_trading') || hasCapability('vip')) {
      fetchData();
    } else {
      setIsLoading(false);
    }
  }, [hasCapability]);

  const fetchData = async () => {
    try {
      setIsLoading(true);
      // Mock data
      setMasters([
        { id: '1', name: 'Alex Trader', winRate: 78, totalProfit: 15420, followers: 234, monthlyReturn: 12.5, riskLevel: 'low', isFollowing: false },
        { id: '2', name: 'Maria FX', winRate: 82, totalProfit: 28500, followers: 567, monthlyReturn: 18.3, riskLevel: 'medium', isFollowing: true },
        { id: '3', name: 'John Pro', winRate: 65, totalProfit: 42000, followers: 892, monthlyReturn: 25.0, riskLevel: 'high', isFollowing: false },
      ]);
      setMyMasters([
        { id: '2', name: 'Maria FX', winRate: 82, totalProfit: 28500, followers: 567, monthlyReturn: 18.3, riskLevel: 'medium', isFollowing: true },
      ]);
    } catch (error) {
      console.error('Failed to fetch data:', error);
    } finally {
      setIsLoading(false);
    }
  };

  const handleFollow = async (master: Master) => {
    try {
      await apiService.post(`/copy-trading/follow/${master.id}`);
      message.success(`Now following ${master.name}`);
      fetchData();
    } catch (error: any) {
      message.error(error.response?.data?.message || 'Failed to follow');
    }
  };

  const handleUnfollow = async (master: Master) => {
    try {
      await apiService.delete(`/copy-trading/follow/${master.id}`);
      message.success(`Unfollowed ${master.name}`);
      fetchData();
    } catch (error: any) {
      message.error(error.response?.data?.message || 'Failed to unfollow');
    }
  };

  if (!hasCapability('copy_trading') && !hasCapability('vip')) {
    return (
      <div className="max-w-2xl mx-auto py-12">
        <LockedCard
          title="Copy Trading"
          description="Automatically copy trades from successful traders"
          productSku="vip_monthly"
          features={[
            'Follow top traders',
            'Automatic trade copying',
            'Risk management',
            'Performance analytics',
          ]}
          price={500}
          billingInterval="monthly"
        />
      </div>
    );
  }

  const masterColumns = [
    {
      title: 'Trader',
      key: 'trader',
      render: (record: Master) => (
        <div className="flex items-center gap-3">
          <Avatar icon={<UserOutlined />} src={record.avatar} className="bg-emerald-500" />
          <div>
            <Text className="text-white block">{record.name}</Text>
            <Tag color={record.riskLevel === 'low' ? 'green' : record.riskLevel === 'medium' ? 'orange' : 'red'}>
              {record.riskLevel.toUpperCase()} RISK
            </Tag>
          </div>
        </div>
      ),
    },
    {
      title: 'Win Rate',
      dataIndex: 'winRate',
      key: 'winRate',
      render: (rate: number) => <Text className="text-emerald-400">{rate}%</Text>,
    },
    {
      title: 'Monthly Return',
      dataIndex: 'monthlyReturn',
      key: 'monthlyReturn',
      render: (ret: number) => <Text className="text-emerald-400">+{ret}%</Text>,
    },
    {
      title: 'Total Profit',
      dataIndex: 'totalProfit',
      key: 'totalProfit',
      render: (profit: number) => <Text className="text-white">${profit.toLocaleString()}</Text>,
    },
    {
      title: 'Followers',
      dataIndex: 'followers',
      key: 'followers',
      render: (count: number) => <Text className="text-slate-400">{count}</Text>,
    },
    {
      title: 'Action',
      key: 'action',
      render: (record: Master) => (
        <Space>
          {record.isFollowing ? (
            <>
              <Button size="small" icon={<SettingOutlined />} onClick={() => { setSelectedMaster(record); setIsSettingsModalOpen(true); }}>
                Settings
              </Button>
              <Button size="small" danger onClick={() => handleUnfollow(record)}>
                Unfollow
              </Button>
            </>
          ) : (
            <Button type="primary" size="small" onClick={() => handleFollow(record)} className="!bg-emerald-500 !border-emerald-500">
              Follow
            </Button>
          )}
        </Space>
      ),
    },
  ];

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <Title level={2} className="!text-white !mb-1">
            <TeamOutlined className="mr-3" />
            Copy Trading
          </Title>
          <Text className="text-slate-400">
            Follow successful traders and copy their trades automatically
          </Text>
        </div>
      </div>

      <Row gutter={[16, 16]}>
        <Col xs={12} sm={6}>
          <Card className="bg-slate-800 border-slate-700">
            <Statistic
              title={<Text className="text-slate-400">Following</Text>}
              value={myMasters.length}
              valueStyle={{ color: '#fff' }}
            />
          </Card>
        </Col>
        <Col xs={12} sm={6}>
          <Card className="bg-slate-800 border-slate-700">
            <Statistic
              title={<Text className="text-slate-400">Copied Trades</Text>}
              value={45}
              valueStyle={{ color: '#fff' }}
            />
          </Card>
        </Col>
        <Col xs={12} sm={6}>
          <Card className="bg-slate-800 border-slate-700">
            <Statistic
              title={<Text className="text-slate-400">Total Profit</Text>}
              value={1250}
              prefix="$"
              valueStyle={{ color: '#10b981' }}
            />
          </Card>
        </Col>
        <Col xs={12} sm={6}>
          <Card className="bg-slate-800 border-slate-700">
            <Statistic
              title={<Text className="text-slate-400">Win Rate</Text>}
              value={72}
              suffix="%"
              valueStyle={{ color: '#10b981' }}
            />
          </Card>
        </Col>
      </Row>

      <Tabs
        items={[
          {
            key: 'discover',
            label: <span><TrophyOutlined /> Discover Traders</span>,
            children: (
              <Card className="bg-slate-800 border-slate-700">
                <Table
                  columns={masterColumns}
                  dataSource={masters}
                  rowKey="id"
                  loading={isLoading}
                  pagination={{ pageSize: 10 }}
                  className="custom-table"
                />
              </Card>
            ),
          },
          {
            key: 'following',
            label: <span><TeamOutlined /> Following ({myMasters.length})</span>,
            children: (
              <Card className="bg-slate-800 border-slate-700">
                <Table
                  columns={masterColumns}
                  dataSource={myMasters}
                  rowKey="id"
                  loading={isLoading}
                  className="custom-table"
                />
              </Card>
            ),
          },
        ]}
      />

      <Modal
        title="Copy Settings"
        open={isSettingsModalOpen}
        onCancel={() => setIsSettingsModalOpen(false)}
        footer={null}
      >
        <Form layout="vertical" initialValues={settings}>
          <Form.Item label="Risk Multiplier">
            <Slider min={0.1} max={3} step={0.1} defaultValue={1} marks={{ 0.1: '0.1x', 1: '1x', 2: '2x', 3: '3x' }} />
          </Form.Item>
          <Form.Item label="Max Drawdown (%)">
            <InputNumber min={5} max={50} defaultValue={20} className="w-full" />
          </Form.Item>
          <Form.Item label="Copy Stop Loss" valuePropName="checked">
            <Switch defaultChecked />
          </Form.Item>
          <Form.Item label="Copy Take Profit" valuePropName="checked">
            <Switch defaultChecked />
          </Form.Item>
          <Button type="primary" block className="!bg-emerald-500 !border-emerald-500">Save Settings</Button>
        </Form>
      </Modal>
    </div>
  );
};

export default CopyTradingPage;
