/**
 * Settings Page
 * User profile and account settings with premium design
 */
import React, { useState, useEffect } from 'react';
import { Row, Col, Typography, Form, Input, Button, Switch, Select, Tabs, Avatar, Upload, Divider, message, Modal, List, Tag, Space } from 'antd';
import {
  UserOutlined,
  LockOutlined,
  BellOutlined,
  SafetyCertificateOutlined,
  ApiOutlined,
  UploadOutlined,
  PlusOutlined,
  DeleteOutlined,
  CopyOutlined,
  GlobalOutlined,
  MailOutlined,
  PhoneOutlined,
  CheckCircleFilled,
  CloseCircleOutlined,
  SecurityScanOutlined,
} from '@ant-design/icons';
import { useAuth } from '../../hooks/useAuth';
import { apiService } from '../../services/api';

const { Title, Text } = Typography;
const { Option } = Select;

interface ApiKey {
  id: string;
  name: string;
  keyPrefix: string;
  createdAt: string;
  lastUsedAt: string | null;
}

const SettingsPage: React.FC = () => {
  const { user, updateUser } = useAuth();
  const [profileForm] = Form.useForm();
  const [passwordForm] = Form.useForm();
  const [apiKeyForm] = Form.useForm();

  const [isLoading, setIsLoading] = useState(false);
  const [is2FAEnabled, setIs2FAEnabled] = useState(user?.is2FAEnabled || false);
  const [is2FAModalOpen, setIs2FAModalOpen] = useState(false);
  const [secret, setSecret] = useState<string>('');
  const [apiKeys, setApiKeys] = useState<ApiKey[]>([]);
  const [isApiKeyModalOpen, setIsApiKeyModalOpen] = useState(false);
  const [newApiKey, setNewApiKey] = useState<string>('');

  useEffect(() => {
    if (user) {
      profileForm.setFieldsValue({
        firstName: user.firstName,
        lastName: user.lastName,
        email: user.email,
        phone: '',
        country: '',
      });
    }
    fetchApiKeys();
  }, [user]);

  const fetchApiKeys = async () => {
    try {
      const response = await apiService.get('/user/api-keys');
      setApiKeys(response.data);
    } catch (error) {
      console.error('Failed to fetch API keys:', error);
    }
  };

  const handleProfileUpdate = async (values: any) => {
    try {
      setIsLoading(true);
      await apiService.put('/user/profile', values);
      updateUser(values);
      message.success('Profile updated successfully');
    } catch (error: any) {
      message.error(error.response?.data?.message || 'Failed to update profile');
    } finally {
      setIsLoading(false);
    }
  };

  const handlePasswordChange = async (values: any) => {
    try {
      setIsLoading(true);
      await apiService.put('/user/password', values);
      message.success('Password changed successfully');
      passwordForm.resetFields();
    } catch (error: any) {
      message.error(error.response?.data?.message || 'Failed to change password');
    } finally {
      setIsLoading(false);
    }
  };

  const handleEnable2FA = async () => {
    try {
      const response = await apiService.post('/user/2fa/enable');
      setSecret(response.data.secret);
      setIs2FAModalOpen(true);
    } catch (error: any) {
      message.error(error.response?.data?.message || 'Failed to enable 2FA');
    }
  };

  const handleVerify2FA = async (code: string) => {
    try {
      await apiService.post('/user/2fa/verify', { code });
      setIs2FAEnabled(true);
      setIs2FAModalOpen(false);
      message.success('2FA enabled successfully');
    } catch (error: any) {
      message.error(error.response?.data?.message || 'Invalid verification code');
    }
  };

  const handleDisable2FA = async () => {
    Modal.confirm({
      title: 'Disable 2FA',
      className: 'glass-modal',
      content: <Text className="text-slate-300">Are you sure you want to disable two-factor authentication?</Text>,
      okButtonProps: { danger: true },
      onOk: async () => {
        try {
          // Would need to verify with current 2FA code
          await apiService.post('/user/2fa/disable', { code: '000000' });
          setIs2FAEnabled(false);
          message.success('2FA disabled');
        } catch (error: any) {
          message.error(error.response?.data?.message || 'Failed to disable 2FA');
        }
      },
    });
  };

  const handleCreateApiKey = async (values: any) => {
    try {
      const response = await apiService.post('/user/api-keys', values);
      setNewApiKey(response.data.key);
      fetchApiKeys();
      apiKeyForm.resetFields();
    } catch (error: any) {
      message.error(error.response?.data?.message || 'Failed to create API key');
    }
  };

  const handleRevokeApiKey = async (keyId: string) => {
    Modal.confirm({
      title: 'Revoke API Key',
      className: 'glass-modal',
      content: <Text className="text-slate-300">This action cannot be undone. Are you sure?</Text>,
      okButtonProps: { danger: true },
      onOk: async () => {
        try {
          await apiService.delete(`/user/api-keys/${keyId}`);
          fetchApiKeys();
          message.success('API key revoked');
        } catch (error: any) {
          message.error(error.response?.data?.message || 'Failed to revoke API key');
        }
      },
    });
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <Title level={2} className="!text-white !mb-1 flex items-center gap-3">
            <div className="p-2 rounded-lg bg-emerald-500/10 border border-emerald-500/20">
              <UserOutlined className="text-emerald-400" />
            </div>
            Settings
          </Title>
          <Text className="text-slate-400">Manage your account settings and preferences</Text>
        </div>
      </div>

      <div className="glass-card p-0 overflow-hidden">
        <Tabs
          defaultActiveKey="profile"
          className="custom-tabs p-6"
          items={[
            {
              key: 'profile',
              label: <span><UserOutlined /> Profile</span>,
              children: (
                <Row gutter={[24, 24]} className="mt-4">
                  <Col xs={24} lg={16}>
                    <div className="glass-card p-6 !bg-slate-800/50">
                      <Title level={4} className="!text-white !mb-6 !text-lg">Personal Information</Title>
                      <Form
                        form={profileForm}
                        layout="vertical"
                        onFinish={handleProfileUpdate}
                      >
                        <Row gutter={24}>
                          <Col xs={24} sm={12}>
                            <Form.Item name="firstName" label={<Text className="text-slate-400">First Name</Text>}>
                              <Input className="!bg-slate-900 !border-slate-700 !text-white hover:!border-emerald-500 focus:!border-emerald-500 h-10 rounded-lg" />
                            </Form.Item>
                          </Col>
                          <Col xs={24} sm={12}>
                            <Form.Item name="lastName" label={<Text className="text-slate-400">Last Name</Text>}>
                              <Input className="!bg-slate-900 !border-slate-700 !text-white hover:!border-emerald-500 focus:!border-emerald-500 h-10 rounded-lg" />
                            </Form.Item>
                          </Col>
                        </Row>
                        <Form.Item name="email" label={<Text className="text-slate-400">Email Address</Text>}>
                          <Input prefix={<MailOutlined className="text-slate-500" />} disabled className="!bg-slate-900/50 !border-slate-700 !text-slate-400 h-10 rounded-lg" />
                        </Form.Item>
                        <Row gutter={24}>
                          <Col xs={24} sm={12}>
                            <Form.Item name="phone" label={<Text className="text-slate-400">Phone</Text>}>
                              <Input prefix={<PhoneOutlined className="text-slate-500" />} className="!bg-slate-900 !border-slate-700 !text-white hover:!border-emerald-500 focus:!border-emerald-500 h-10 rounded-lg" />
                            </Form.Item>
                          </Col>
                          <Col xs={24} sm={12}>
                            <Form.Item name="country" label={<Text className="text-slate-400">Country</Text>}>
                              <Select
                                placeholder="Select country"
                                className="h-10"
                                suffixIcon={<GlobalOutlined className="text-slate-500" />}
                              >
                                <Option value="US">United States</Option>
                                <Option value="UK">United Kingdom</Option>
                                <Option value="CA">Canada</Option>
                                <Option value="DE">Germany</Option>
                                <Option value="FR">France</Option>
                              </Select>
                            </Form.Item>
                          </Col>
                        </Row>

                        <div className="flex justify-end pt-4">
                          <Button
                            type="primary"
                            htmlType="submit"
                            loading={isLoading}
                            className="!bg-emerald-500 !border-emerald-500 !shadow-[0_0_15px_rgba(16,185,129,0.3)] !rounded-lg h-10 px-8"
                          >
                            Save Changes
                          </Button>
                        </div>
                      </Form>
                    </div>
                  </Col>
                  <Col xs={24} lg={8}>
                    <div className="glass-card p-8 flex flex-col items-center justify-center !bg-slate-800/50 h-full">
                      <div className="relative mb-6 group">
                        <div className="absolute inset-0 bg-emerald-500/20 blur-xl rounded-full group-hover:bg-emerald-500/30 transition-all duration-500" />
                        <Avatar size={120} icon={<UserOutlined />} src={user?.avatar} className="bg-gradient-to-br from-emerald-500 to-emerald-700 relative z-10 shadow-2xl" />
                        <div className="absolute bottom-0 right-0 p-2 bg-slate-900 rounded-full border border-slate-700 z-20 cursor-pointer hover:border-emerald-500 transition-colors">
                          <UploadOutlined className="text-emerald-400" />
                        </div>
                      </div>
                      <Title level={4} className="!text-white !mb-1 text-center">{user?.firstName} {user?.lastName}</Title>
                      <Text className="text-slate-400 block mb-6 text-center">{user?.email}</Text>
                      <Upload>
                        <Button icon={<UploadOutlined />} className="!bg-slate-900 !border-slate-700 !text-white hover:!border-emerald-500 hover:!text-emerald-500 !rounded-lg">Change Avatar</Button>
                      </Upload>
                    </div>
                  </Col>
                </Row>
              ),
            },
            {
              key: 'security',
              label: <span><LockOutlined /> Security</span>,
              children: (
                <Row gutter={[24, 24]} className="mt-4">
                  <Col xs={24} lg={12}>
                    <div className="glass-card p-6 !bg-slate-800/50 h-full">
                      <Title level={4} className="!text-white !mb-6 !text-lg flex items-center gap-2">
                        <LockOutlined className="text-blue-400" /> Change Password
                      </Title>
                      <Form form={passwordForm} layout="vertical" onFinish={handlePasswordChange}>
                        <Form.Item name="currentPassword" label={<Text className="text-slate-400">Current Password</Text>} rules={[{ required: true }]}>
                          <Input.Password className="!bg-slate-900 !border-slate-700 !text-white hover:!border-blue-500 focus:!border-blue-500 h-10 rounded-lg" />
                        </Form.Item>
                        <Form.Item name="newPassword" label={<Text className="text-slate-400">New Password</Text>} rules={[{ required: true, min: 8 }]}>
                          <Input.Password className="!bg-slate-900 !border-slate-700 !text-white hover:!border-blue-500 focus:!border-blue-500 h-10 rounded-lg" />
                        </Form.Item>
                        <Form.Item name="confirmPassword" label={<Text className="text-slate-400">Confirm Password</Text>} rules={[{ required: true }]}>
                          <Input.Password className="!bg-slate-900 !border-slate-700 !text-white hover:!border-blue-500 focus:!border-blue-500 h-10 rounded-lg" />
                        </Form.Item>
                        <Button type="primary" htmlType="submit" loading={isLoading} className="!bg-blue-500 !border-blue-500 !shadow-[0_0_15px_rgba(59,130,246,0.3)] !rounded-lg h-10 w-full mt-2">
                          Update Password
                        </Button>
                      </Form>
                    </div>
                  </Col>
                  <Col xs={24} lg={12}>
                    <div className="glass-card p-6 !bg-slate-800/50 h-full">
                      <Title level={4} className="!text-white !mb-6 !text-lg flex items-center gap-2">
                        <SafetyCertificateOutlined className="text-emerald-400" /> Two-Factor Authentication
                      </Title>

                      <div className="bg-slate-900/50 p-6 rounded-xl border border-slate-700 mb-6">
                        <div className="flex items-center justify-between mb-2">
                          <Text className="text-white font-medium">Status</Text>
                          <Tag color={is2FAEnabled ? 'success' : 'error'} className="!mr-0 px-3 py-0.5 uppercase font-bold text-xs border-0">
                            {is2FAEnabled ? 'Active' : 'Disabled'}
                          </Tag>
                        </div>
                        <Text className="text-slate-400 text-sm">
                          {is2FAEnabled
                            ? 'Your account is currently protected with 2FA.'
                            : 'Add an extra layer of security to your account by enabling 2FA.'}
                        </Text>
                      </div>

                      {is2FAEnabled ? (
                        <Button danger block size="large" onClick={handleDisable2FA} className="!rounded-lg h-10">Disable 2FA</Button>
                      ) : (
                        <div className="text-center">
                          <div className="w-16 h-16 bg-emerald-500/10 rounded-full flex items-center justify-center mx-auto mb-4">
                            <SecurityScanOutlined className="text-2xl text-emerald-400" />
                          </div>
                          <Text className="text-slate-400 block mb-6">
                            We recommend using Google Authenticator or Authy.
                          </Text>
                          <Button type="primary" block size="large" onClick={handleEnable2FA} className="!bg-emerald-500 !border-emerald-500 !shadow-[0_0_15px_rgba(16,185,129,0.3)] !rounded-lg h-10">
                            Enable 2FA
                          </Button>
                        </div>
                      )}
                    </div>
                  </Col>
                </Row>
              ),
            },
            {
              key: 'api',
              label: <span><ApiOutlined /> API Keys</span>,
              children: (
                <div className="glass-card p-6 !bg-slate-800/50 mt-4">
                  <div className="flex items-center justify-between mb-6">
                    <div>
                      <Title level={4} className="!text-white !mb-1">API Keys</Title>
                      <Text className="text-slate-400">Manage your API keys for external integrations</Text>
                    </div>
                    <Button type="primary" icon={<PlusOutlined />} onClick={() => setIsApiKeyModalOpen(true)} className="!bg-emerald-500 !border-emerald-500 !rounded-lg hover:!bg-emerald-400">
                      Create API Key
                    </Button>
                  </div>

                  <List
                    dataSource={apiKeys}
                    split={false}
                    renderItem={(key: ApiKey) => (
                      <List.Item className="!p-0 !mb-3">
                        <div className="flex items-center justify-between w-full p-4 rounded-xl bg-slate-900/50 border border-slate-700/50 hover:border-slate-600 transition-colors">
                          <div className="flex items-center gap-4">
                            <div className="p-3 rounded-lg bg-purple-500/10 text-purple-400">
                              <ApiOutlined className="text-xl" />
                            </div>
                            <div>
                              <Text className="text-white block font-medium text-lg">{key.name}</Text>
                              <div className="flex items-center gap-2 mt-1">
                                <Tag className="bg-slate-800 border-slate-700 text-slate-400 font-mono m-0">{key.keyPrefix}••••••••</Tag>
                                <Text className="text-slate-500 text-xs">
                                  Created {new Date(key.createdAt).toLocaleDateString()}
                                </Text>
                              </div>
                            </div>
                          </div>

                          <Button
                            type="text"
                            danger
                            icon={<DeleteOutlined />}
                            onClick={() => handleRevokeApiKey(key.id)}
                            className="hover:bg-red-500/10 rounded-lg"
                          >
                            Revoke
                          </Button>
                        </div>
                      </List.Item>
                    )}
                    locale={{ emptyText: <div className="text-slate-500 text-center py-8 bg-slate-900/30 rounded-xl border border-dashed border-slate-800">No API keys generated yet</div> }}
                  />
                </div>
              ),
            },
            {
              key: 'notifications',
              label: <span><BellOutlined /> Notifications</span>,
              children: (
                <div className="glass-card p-6 !bg-slate-800/50 mt-4">
                  <Title level={4} className="!text-white !mb-6">Notification Preferences</Title>
                  <div className="space-y-2">
                    {[
                      { key: 'email_trades', label: 'Trade Notifications', desc: 'Get notified about trade openings and closings' },
                      { key: 'email_signals', label: 'Signal Alerts', desc: 'Receive new signal notifications' },
                      { key: 'email_news', label: 'Market News', desc: 'Important market news and updates' },
                      { key: 'email_promo', label: 'Promotional', desc: 'Special offers and updates' },
                    ].map((item) => (
                      <div key={item.key} className="flex items-center justify-between p-4 rounded-xl hover:bg-slate-800/50 transition-colors border border-transparent hover:border-slate-700">
                        <div>
                          <Text className="text-white block font-medium">{item.label}</Text>
                          <Text className="text-slate-400 text-sm">{item.desc}</Text>
                        </div>
                        <Switch defaultChecked className="bg-slate-600" />
                      </div>
                    ))}
                  </div>
                </div>
              ),
            },
          ]}
        />
      </div>

      {/* 2FA Setup Modal */}
      <Modal
        title={<span className="text-white">Setup Two-Factor Authentication</span>}
        open={is2FAModalOpen}
        onCancel={() => setIs2FAModalOpen(false)}
        footer={null}
        width={450}
        closeIcon={<CloseCircleOutlined className="text-slate-400 hover:text-white" />}
        className="glass-modal"
      >
        <div className="space-y-6 pt-4 text-center">
          <div className="bg-slate-900/50 p-4 rounded-xl border border-slate-700">
            <Text className="block text-slate-400 mb-4">Scan this QR code with your authenticator app:</Text>
            <div className="bg-white p-2 rounded-lg inline-block shadow-lg">
              {/* QR Code would go here */}
              <div className="w-40 h-40 bg-slate-100 flex items-center justify-center">
                <div className="text-center">
                  <SecurityScanOutlined className="text-3xl text-slate-400 mb-2" />
                  <Text className="text-slate-500 text-xs block">QR Code</Text>
                </div>
              </div>
            </div>
          </div>

          <div className="text-left">
            <Text className="text-slate-400 text-xs uppercase font-bold mb-1 block">Manual Entry Code</Text>
            <div className="flex items-center gap-2">
              <code className="bg-slate-800 border border-slate-700 text-emerald-400 px-3 py-2 rounded-lg flex-1 text-center font-mono text-lg tracking-wider">{secret || 'ABCD-EFGH-IJKL'}</code>
              <Button icon={<CopyOutlined />} onClick={() => { navigator.clipboard.writeText(secret); message.success('Copied'); }} className="!bg-slate-800 !border-slate-700 !text-slate-300" />
            </div>
          </div>

          <Divider className="border-slate-700" />

          <Form layout="vertical" onFinish={(v: { code: string }) => handleVerify2FA(v.code)}>
            <Form.Item name="code" label={<Text className="text-slate-300">Enter verification code</Text>} rules={[{ required: true }]}>
              <Input maxLength={6} className="text-center text-2xl tracking-[0.5em] font-mono h-12 !bg-slate-900 !border-slate-700 !text-white rounded-lg focus:!border-emerald-500" placeholder="000000" />
            </Form.Item>
            <Button type="primary" htmlType="submit" block size="large" className="!bg-emerald-500 !border-emerald-500 !shadow-[0_0_15px_rgba(16,185,129,0.3)] !rounded-lg">Verify and Enable</Button>
          </Form>
        </div>
      </Modal>

      {/* Create API Key Modal */}
      <Modal
        title={<span className="text-white">Create API Key</span>}
        open={isApiKeyModalOpen}
        onCancel={() => { setIsApiKeyModalOpen(false); setNewApiKey(''); }}
        footer={null}
        className="glass-modal"
        closeIcon={<CloseCircleOutlined className="text-slate-400 hover:text-white" />}
      >
        {newApiKey ? (
          <div className="space-y-6 pt-4">
            <div className="bg-emerald-500/10 p-4 rounded-xl border border-emerald-500/20 text-center">
              <CheckCircleFilled className="text-4xl text-emerald-500 mb-2" />
              <Title level={4} className="!text-white !mb-1">API Key Created!</Title>
              <Text className="text-slate-400 block">Please copy your key now. You won't be able to see it again.</Text>
            </div>

            <div className="bg-slate-900 p-4 rounded-xl border border-slate-700">
              <Text className="text-slate-500 text-xs uppercase font-bold mb-2 block">Your API Key</Text>
              <div className="flex items-center gap-2">
                <code className="bg-black/30 px-3 py-2 rounded block flex-1 break-all text-emerald-400 font-mono select-all">{newApiKey}</code>
                <Button icon={<CopyOutlined />} onClick={() => { navigator.clipboard.writeText(newApiKey); message.success('Copied!'); }} className="!bg-slate-800 !border-slate-700 !text-slate-300" />
              </div>
            </div>
            <Button block type="primary" size="large" onClick={() => { setIsApiKeyModalOpen(false); setNewApiKey(''); }} className="!bg-emerald-500 !border-emerald-500 !rounded-lg">Done</Button>
          </div>
        ) : (
          <div className="pt-4">
            <Form form={apiKeyForm} layout="vertical" onFinish={handleCreateApiKey}>
              <Form.Item name="name" label={<Text className="text-slate-300">Key Name</Text>} rules={[{ required: true }]}>
                <Input placeholder="e.g., My Trading Bot" className="!bg-slate-900 !border-slate-700 !text-white h-10 rounded-lg focus:!border-emerald-500" />
              </Form.Item>
              <div className="bg-blue-500/10 p-3 rounded-lg border border-blue-500/20 mb-6">
                <Text className="text-blue-200 text-sm">
                  This key will define permissions for external access. Keep it secure.
                </Text>
              </div>
              <Button type="primary" htmlType="submit" block size="large" className="!bg-emerald-500 !border-emerald-500 !shadow-[0_0_15px_rgba(16,185,129,0.3)] !rounded-lg">Generate Key</Button>
            </Form>
          </div>
        )}
      </Modal>
    </div>
  );
};

export default SettingsPage;
