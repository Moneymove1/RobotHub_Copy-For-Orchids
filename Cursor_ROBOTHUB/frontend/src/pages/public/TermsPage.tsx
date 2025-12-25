/**
 * Terms of Service Page
 */
import React from 'react';
import { Typography, Card, Button } from 'antd';
import { RobotOutlined } from '@ant-design/icons';
import { useNavigate } from 'react-router-dom';

const { Title, Paragraph, Text } = Typography;

export const TermsPage: React.FC = () => {
  const navigate = useNavigate();

  return (
    <div className="min-h-screen bg-slate-50 dark:bg-slate-900">
      {/* Navigation */}
      <nav className="fixed top-0 left-0 right-0 z-50 bg-white/80 dark:bg-slate-900/80 backdrop-blur-lg border-b border-slate-200 dark:border-slate-800">
        <div className="max-w-7xl mx-auto px-6 h-16 flex items-center justify-between">
          <div className="flex items-center gap-2 cursor-pointer" onClick={() => navigate('/')}>
            <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-emerald-400 to-emerald-600 flex items-center justify-center">
              <RobotOutlined className="text-white text-xl" />
            </div>
            <span className="text-xl font-bold text-slate-800 dark:text-white">RobotTraderHub</span>
          </div>
          <Button type="primary" onClick={() => navigate('/register')} className="bg-emerald-500">Get Started</Button>
        </div>
      </nav>

      <div className="pt-32 pb-20 px-6">
        <div className="max-w-4xl mx-auto">
          <Card>
            <Title level={1}>Terms of Service</Title>
            <Text type="secondary">Last updated: January 2024</Text>

            <Title level={3} className="mt-8">1. Acceptance of Terms</Title>
            <Paragraph>
              By accessing and using RobotTraderHub, you accept and agree to be bound by the terms and provision of this agreement.
            </Paragraph>

            <Title level={3}>2. Description of Service</Title>
            <Paragraph>
              RobotTraderHub provides automated trading services, trading signals, and related tools for forex and cryptocurrency trading. Our services are provided "as is" and we make no warranties regarding trading performance or profitability.
            </Paragraph>

            <Title level={3}>3. Risk Disclaimer</Title>
            <Paragraph>
              Trading foreign exchange and cryptocurrency carries a high level of risk and may not be suitable for all investors. Before deciding to trade, you should carefully consider your investment objectives, level of experience, and risk appetite. The possibility exists that you could sustain a loss of some or all of your initial investment.
            </Paragraph>

            <Title level={3}>4. User Responsibilities</Title>
            <Paragraph>
              Users are responsible for maintaining the confidentiality of their account credentials. You agree to accept responsibility for all activities that occur under your account.
            </Paragraph>

            <Title level={3}>5. Subscription and Payments</Title>
            <Paragraph>
              Subscription fees are billed in advance on a monthly or yearly basis. All fees are non-refundable except as required by law or as explicitly stated in our refund policy.
            </Paragraph>

            <Title level={3}>6. Intellectual Property</Title>
            <Paragraph>
              All content, features, and functionality of our platform are owned by RobotTraderHub and are protected by international copyright, trademark, and other intellectual property laws.
            </Paragraph>

            <Title level={3}>7. Limitation of Liability</Title>
            <Paragraph>
              RobotTraderHub shall not be liable for any indirect, incidental, special, consequential, or punitive damages resulting from your use of or inability to use the service.
            </Paragraph>

            <Title level={3}>8. Modifications</Title>
            <Paragraph>
              We reserve the right to modify or replace these terms at any time. Continued use of the service after any such changes constitutes your acceptance of the new terms.
            </Paragraph>

            <Title level={3}>9. Contact</Title>
            <Paragraph>
              For questions about these Terms of Service, please contact us at legal@robottraderhub.com.
            </Paragraph>
          </Card>
        </div>
      </div>
    </div>
  );
};

export default TermsPage;
