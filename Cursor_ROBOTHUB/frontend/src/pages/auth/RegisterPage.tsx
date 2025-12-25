/**
 * Register Page
 * Redirects to pricing since users are created after purchase
 * and receive credentials via email.
 */
import React from 'react';
import { Card, Typography, Button, Space, Divider } from 'antd';
import {
  RobotOutlined,
  CheckCircleOutlined,
  DollarOutlined,
  MailOutlined,
  SettingOutlined,
  ArrowRightOutlined,
} from '@ant-design/icons';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';

const { Title, Text, Paragraph } = Typography;

const RegisterPage: React.FC = () => {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const referralCode = searchParams.get('ref') || '';

  const steps = [
    {
      icon: <DollarOutlined className="text-2xl" />,
      title: 'Choose Your Plan',
      description: 'Select the Robot ($8,000) or Signals ($120/mo) plan that fits your trading needs.'
    },
    {
      icon: <MailOutlined className="text-2xl" />,
      title: 'Receive Your Credentials',
      description: 'After purchase, you\'ll receive an email with your temporary login credentials.'
    },
    {
      icon: <SettingOutlined className="text-2xl" />,
      title: 'Set Up Your Account',
      description: 'Log in with your temporary password and set up your account, including connecting your MT5 broker.'
    },
    {
      icon: <RobotOutlined className="text-2xl" />,
      title: 'Start Trading',
      description: 'Activate your robot or follow our signals and let AI work for you 24/7.'
    }
  ];

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-900 via-slate-800 to-slate-900 flex items-center justify-center p-4">
      <div className="w-full max-w-2xl">
        {/* Logo */}
        <div className="text-center mb-8">
          <Link to="/" className="inline-flex items-center gap-2">
            <RobotOutlined className="text-4xl text-emerald-400" />
            <span className="text-2xl font-bold text-white">RobotTraderHub</span>
          </Link>
        </div>

        <Card className="bg-slate-800 border-slate-700">
          <div className="text-center mb-8">
            <Title level={2} className="!text-white !mb-2">
              Get Started with RobotTraderHub
            </Title>
            <Paragraph className="text-slate-400 text-lg">
              Purchase a plan to receive your account credentials
            </Paragraph>
          </div>

          {/* Steps */}
          <div className="space-y-6 mb-8">
            {steps.map((step, index) => (
              <div key={index} className="flex gap-4 items-start">
                <div className="w-12 h-12 rounded-full bg-emerald-500/20 flex items-center justify-center flex-shrink-0 text-emerald-400">
                  {step.icon}
                </div>
                <div>
                  <Text strong className="text-white block mb-1">
                    Step {index + 1}: {step.title}
                  </Text>
                  <Text className="text-slate-400">
                    {step.description}
                  </Text>
                </div>
              </div>
            ))}
          </div>

          <Divider className="!border-slate-700" />

          {/* CTA */}
          <div className="text-center">
            <Space direction="vertical" size="large" className="w-full">
              <Button
                type="primary"
                size="large"
                icon={<ArrowRightOutlined />}
                onClick={() => navigate(`/pricing${referralCode ? `?ref=${referralCode}` : ''}`)}
                className="!bg-emerald-500 !border-emerald-500 !h-14 !text-lg !px-12"
              >
                View Plans & Pricing
              </Button>

              <div className="flex items-center justify-center gap-6 text-slate-400 text-sm">
                <span className="flex items-center gap-1">
                  <CheckCircleOutlined className="text-emerald-400" /> No subscription lock-in
                </span>
                <span className="flex items-center gap-1">
                  <CheckCircleOutlined className="text-emerald-400" /> 24/7 Cloud execution
                </span>
                <span className="flex items-center gap-1">
                  <CheckCircleOutlined className="text-emerald-400" /> Full MT5 integration
                </span>
              </div>
            </Space>
          </div>

          <Divider className="!border-slate-700" />

          {/* Already have account */}
          <div className="text-center">
            <Text className="text-slate-400">
              Already purchased?{' '}
              <Link to="/login" className="text-emerald-400 hover:text-emerald-300">
                Sign in here
              </Link>
            </Text>
            <br />
            <Text className="text-slate-500 text-sm mt-2 block">
              Check your email for your temporary password, or{' '}
              <Link to="/forgot-password" className="text-emerald-400 hover:text-emerald-300">
                reset your password
              </Link>
            </Text>
          </div>
        </Card>

        {/* Support */}
        <div className="text-center mt-6">
          <Text className="text-slate-500 text-sm">
            Questions? Contact us at{' '}
            <a href="mailto:support@robottraderhub.com" className="text-emerald-400">
              support@robottraderhub.com
            </a>
          </Text>
        </div>
      </div>
    </div>
  );
};

export default RegisterPage;
