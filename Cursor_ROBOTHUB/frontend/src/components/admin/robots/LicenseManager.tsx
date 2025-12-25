import React, { useState, useEffect } from 'react';
import { Card, Table, Tag, Input, Button, Space } from 'antd';
import { SearchOutlined, ReloadOutlined } from '@ant-design/icons';
import type { ColumnsType } from 'antd/es/table';

interface License {
  id: string;
  user_id: string;
  user_email: string;
  robot_id: string;
  status: 'active' | 'expired' | 'revoked';
  purchased_at: string;
  expires_at?: string;
}

const LicenseManager: React.FC = () => {
  const [licenses, setLicenses] = useState<License[]>([]);
  const [loading, setLoading] = useState(false);
  const [searchText, setSearchText] = useState('');

  useEffect(() => {
    loadLicenses();
  }, []);

  const loadLicenses = async () => {
    try {
      setLoading(true);
      // TODO: Replace with actual API endpoint
      // const response = await apiService.get('/admin/robots/licenses');
      const mockLicenses: License[] = [];
      setLicenses(mockLicenses);
    } catch (error) {
      console.error('Failed to load licenses:', error);
    } finally {
      setLoading(false);
    }
  };

  const getStatusColor = (status: string): string => {
    const colorMap: Record<string, string> = {
      active: 'green',
      expired: 'orange',
      revoked: 'red',
    };
    return colorMap[status] || 'default';
  };

  const filteredLicenses = licenses.filter(
    (license) =>
      !searchText ||
      license.user_email.toLowerCase().includes(searchText.toLowerCase()) ||
      license.robot_id.toLowerCase().includes(searchText.toLowerCase())
  );

  const columns: ColumnsType<License> = [
    {
      title: 'User Email',
      dataIndex: 'user_email',
      key: 'user_email',
    },
    {
      title: 'Robot ID',
      dataIndex: 'robot_id',
      key: 'robot_id',
      render: (id: string) => id.substring(0, 8) + '...',
    },
    {
      title: 'Status',
      dataIndex: 'status',
      key: 'status',
      render: (status: string) => (
        <Tag color={getStatusColor(status)}>{status.toUpperCase()}</Tag>
      ),
    },
    {
      title: 'Purchased At',
      dataIndex: 'purchased_at',
      key: 'purchased_at',
      render: (date: string) => new Date(date).toLocaleDateString(),
    },
    {
      title: 'Expires At',
      dataIndex: 'expires_at',
      key: 'expires_at',
      render: (date: string | undefined) =>
        date ? new Date(date).toLocaleDateString() : 'Lifetime',
    },
  ];

  return (
    <div>
      <Space style={{ marginBottom: '16px', width: '100%', justifyContent: 'space-between' }}>
        <Input
          placeholder="Search by email or robot ID"
          prefix={<SearchOutlined />}
          value={searchText}
          onChange={(e) => setSearchText(e.target.value)}
          allowClear
          style={{ width: '300px' }}
        />
        <Button icon={<ReloadOutlined />} onClick={loadLicenses}>
          Refresh
        </Button>
      </Space>

      <Card>
        <Table
          columns={columns}
          dataSource={filteredLicenses}
          loading={loading}
          rowKey="id"
          pagination={{ pageSize: 20, showSizeChanger: true }}
        />
      </Card>
    </div>
  );
};

export default LicenseManager;

