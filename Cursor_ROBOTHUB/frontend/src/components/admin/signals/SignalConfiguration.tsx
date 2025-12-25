import React, { useState, useEffect } from 'react';
import { Card, Form, InputNumber, Button, message, Space, Row, Col, Alert } from 'antd';
import { SaveOutlined, ReloadOutlined } from '@ant-design/icons';

interface SignalConfig {
  rsi_period: number;
  rsi_overbought: number;
  rsi_oversold: number;
  min_confidence: number;
  signal_timeframe: string;
  distribution_enabled: boolean;
}

const SignalConfiguration: React.FC = () => {
  const [form] = Form.useForm();
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    loadConfiguration();
  }, []);

  const loadConfiguration = async () => {
    try {
      setLoading(true);
      // TODO: Replace with actual API endpoint
      // const response = await apiService.get('/admin/signals/config');
      const mockConfig: SignalConfig = {
        rsi_period: 14,
        rsi_overbought: 70,
        rsi_oversold: 30,
        min_confidence: 60,
        signal_timeframe: '1H',
        distribution_enabled: true,
      };
      form.setFieldsValue(mockConfig);
    } catch (error) {
      message.error('Failed to load configuration');
    } finally {
      setLoading(false);
    }
  };

  const handleSave = async (values: SignalConfig) => {
    try {
      setSaving(true);
      // TODO: Replace with actual API endpoint
      // await apiService.put('/admin/signals/config', values);
      message.success('Configuration saved successfully');
    } catch (error: any) {
      message.error(error.message || 'Failed to save configuration');
    } finally {
      setSaving(false);
    }
  };

  return (
    <div>
      <Alert
        message="Signal Configuration"
        description="Configure RSI parameters and signal generation settings. Changes will affect all new signals generated."
        type="info"
        showIcon
        style={{ marginBottom: '24px' }}
      />

      <Card>
        <Form
          form={form}
          layout="vertical"
          onFinish={handleSave}
          initialValues={{
            rsi_period: 14,
            rsi_overbought: 70,
            rsi_oversold: 30,
            min_confidence: 60,
            signal_timeframe: '1H',
            distribution_enabled: true,
          }}
        >
          <Row gutter={[16, 16]}>
            <Col xs={24} sm={12} md={8}>
              <Form.Item
                name="rsi_period"
                label="RSI Period"
                rules={[
                  { required: true, message: 'Please enter RSI period' },
                  { type: 'number', min: 5, max: 30 },
                ]}
              >
                <InputNumber style={{ width: '100%' }} min={5} max={30} />
              </Form.Item>
            </Col>
            <Col xs={24} sm={12} md={8}>
              <Form.Item
                name="rsi_overbought"
                label="RSI Overbought Threshold"
                rules={[
                  { required: true, message: 'Please enter overbought threshold' },
                  { type: 'number', min: 60, max: 90 },
                ]}
              >
                <InputNumber style={{ width: '100%' }} min={60} max={90} />
              </Form.Item>
            </Col>
            <Col xs={24} sm={12} md={8}>
              <Form.Item
                name="rsi_oversold"
                label="RSI Oversold Threshold"
                rules={[
                  { required: true, message: 'Please enter oversold threshold' },
                  { type: 'number', min: 10, max: 40 },
                ]}
              >
                <InputNumber style={{ width: '100%' }} min={10} max={40} />
              </Form.Item>
            </Col>
            <Col xs={24} sm={12} md={8}>
              <Form.Item
                name="min_confidence"
                label="Minimum Confidence Level (%)"
                rules={[
                  { required: true, message: 'Please enter minimum confidence' },
                  { type: 'number', min: 0, max: 100 },
                ]}
              >
                <InputNumber style={{ width: '100%' }} min={0} max={100} />
              </Form.Item>
            </Col>
            <Col xs={24} sm={12} md={8}>
              <Form.Item
                name="signal_timeframe"
                label="Default Timeframe"
                rules={[{ required: true, message: 'Please enter timeframe' }]}
              >
                <InputNumber
                  style={{ width: '100%' }}
                  addonAfter="minutes"
                  min={1}
                  max={1440}
                />
              </Form.Item>
            </Col>
          </Row>

          <Form.Item>
            <Space>
              <Button
                type="primary"
                htmlType="submit"
                icon={<SaveOutlined />}
                loading={saving}
              >
                Save Configuration
              </Button>
              <Button
                icon={<ReloadOutlined />}
                onClick={loadConfiguration}
                loading={loading}
              >
                Reload
              </Button>
            </Space>
          </Form.Item>
        </Form>
      </Card>
    </div>
  );
};

export default SignalConfiguration;

