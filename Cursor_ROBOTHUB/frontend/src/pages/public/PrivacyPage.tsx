/**
 * Privacy Policy Page
 */
import React from 'react';
import { Typography, Card, Button } from 'antd';
import { RobotOutlined } from '@ant-design/icons';
import { useNavigate } from 'react-router-dom';

const { Title, Paragraph, Text } = Typography;

export const PrivacyPage: React.FC = () => {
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
            <Title level={1}>Privacy Policy</Title>
            <Text type="secondary">Last updated: January 2024</Text>

            <Title level={3} className="mt-8">1. Information We Collect</Title>
            <Paragraph>
              We collect information you provide directly to us, such as when you create an account, make a purchase, or contact us for support. This includes:
            </Paragraph>
            <ul className="list-disc pl-8 mb-4">
              <li>Name and email address</li>
              <li>Payment information</li>
              <li>Trading account credentials (encrypted)</li>
              <li>Usage data and preferences</li>
            </ul>

            <Title level={3}>2. How We Use Your Information</Title>
            <Paragraph>
              We use the information we collect to:
            </Paragraph>
            <ul className="list-disc pl-8 mb-4">
              <li>Provide, maintain, and improve our services</li>
              <li>Process transactions and send related information</li>
              <li>Send technical notices and support messages</li>
              <li>Respond to your comments and questions</li>
            </ul>

            <Title level={3}>3. Data Security</Title>
            <Paragraph>
              We take reasonable measures to help protect your personal information from loss, theft, misuse, and unauthorized access. All sensitive data, including trading credentials, is encrypted using AES-256 encryption.
            </Paragraph>

            <Title level={3}>4. Data Sharing</Title>
            <Paragraph>
              We do not sell, trade, or rent your personal information to third parties. We may share information with service providers who assist in our operations, subject to confidentiality agreements.
            </Paragraph>

            <Title level={3}>5. Your Rights</Title>
            <Paragraph>
              You have the right to access, correct, or delete your personal information. You can manage your account settings or contact us to exercise these rights.
            </Paragraph>

            <Title level={3}>6. Cookies</Title>
            <Paragraph>
              We use cookies and similar technologies to collect usage data and improve your experience. You can control cookie settings through your browser preferences.
            </Paragraph>

            <Title level={3}>7. Changes to This Policy</Title>
            <Paragraph>
              We may update this privacy policy from time to time. We will notify you of any changes by posting the new policy on this page.
            </Paragraph>

            <Title level={3}>8. Contact Us</Title>
            <Paragraph>
              If you have questions about this Privacy Policy, please contact us at privacy@robottraderhub.com.
            </Paragraph>
          </Card>
        </div>
      </div>
    </div>
  );
};

export default PrivacyPage;
