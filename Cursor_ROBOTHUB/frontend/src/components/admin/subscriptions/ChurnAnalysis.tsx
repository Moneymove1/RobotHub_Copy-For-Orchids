import React, { useState, useEffect } from 'react';
import { Card, Statistic, Row, Col, Table, Tag } from 'antd';
import { UserDeleteOutlined, UserAddOutlined, FallOutlined } from '@ant-design/icons';
import type { ColumnsType } from 'antd/es/table';

interface ChurnData {
  period: string;
  newSubscriptions: number;
  canceledSubscriptions: number;
  churnRate: number;
}

const ChurnAnalysis: React.FC = () => {
  const [churnData, setChurnData] = useState<ChurnData[]>([]);
  const [loading, setLoading] = useState(false);
  const [overallStats, setOverallStats] = useState({
    totalNew: 0,
    totalCanceled: 0,
    averageChurnRate: 0,
  });

  useEffect(() => {
    loadChurnData();
  }, []);

  const loadChurnData = async () => {
    try {
      setLoading(true);
      // TODO: Replace with actual API endpoint
      // const response = await apiService.get('/admin/analytics/churn');
      const mockData: ChurnData[] = [];
      setChurnData(mockData);

      // Calculate overall stats
      const totalNew = mockData.reduce((sum, d) => sum + d.newSubscriptions, 0);
      const totalCanceled = mockData.reduce((sum, d) => sum + d.canceledSubscriptions, 0);
      const avgChurnRate =
        mockData.length > 0
          ? mockData.reduce((sum, d) => sum + d.churnRate, 0) / mockData.length
          : 0;

      setOverallStats({
        totalNew,
        totalCanceled,
        averageChurnRate: avgChurnRate,
      });
    } catch (error) {
      console.error('Failed to load churn data:', error);
    } finally {
      setLoading(false);
    }
  };

  const columns: ColumnsType<ChurnData> = [
    {
      title: 'Period',
      dataIndex: 'period',
      key: 'period',
    },
    {
      title: 'New Subscriptions',
      dataIndex: 'newSubscriptions',
      key: 'newSubscriptions',
      render: (value: number) => (
        <Tag color="green">
          <UserAddOutlined /> {value}
        </Tag>
      ),
    },
    {
      title: 'Canceled',
      dataIndex: 'canceledSubscriptions',
      key: 'canceledSubscriptions',
      render: (value: number) => (
        <Tag color="red">
          <UserDeleteOutlined /> {value}
        </Tag>
      ),
    },
    {
      title: 'Churn Rate',
      dataIndex: 'churnRate',
      key: 'churnRate',
      render: (rate: number) => (
        <span style={{ color: rate > 5 ? 'red' : rate > 3 ? 'orange' : 'green' }}>
          {rate.toFixed(2)}%
        </span>
      ),
    },
  ];

  return (
    <div>
      <Row gutter={[16, 16]} style={{ marginBottom: '24px' }}>
        <Col xs={24} sm={8}>
          <Card>
            <Statistic
              title="Total New Subscriptions"
              value={overallStats.totalNew}
              prefix={<UserAddOutlined />}
              valueStyle={{ color: '#3f8600' }}
            />
          </Card>
        </Col>
        <Col xs={24} sm={8}>
          <Card>
            <Statistic
              title="Total Canceled"
              value={overallStats.totalCanceled}
              prefix={<UserDeleteOutlined />}
              valueStyle={{ color: '#cf1322' }}
            />
          </Card>
        </Col>
        <Col xs={24} sm={8}>
          <Card>
            <Statistic
              title="Average Churn Rate"
              value={overallStats.averageChurnRate}
              suffix="%"
              prefix={<FallOutlined />}
              precision={2}
              valueStyle={{
                color:
                  overallStats.averageChurnRate > 5
                    ? '#cf1322'
                    : overallStats.averageChurnRate > 3
                    ? '#fa8c16'
                    : '#3f8600',
              }}
            />
          </Card>
        </Col>
      </Row>

      <Card title="Churn Analysis by Period">
        <Table
          columns={columns}
          dataSource={churnData}
          loading={loading}
          rowKey="period"
          pagination={false}
        />
      </Card>
    </div>
  );
};

export default ChurnAnalysis;

