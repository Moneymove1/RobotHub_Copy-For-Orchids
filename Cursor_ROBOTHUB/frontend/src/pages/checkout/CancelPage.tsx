import React from 'react';
import { Result, Button, Card, Typography, Space } from 'antd';
import { CloseCircleOutlined, ShoppingCartOutlined, CustomerServiceOutlined } from '@ant-design/icons';
import { useNavigate } from 'react-router-dom';

const { Paragraph, Text } = Typography;

export const CheckoutCancelPage: React.FC = () => {
  const navigate = useNavigate();

  return (
    <div className="min-h-screen flex items-center justify-center bg-gray-50 p-4">
      <Card className="w-full max-w-lg">
        <Result
          status="warning"
          icon={<CloseCircleOutlined style={{ color: '#faad14' }} />}
          title="Payment Cancelled"
          subTitle={
            <Paragraph className="text-gray-600">
              Your payment was cancelled. Don't worry, no charges have been made.
            </Paragraph>
          }
        />

        <div className="bg-gray-50 rounded-lg p-4 mb-6">
          <Text strong>Having trouble with payment?</Text>
          <ul className="list-disc pl-5 text-gray-600 mt-2 space-y-1">
            <li>Ensure your card details are correct</li>
            <li>Check if your bank is blocking the transaction</li>
            <li>Try a different payment method</li>
            <li>Contact our support team for assistance</li>
          </ul>
        </div>

        <Space direction="vertical" className="w-full" size="middle">
          <Button
            type="primary"
            size="large"
            icon={<ShoppingCartOutlined />}
            onClick={() => navigate('/pricing')}
            block
          >
            Try Again
          </Button>
          <Button
            size="large"
            icon={<CustomerServiceOutlined />}
            onClick={() => navigate('/support')}
            block
          >
            Contact Support
          </Button>
          <Button
            type="link"
            onClick={() => navigate('/dashboard')}
            block
          >
            Return to Dashboard
          </Button>
        </Space>
      </Card>
    </div>
  );
};

export default CheckoutCancelPage;

