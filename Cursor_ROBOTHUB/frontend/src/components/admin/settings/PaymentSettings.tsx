import React, { useState, useEffect } from 'react';
import { Card, Form, Input, Switch, Button, message, Space, Tabs } from 'antd';
import { SaveOutlined, ReloadOutlined } from '@ant-design/icons';

const { TabPane } = Tabs;

interface StripeSettings {
  enabled: boolean;
  publishable_key: string;
  secret_key: string;
  webhook_secret: string;
}

interface PayPalSettings {
  enabled: boolean;
  client_id: string;
  client_secret: string;
  mode: 'sandbox' | 'live';
}

const PaymentSettings: React.FC = () => {
  const [stripeForm] = Form.useForm();
  const [paypalForm] = Form.useForm();
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    loadSettings();
  }, []);

  const loadSettings = async () => {
    try {
      setLoading(true);
      // TODO: Replace with actual API endpoint
      // const response = await apiService.get('/admin/settings/payment');
      const mockStripeSettings: StripeSettings = {
        enabled: true,
        publishable_key: '',
        secret_key: '',
        webhook_secret: '',
      };
      const mockPayPalSettings: PayPalSettings = {
        enabled: false,
        client_id: '',
        client_secret: '',
        mode: 'sandbox',
      };
      stripeForm.setFieldsValue(mockStripeSettings);
      paypalForm.setFieldsValue(mockPayPalSettings);
    } catch (error) {
      message.error('Failed to load payment settings');
    } finally {
      setLoading(false);
    }
  };

  const handleStripeSave = async (values: StripeSettings) => {
    try {
      setSaving(true);
      // TODO: Replace with actual API endpoint
      // await apiService.put('/admin/settings/payment/stripe', values);
      message.success('Stripe settings saved successfully');
    } catch (error: any) {
      message.error(error.message || 'Failed to save Stripe settings');
    } finally {
      setSaving(false);
    }
  };

  const handlePayPalSave = async (values: PayPalSettings) => {
    try {
      setSaving(true);
      // TODO: Replace with actual API endpoint
      // await apiService.put('/admin/settings/payment/paypal', values);
      message.success('PayPal settings saved successfully');
    } catch (error: any) {
      message.error(error.message || 'Failed to save PayPal settings');
    } finally {
      setSaving(false);
    }
  };

  return (
    <Card
      title="Payment Settings"
      loading={loading}
      extra={
        <Button icon={<ReloadOutlined />} onClick={loadSettings}>
          Reload
        </Button>
      }
    >
      <Tabs defaultActiveKey="stripe">
        <TabPane tab="Stripe" key="stripe">
          <Form
            form={stripeForm}
            layout="vertical"
            onFinish={handleStripeSave}
          >
            <Form.Item
              name="enabled"
              label="Enable Stripe"
              valuePropName="checked"
            >
              <Switch />
            </Form.Item>
            <Form.Item
              name="publishable_key"
              label="Publishable Key"
              rules={[{ required: true, message: 'Please enter publishable key' }]}
            >
              <Input />
            </Form.Item>
            <Form.Item
              name="secret_key"
              label="Secret Key"
              rules={[{ required: true, message: 'Please enter secret key' }]}
            >
              <Input.Password />
            </Form.Item>
            <Form.Item
              name="webhook_secret"
              label="Webhook Secret"
              rules={[{ required: true, message: 'Please enter webhook secret' }]}
            >
              <Input.Password />
            </Form.Item>
            <Form.Item>
              <Button type="primary" htmlType="submit" icon={<SaveOutlined />} loading={saving}>
                Save Stripe Settings
              </Button>
            </Form.Item>
          </Form>
        </TabPane>
        <TabPane tab="PayPal" key="paypal">
          <Form
            form={paypalForm}
            layout="vertical"
            onFinish={handlePayPalSave}
          >
            <Form.Item
              name="enabled"
              label="Enable PayPal"
              valuePropName="checked"
            >
              <Switch />
            </Form.Item>
            <Form.Item
              name="client_id"
              label="Client ID"
              rules={[{ required: true, message: 'Please enter client ID' }]}
            >
              <Input />
            </Form.Item>
            <Form.Item
              name="client_secret"
              label="Client Secret"
              rules={[{ required: true, message: 'Please enter client secret' }]}
            >
              <Input.Password />
            </Form.Item>
            <Form.Item
              name="mode"
              label="Mode"
              rules={[{ required: true, message: 'Please select mode' }]}
            >
              <Input />
            </Form.Item>
            <Form.Item>
              <Button type="primary" htmlType="submit" icon={<SaveOutlined />} loading={saving}>
                Save PayPal Settings
              </Button>
            </Form.Item>
          </Form>
        </TabPane>
      </Tabs>
    </Card>
  );
};

export default PaymentSettings;

