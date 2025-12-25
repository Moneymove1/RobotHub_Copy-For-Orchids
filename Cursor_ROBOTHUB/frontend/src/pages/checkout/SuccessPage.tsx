import React, { useEffect, useState } from 'react';
import { Result, Button, Card, Spin, Typography, Descriptions, Divider } from 'antd';
import { CheckCircleOutlined, RocketOutlined, DashboardOutlined, SettingOutlined } from '@ant-design/icons';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { apiService } from '../../services/api';
import confetti from 'canvas-confetti';

const { Title, Paragraph, Text } = Typography;

interface OrderDetails {
  id: string;
  product_name: string;
  amount: number;
  currency: string;
  invoice_number: string;
  created_at: string;
}

export const CheckoutSuccessPage: React.FC = () => {
  const [searchParams] = useSearchParams();
  const sessionId = searchParams.get('session_id');
  const navigate = useNavigate();
  
  const [loading, setLoading] = useState(true);
  const [orderDetails, setOrderDetails] = useState<OrderDetails | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    // Trigger confetti on success
    const triggerConfetti = () => {
      confetti({
        particleCount: 100,
        spread: 70,
        origin: { y: 0.6 },
        colors: ['#1890ff', '#52c41a', '#faad14'],
      });
    };

    const fetchOrderDetails = async () => {
      if (!sessionId) {
        setLoading(false);
        triggerConfetti();
        return;
      }

      try {
        const response = await apiService.get(`/api/billing/checkout-session/${sessionId}`);
        setOrderDetails(response.data);
        triggerConfetti();
      } catch (err: any) {
        console.error('Failed to fetch order details:', err);
        // Still show success even if details fail
        triggerConfetti();
      } finally {
        setLoading(false);
      }
    };

    fetchOrderDetails();
  }, [sessionId]);

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-50">
        <Card className="text-center p-8">
          <Spin size="large" />
          <Paragraph className="mt-4">Processing your order...</Paragraph>
        </Card>
      </div>
    );
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-blue-50 to-green-50 p-4">
      <Card className="w-full max-w-lg shadow-xl">
        <Result
          icon={<CheckCircleOutlined style={{ color: '#52c41a', fontSize: 72 }} />}
          title={
            <Title level={2} className="!mb-0">
              Payment Successful! 🎉
            </Title>
          }
          subTitle={
            <Paragraph className="text-lg text-gray-600">
              Thank you for your purchase. Your order has been confirmed.
            </Paragraph>
          }
        />

        {orderDetails && (
          <>
            <Divider />
            <Descriptions
              title="Order Details"
              bordered
              column={1}
              size="small"
              className="mb-6"
            >
              <Descriptions.Item label="Product">
                {orderDetails.product_name}
              </Descriptions.Item>
              <Descriptions.Item label="Amount">
                <Text strong className="text-lg">
                  ${(orderDetails.amount / 100).toFixed(2)} {orderDetails.currency}
                </Text>
              </Descriptions.Item>
              <Descriptions.Item label="Invoice">
                {orderDetails.invoice_number}
              </Descriptions.Item>
              <Descriptions.Item label="Date">
                {new Date(orderDetails.created_at).toLocaleDateString()}
              </Descriptions.Item>
            </Descriptions>
          </>
        )}

        <div className="bg-blue-50 rounded-lg p-4 mb-6">
          <Title level={5} className="!mb-2">
            <RocketOutlined className="mr-2" />
            What's Next?
          </Title>
          <ul className="list-disc pl-5 text-gray-600 space-y-1">
            <li>Access your new features from the dashboard</li>
            <li>Complete the setup wizard if prompted</li>
            <li>Check your email for the invoice</li>
          </ul>
        </div>

        <div className="flex flex-col sm:flex-row gap-3">
          <Button
            type="primary"
            size="large"
            icon={<DashboardOutlined />}
            onClick={() => navigate('/dashboard')}
            block
          >
            Go to Dashboard
          </Button>
          <Button
            size="large"
            icon={<SettingOutlined />}
            onClick={() => navigate('/robot')}
            block
          >
            Configure Robot
          </Button>
        </div>
      </Card>
    </div>
  );
};

export default CheckoutSuccessPage;

