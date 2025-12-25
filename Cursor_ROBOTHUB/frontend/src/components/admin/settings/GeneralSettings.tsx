import React, { useState, useEffect } from 'react';
import { Card, Form, Input, Switch, Button, message, Space } from 'antd';
import { SaveOutlined, ReloadOutlined } from '@ant-design/icons';

interface GeneralSettingsData {
  platform_name: string;
  platform_email: string;
  maintenance_mode: boolean;
  registration_enabled: boolean;
  max_login_attempts: number;
  session_timeout: number;
}

const GeneralSettings: React.FC = () => {
  const [form] = Form.useForm();
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    loadSettings();
  }, []);

  const loadSettings = async () => {
    try {
      setLoading(true);
      // TODO: Replace with actual API endpoint
      // const response = await apiService.get('/admin/settings/general');
      const mockSettings: GeneralSettingsData = {
        platform_name: 'RobotTraderHub',
        platform_email: 'support@robottraderhub.com',
        maintenance_mode: false,
        registration_enabled: true,
        max_login_attempts: 5,
        session_timeout: 30,
      };
      form.setFieldsValue(mockSettings);
    } catch (error) {
      message.error('Failed to load settings');
    } finally {
      setLoading(false);
    }
  };

  const handleSave = async (values: GeneralSettingsData) => {
    try {
      setSaving(true);
      // TODO: Replace with actual API endpoint
      // await apiService.put('/admin/settings/general', values);
      message.success('Settings saved successfully');
    } catch (error: any) {
      message.error(error.message || 'Failed to save settings');
    } finally {
      setSaving(false);
    }
  };

  return (
    <Card
      title="General Settings"
      loading={loading}
      extra={
        <Space>
          <Button icon={<ReloadOutlined />} onClick={loadSettings}>
            Reload
          </Button>
        </Space>
      }
    >
      <Form
        form={form}
        layout="vertical"
        onFinish={handleSave}
      >
        <Form.Item
          name="platform_name"
          label="Platform Name"
          rules={[{ required: true, message: 'Please enter platform name' }]}
        >
          <Input />
        </Form.Item>
        <Form.Item
          name="platform_email"
          label="Platform Email"
          rules={[
            { required: true, message: 'Please enter platform email' },
            { type: 'email', message: 'Please enter a valid email' },
          ]}
        >
          <Input type="email" />
        </Form.Item>
        <Form.Item
          name="maintenance_mode"
          label="Maintenance Mode"
          valuePropName="checked"
        >
          <Switch />
        </Form.Item>
        <Form.Item
          name="registration_enabled"
          label="Enable Registration"
          valuePropName="checked"
        >
          <Switch />
        </Form.Item>
        <Form.Item
          name="max_login_attempts"
          label="Max Login Attempts"
          rules={[{ required: true, message: 'Please enter max login attempts' }]}
        >
          <Input type="number" min={3} max={10} />
        </Form.Item>
        <Form.Item
          name="session_timeout"
          label="Session Timeout (minutes)"
          rules={[{ required: true, message: 'Please enter session timeout' }]}
        >
          <Input type="number" min={5} max={480} />
        </Form.Item>
        <Form.Item>
          <Button type="primary" htmlType="submit" icon={<SaveOutlined />} loading={saving}>
            Save Settings
          </Button>
        </Form.Item>
      </Form>
    </Card>
  );
};

export default GeneralSettings;

