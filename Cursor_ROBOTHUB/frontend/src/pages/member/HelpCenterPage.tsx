/**
 * Help Center Page - Complete Implementation
 * Documentation and FAQ
 */
import React, { useState } from 'react';
import { Card, Row, Col, Typography, Input, Collapse, Tag, Button, List, Divider } from 'antd';
import {
  QuestionCircleOutlined, SearchOutlined, RobotOutlined, WalletOutlined,
  SafetyOutlined, SettingOutlined, ThunderboltOutlined, TeamOutlined,
  BookOutlined, PlayCircleOutlined, FileTextOutlined, CustomerServiceOutlined,
  ArrowRightOutlined,
} from '@ant-design/icons';
import { motion } from 'framer-motion';
import { useNavigate } from 'react-router-dom';

const { Title, Text, Paragraph } = Typography;
const { Panel } = Collapse;

const categories = [
  { id: 'getting-started', icon: <RobotOutlined />, title: 'Getting Started', color: '#10B981', articles: 8 },
  { id: 'robot', icon: <SettingOutlined />, title: 'Robot Configuration', color: '#3B82F6', articles: 12 },
  { id: 'signals', icon: <ThunderboltOutlined />, title: 'Trading Signals', color: '#F59E0B', articles: 6 },
  { id: 'billing', icon: <WalletOutlined />, title: 'Billing & Payments', color: '#8B5CF6', articles: 5 },
  { id: 'security', icon: <SafetyOutlined />, title: 'Security', color: '#EF4444', articles: 7 },
  { id: 'community', icon: <TeamOutlined />, title: 'Community', color: '#EC4899', articles: 4 },
];

const popularArticles = [
  { title: 'How to connect your MT5 account', category: 'Getting Started' },
  { title: 'Understanding risk settings', category: 'Robot Configuration' },
  { title: 'Reading and using trading signals', category: 'Trading Signals' },
  { title: 'Managing your subscription', category: 'Billing & Payments' },
  { title: 'Setting up 2FA authentication', category: 'Security' },
];

const faqs = [
  {
    question: 'How do I connect my MT5 trading account?',
    answer: 'Go to Settings → Trading Accounts → Connect Account. Enter your MT5 login credentials, password, and server. Your credentials are encrypted using AES-256 encryption for security.',
  },
  {
    question: 'What brokers are supported?',
    answer: 'We support all major MT5 brokers including IC Markets, Pepperstone, Exness, XM, FxPro, OANDA, and many more. If your broker offers MT5, it should work with our platform.',
  },
  {
    question: 'Is my trading account safe?',
    answer: 'Yes, absolutely. We use bank-level encryption (AES-256) for all credentials. We never store passwords in plain text, and you can disconnect your account at any time. We only execute trades based on your configuration.',
  },
  {
    question: 'How does the trading robot work?',
    answer: 'Our AI-powered robot runs 24/7 on cloud servers. It analyzes markets using multiple indicators (EMA, RSI, MACD, etc.) and executes trades based on your configured risk settings. You can enable/disable it anytime from the dashboard.',
  },
  {
    question: 'What is the minimum deposit required?',
    answer: 'The minimum deposit depends on your broker. We recommend starting with at least $500-$1000 for optimal risk management, but technically the robot can work with any account size.',
  },
  {
    question: 'Can I use the robot with a demo account?',
    answer: 'Yes! We actually recommend testing with a demo account first. Simply connect your demo MT5 account and enable the robot to see how it performs before using real money.',
  },
  {
    question: 'How accurate are the trading signals?',
    answer: 'Our signals have an average win rate of 68% based on historical performance. However, past performance does not guarantee future results. Always use proper risk management.',
  },
  {
    question: 'What is your refund policy?',
    answer: 'We offer a 30-day money-back guarantee on all purchases. If you\'re not satisfied, contact support for a full refund. Terms and conditions apply.',
  },
  {
    question: 'How do I cancel my subscription?',
    answer: 'Go to Settings → Subscription → Cancel Subscription. Your access will continue until the end of the current billing period. You can reactivate anytime.',
  },
  {
    question: 'Can I change my plan?',
    answer: 'Yes, you can upgrade or downgrade your plan at any time. Go to Settings → Subscription → Change Plan. Upgrades are effective immediately; downgrades apply at the next billing cycle.',
  },
];

