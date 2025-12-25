/**
 * API Keys Management Page
 * For external developers and webhooks integration
 * NOT for broker connection
 */
import React, { useState } from 'react';
import { Card, Button, Table, Badge, Switch, Tooltip, message, Popconfirm, Alert } from 'antd';
import {
  KeyOutlined,
  PlusOutlined,
  DeleteOutlined,
  CopyOutlined,
  InfoCircleOutlined,
  ApiOutlined
} from '@ant-design/icons';

const ApiKeysPage: React.FC = () => {
  const [keys, setKeys] = useState([
    { id: '1', name: 'External Dashboard', prefix: 'pk_live_', created: '2024-12-20', lastUsed: 'Never', status: 'active' }
  ]);
  const [loading, setLoading] = useState(false);

  const handleCreateKey = () => {
    setLoading(true);
    setTimeout(() => {
      const newKey = {
        id: Date.now().toString(),
        name: 'New Integration',
        prefix: 'pk_live_',
        created: new Date().toISOString().split('T')[0],
        lastUsed: 'Never',
        status: 'active'
      };
      setKeys([...keys, newKey]);
      setLoading(false);
      message.success('New API Key generated');
    }, 1000);
  };

  const columns = [
    { title: 'Name', dataIndex: 'name', key: 'name', render: (text: string) => <span className="font-medium text-white">{text}</span> },
    { title: 'Key Prefix', dataIndex: 'prefix', key: 'prefix', render: (text: string) => <code className="bg-slate-800 px-2 py-1 rounded text-slate-400">{text}••••</code> },
    { title: 'Created', dataIndex: 'created', key: 'created', className: 'text-slate-400' },
    {
      title: 'Status', dataIndex: 'status', key: 'status', render: (status: string) => (
        <Badge status={status === 'active' ? 'success' : 'default'} text={<span className={status === 'active' ? 'text-emerald-400' : 'text-slate-500'}>{status.toUpperCase()}</span>} />
      )
    },
    {
      title: 'Action',
      key: 'action',
      render: (_: any, record: any) => (
        <Space>
          <Tooltip title="Copy Key">
            <Button type="text" icon={<CopyOutlined />} className="text-slate-400 hover:text-white" />
          </Tooltip>
          <Popconfirm title="Revoke this key?" onConfirm={() => message.info('Key revoked')}>
            <Button type="text" danger icon={<DeleteOutlined />} />
          </Popconfirm>
        </Space>
      ),
    },
  ];

  return (
    <div className="api-keys-page max-w-6xl mx-auto">
      <div className="flex items-center gap-3 mb-6">
        <div className="h-10 w-10 bg-indigo-500/10 rounded-lg flex items-center justify-center border border-indigo-500/20">
          <ApiOutlined className="text-xl text-indigo-500" />
        </div>
        <div>
          <h1 className="text-2xl font-semibold text-white m-0">
            Developer API Keys
          </h1>
          <p className="text-slate-400">
            Manage keys for external integrations, webhooks, and custom apps.
          </p>
        </div>
      </div>

      <Alert
        message="Not for Broker Connection"
        description="These keys are for developers who want to build apps on top of RobotTraderHub. To connect your MetaTrader 5 account, please go to the 'MT5 Accounts' page."
        type="warning"
        showIcon
        className="mb-8 border-amber-500/20 bg-amber-500/10 text-amber-200"
        action={
          <Button size="small" type="primary" className="bg-amber-500 border-0 text-black">
            Go to MT5 Accounts
          </Button>
        }
      />

      <Card className="glass-card !border-slate-800" bodyStyle={{ padding: 0 }}>
        <div className="p-4 border-b border-slate-800 flex justify-between items-center">
          <div className="flex items-center gap-2 text-slate-400">
            <InfoCircleOutlined />
            <span>Keys allow external access to your account data. Keep them secret.</span>
          </div>
          <Button
            type="primary"
            icon={<PlusOutlined />}
            onClick={handleCreateKey}
            loading={loading}
            className="bg-indigo-500 hover:bg-indigo-600 border-0"
          >
            Create API Key
          </Button>
        </div>
        <Table
          columns={columns}
          dataSource={keys}
          pagination={false}
          rowKey="id"
          className="ant-table-dark"
        />
      </Card>
    </div>
  );
};

export default ApiKeysPage;