export const HelpCenterPage: React.FC = () => {
  const navigate = useNavigate();
  const [searchQuery, setSearchQuery] = useState('');
  const [filteredFaqs, setFilteredFaqs] = useState(faqs);

  const handleSearch = (value: string) => {
    setSearchQuery(value);
    if (!value.trim()) {
      setFilteredFaqs(faqs);
    } else {
      setFilteredFaqs(
        faqs.filter(
          faq =>
            faq.question.toLowerCase().includes(value.toLowerCase()) ||
            faq.answer.toLowerCase().includes(value.toLowerCase())
        )
      );
    }
  };

  return (
    <div className="p-6 space-y-6">
      {/* Header with Search */}
      <div className="bg-gradient-to-r from-emerald-500 to-teal-600 rounded-2xl p-8 text-white text-center">
        <BookOutlined className="text-5xl mb-4" />
        <Title level={1} className="text-white mb-2">Help Center</Title>
        <Paragraph className="text-white/80 text-lg max-w-xl mx-auto mb-6">
          Find answers to common questions and learn how to use RobotTraderHub
        </Paragraph>
        <Input
          size="large"
          placeholder="Search for answers..."
          prefix={<SearchOutlined />}
          value={searchQuery}
          onChange={(e) => handleSearch(e.target.value)}
          className="max-w-lg mx-auto rounded-xl"
          style={{ height: 50 }}
        />
      </div>

      {/* Quick Links */}
      <Row gutter={[16, 16]}>
        {[
          { icon: <PlayCircleOutlined />, title: 'Watch Tutorials', description: 'Video guides', color: '#EF4444' },
          { icon: <FileTextOutlined />, title: 'Documentation', description: 'Detailed docs', color: '#3B82F6' },
          { icon: <CustomerServiceOutlined />, title: 'Contact Support', description: 'Get help', color: '#10B981', onClick: () => navigate('/support') },
        ].map((item, i) => (
          <Col xs={24} sm={8} key={i}>
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: i * 0.1 }}
            >
              <Card 
                className="cursor-pointer hover:shadow-lg transition-shadow"
                onClick={item.onClick}
              >
                <div className="flex items-center gap-4">
                  <div 
                    className="w-14 h-14 rounded-xl flex items-center justify-center text-2xl"
                    style={{ backgroundColor: `${item.color}20`, color: item.color }}
                  >
                    {item.icon}
                  </div>
                  <div>
                    <Text strong>{item.title}</Text>
                    <Text type="secondary" className="block">{item.description}</Text>
                  </div>
                </div>
              </Card>
            </motion.div>
          </Col>
        ))}
      </Row>

      <Row gutter={[24, 24]}>
        {/* Categories */}
        <Col xs={24} lg={8}>
          <Card title="Browse by Category">
            <List
              dataSource={categories}
              renderItem={(cat) => (
                <List.Item className="cursor-pointer hover:bg-slate-50 dark:hover:bg-slate-800 px-2 rounded-lg">
                  <div className="flex items-center gap-3 w-full">
                    <div 
                      className="w-10 h-10 rounded-lg flex items-center justify-center"
                      style={{ backgroundColor: `${cat.color}20`, color: cat.color }}
                    >
                      {cat.icon}
                    </div>
                    <div className="flex-1">
                      <Text strong>{cat.title}</Text>
                      <Text type="secondary" className="block text-sm">{cat.articles} articles</Text>
                    </div>
                    <ArrowRightOutlined className="text-slate-400" />
                  </div>
                </List.Item>
              )}
            />
          </Card>

          <Card title="Popular Articles" className="mt-6">
            <List
              dataSource={popularArticles}
              renderItem={(article) => (
                <List.Item className="cursor-pointer hover:text-emerald-500">
                  <div>
                    <Text className="hover:text-emerald-500">{article.title}</Text>
                    <Tag className="ml-2" color="default">{article.category}</Tag>
                  </div>
                </List.Item>
              )}
            />
          </Card>
        </Col>

        {/* FAQs */}
        <Col xs={24} lg={16}>
          <Card 
            title={
              <span className="flex items-center gap-2">
                <QuestionCircleOutlined className="text-blue-500" />
                Frequently Asked Questions
              </span>
            }
          >
            <Collapse 
              accordion 
              bordered={false}
              expandIconPosition="end"
              className="bg-transparent"
            >
              {filteredFaqs.map((faq, i) => (
                <Panel
                  key={i}
                  header={<Text strong>{faq.question}</Text>}
                  className="mb-3 bg-slate-50 dark:bg-slate-800 rounded-lg overflow-hidden border-0"
                >
                  <Paragraph className="mb-0 text-slate-600 dark:text-slate-400">
                    {faq.answer}
                  </Paragraph>
                </Panel>
              ))}
            </Collapse>
            
            {filteredFaqs.length === 0 && (
              <div className="text-center py-12">
                <QuestionCircleOutlined className="text-5xl text-slate-300 mb-4" />
                <Title level={4}>No results found</Title>
                <Text type="secondary">Try a different search term</Text>
              </div>
            )}
          </Card>
        </Col>
      </Row>

      {/* Still Need Help */}
      <Card className="bg-gradient-to-r from-blue-500 to-indigo-600 text-white border-0">
        <Row align="middle" justify="space-between">
          <Col>
            <Title level={3} className="text-white mb-2">Still need help?</Title>
            <Text className="text-white/80">Our support team is available 24/7</Text>
          </Col>
          <Col>
            <Button 
              size="large"
              onClick={() => navigate('/support')}
              className="bg-white text-blue-600 border-0 rounded-xl"
            >
              Contact Support
            </Button>
          </Col>
        </Row>
      </Card>
    </div>
  );
};

export default HelpCenterPage;
