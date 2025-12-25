/**
 * Pricing Page - Complete Implementation
 * Premium Product pricing with comparison and FAQ
 */
import React, { useState } from 'react';
import { Card, Button, Typography, Tag, Row, Col, Switch, Collapse, List, Badge } from 'antd';
import {
  CheckCircleOutlined, CloseCircleOutlined, RobotOutlined, ThunderboltOutlined,
  CrownOutlined, StarFilled, QuestionCircleOutlined, ArrowRightOutlined,
  CheckOutlined
} from '@ant-design/icons';
import { motion } from 'framer-motion';
import { useNavigate } from 'react-router-dom';

const { Title, Text, Paragraph } = Typography;
const { Panel } = Collapse;

const plans = [
  {
    id: 'signals',
    name: 'Signals Pro',
    icon: <ThunderboltOutlined />,
    description: 'Perfect for manual traders who want quality signals',
    monthlyPrice: 150,
    yearlyPrice: 1440,
    color: '#3B82F6',
    popular: false,
    features: [
      { text: 'Daily trading signals', included: true },
      { text: 'Entry, SL & TP levels', included: true },
      { text: 'Real-time notifications', included: true },
      { text: 'Signal performance tracking', included: true },
      { text: 'Telegram & Email alerts', included: true },
      { text: 'Trading robot', included: false },
      { text: 'Cloud MT5 terminal', included: false },
      { text: 'Copy trading', included: false },
    ],
  },
  {
    id: 'robot',
    name: 'Robot License',
    icon: <RobotOutlined />,
    description: 'Automated trading with our AI-powered robot',
    monthlyPrice: null,
    oneTimePrice: 8000,
    yearlyPrice: null,
    color: '#10B981',
    popular: true,
    features: [
      { text: 'Lifetime license', included: true },
      { text: '24/7 automated trading', included: true },
      { text: 'Cloud execution', included: true },
      { text: 'All pairs included', included: true },
      { text: 'Priority support', included: true },
      { text: 'Free updates', included: true },
      { text: 'Trading signals included', included: true },
      { text: 'Risk management settings', included: true },
    ],
  },
  {
    id: 'vip',
    name: 'VIP Package',
    icon: <CrownOutlined />,
    description: 'Everything included with premium support',
    monthlyPrice: 500,
    yearlyPrice: 4800,
    color: '#F59E0B',
    popular: false,
    features: [
      { text: 'Robot + Signals', included: true },
      { text: 'Copy Trading', included: true },
      { text: 'Personal manager', included: true },
      { text: 'Custom strategies', included: true },
      { text: 'API access', included: true },
      { text: 'Everything included', included: true },
      { text: 'Private Discord channel', included: true },
      { text: '1-on-1 strategy sessions', included: true },
    ],
  },
];

const addons = [
  { name: 'MACD Indicator', price: 50 },
  { name: 'Bollinger Bands', price: 50 },
  { name: 'ATR Indicator', price: 50 },
  { name: 'ADX Indicator', price: 75 },
  { name: 'VWAP Indicator', price: 75 },
  { name: 'Ichimoku Cloud', price: 100 },
  { name: 'Fibonacci Tool', price: 100 },
];

const faqs = [
  {
    question: 'How does the trading robot work?',
    answer: 'Our AI-powered robot runs 24/7 on cloud servers connected to your MT5 account. It analyzes markets using multiple indicators and executes trades automatically based on your configured settings.',
  },
  {
    question: 'Is my trading account safe?',
    answer: 'Absolutely. We use bank-level encryption for all credentials. Your MT5 login details are stored with AES-256 encryption and we never have direct access to your funds.',
  },
  {
    question: 'Can I use the robot with any broker?',
    answer: 'Yes, our robot works with any MT5 broker. You simply connect your existing trading account and we handle the rest.',
  },
  {
    question: 'What is your refund policy?',
    answer: 'We offer a 30-day money-back guarantee on all purchases. If you\'re not satisfied, contact support for a full refund.',
  },
  {
    question: 'Do I need to keep my computer running?',
    answer: 'No! The robot runs on our cloud servers 24/7. You can access and monitor everything from any device with a web browser.',
  },
];

export const PricingPage: React.FC = () => {
  const navigate = useNavigate();
  const [isYearly, setIsYearly] = useState(false);

  const getPrice = (plan: typeof plans[0]) => {
    if (plan.oneTimePrice) return plan.oneTimePrice;
    return isYearly ? plan.yearlyPrice! / 12 : plan.monthlyPrice;
  };

  const getBillingText = (plan: typeof plans[0]) => {
    if (plan.oneTimePrice) return 'one-time payment';
    return isYearly ? 'per month, billed yearly' : 'per month';
  };

  return (
    <div className="min-h-screen bg-slate-900 text-slate-100">
      {/* Navigation */}
      <nav className="fixed top-0 left-0 right-0 z-50 bg-slate-900/80 backdrop-blur-lg border-b border-slate-800">
        <div className="max-w-7xl mx-auto px-6 h-16 flex items-center justify-between">
          <div className="flex items-center gap-2 cursor-pointer" onClick={() => navigate('/')}>
            <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-emerald-400 to-emerald-600 flex items-center justify-center shadow-lg shadow-emerald-500/20">
              <RobotOutlined className="text-white text-xl" />
            </div>
            <span className="text-xl font-bold text-white tracking-tight">RobotTraderHub</span>
          </div>

          <div className="flex items-center gap-3">
            <Button type="text" onClick={() => navigate('/login')} className="text-slate-300 hover:text-white">Sign In</Button>
            <Button type="primary" onClick={() => navigate('/register')} className="btn-primary-glow !bg-emerald-500 !border-emerald-500 !rounded-lg">
              Get Started
            </Button>
          </div>
        </div>
      </nav>

      {/* Header */}
      <section className="pt-32 pb-16 px-6 text-center relative overflow-hidden">
        {/* Background Gradients */}
        <div className="absolute top-0 left-1/2 -translate-x-1/2 w-[1000px] h-[500px] bg-emerald-500/10 rounded-full blur-[120px] -z-10" />

        <motion.div
          initial={{ opacity: 0, y: 30 }}
          animate={{ opacity: 1, y: 0 }}
        >
          <Text className="text-emerald-400 font-bold tracking-widest text-xs uppercase mb-4 block">Transparent Pricing</Text>
          <Title level={1} className="!text-white text-5xl md:text-6xl mb-6">
            Unlock Your Potential
          </Title>
          <Paragraph className="text-xl text-slate-400 max-w-2xl mx-auto mb-10">
            Choose the plan that fits your trading style. All plans include our core features.
          </Paragraph>

          {/* Billing Toggle */}
          <div className="inline-flex items-center gap-4 bg-slate-800/50 p-2 rounded-full border border-slate-700/50 backdrop-blur-sm">
            <span className={`text-sm px-3 ${!isYearly ? 'text-white font-medium' : 'text-slate-400'}`}>Monthly</span>
            <Switch
              checked={isYearly}
              onChange={setIsYearly}
              className="!bg-slate-600"
            />
            <span className={`text-sm px-3 flex items-center gap-2 ${isYearly ? 'text-white font-medium' : 'text-slate-400'}`}>
              Yearly <Tag color="#10b981" className="!m-0 !bg-emerald-500 !text-white !border-0 text-[10px] font-bold px-1.5 h-5 leading-5 rounded">SAVE 20%</Tag>
            </span>
          </div>
        </motion.div>
      </section>

      {/* Pricing Cards */}
      <section className="pb-24 px-6 relative z-10">
        <div className="max-w-7xl mx-auto">
          <Row gutter={[24, 24]} justify="center" className="items-stretch">
            {plans.map((plan, index) => (
              <Col xs={24} md={8} key={plan.id}>
                <motion.div
                  initial={{ opacity: 0, y: 30 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: index * 0.1 }}
                  className="h-full"
                >
                  <div
                    className={`h-full relative p-8 rounded-3xl transition-all duration-300 flex flex-col ${plan.popular
                        ? 'bg-slate-800/80 border-2 border-emerald-500 shadow-[0_0_30px_rgba(16,185,129,0.15)] transform md:-translate-y-4'
                        : 'bg-slate-800/40 border border-slate-700 hover:bg-slate-800/60 hover:border-slate-600'
                      }`}
                  >
                    {plan.popular && (
                      <div className="absolute -top-4 left-1/2 transform -translate-x-1/2">
                        <span className="bg-emerald-500 text-white px-4 py-1.5 rounded-full text-xs font-bold uppercase tracking-wide shadow-lg flex items-center gap-1">
                          MOST POPULAR
                        </span>
                      </div>
                    )}

                    <div className="text-center mb-8">
                      <div
                        className="w-16 h-16 rounded-2xl flex items-center justify-center mx-auto mb-6 text-3xl shadow-lg"
                        style={{ backgroundColor: `${plan.color}15`, color: plan.popular ? '#10b981' : plan.color, boxShadow: `0 10px 30px -10px ${plan.color}30` }}
                      >
                        {plan.icon}
                      </div>
                      <Title level={3} className="!text-white mb-2 text-2xl">{plan.name}</Title>
                      <Text className="text-slate-400 block h-10">{plan.description}</Text>
                    </div>

                    <div className="text-center mb-8 pb-8 border-b border-slate-700/50">
                      <div className="flex items-baseline justify-center gap-1">
                        <span className="text-sm font-medium text-slate-400 align-top mt-2">$</span>
                        <span className="text-5xl font-bold text-white">{getPrice(plan)?.toLocaleString()}</span>
                        {!plan.oneTimePrice && <span className="text-slate-500 self-end mb-2">/mo</span>}
                      </div>
                      <Text className="text-slate-500 text-sm mt-2 block">{getBillingText(plan)}</Text>
                    </div>

                    <ul className="space-y-4 mb-8 flex-1">
                      {plan.features.map((feature, i) => (
                        <li key={i} className="flex items-start gap-3 text-sm">
                          {feature.included ? (
                            <CheckOutlined className="text-emerald-500 mt-1 shrink-0" />
                          ) : (
                            <CloseCircleOutlined className="text-slate-600 mt-1 shrink-0" />
                          )}
                          <span className={feature.included ? 'text-slate-300' : 'text-slate-600'}>{feature.text}</span>
                        </li>
                      ))}
                    </ul>

                    <Button
                      block
                      size="large"
                      className={`h-12 rounded-xl text-base font-medium transition-all duration-300 ${plan.popular
                          ? '!bg-emerald-500 !border-emerald-500 !text-white hover:!bg-emerald-400 btn-primary-glow'
                          : '!bg-slate-700 !border-slate-600 !text-white hover:!bg-slate-600'
                        }`}
                      onClick={() => navigate(`/checkout?plan=${plan.id}`)}
                    >
                      {plan.id === 'robot' ? 'Get Started' : 'Get Started'}
                    </Button>
                  </div>
                </motion.div>
              </Col>
            ))}
          </Row>
        </div>
      </section>

      {/* Add-ons Section */}
      <section className="py-24 px-6 bg-slate-900 border-t border-slate-800">
        <div className="max-w-4xl mx-auto">
          <div className="text-center mb-12">
            <Title level={2} className="!text-white">Premium Indicators</Title>
            <Paragraph className="text-lg text-slate-400">
              Enhance your trading arsenal with our professional grade indicators
            </Paragraph>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-4">
            {addons.map((addon, i) => (
              <div key={i} className="flex items-center justify-between p-4 bg-slate-800/50 border border-slate-700/50 rounded-xl hover:bg-slate-800 transition-colors">
                <div className="flex items-center gap-3">
                  <ThunderboltOutlined className="text-blue-500" />
                  <Text className="text-slate-200 font-medium">{addon.name}</Text>
                </div>
                <Tag className="!bg-slate-700 !border-slate-600 !text-slate-300 m-0">${addon.price}</Tag>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* FAQ Section */}
      <section className="py-24 px-6 relative overflow-hidden">
        <div className="absolute bottom-0 right-0 w-[600px] h-[600px] bg-blue-500/10 rounded-full blur-[120px] -z-10" />

        <div className="max-w-3xl mx-auto">
          <div className="text-center mb-12">
            <Title level={2} className="!text-white">Frequently Asked Questions</Title>
          </div>

          <Collapse
            accordion
            bordered={false}
            className="bg-transparent"
            expandIconPosition="end"
          >
            {faqs.map((faq, i) => (
              <Panel
                key={i}
                header={<Text className="text-lg font-medium text-slate-200">{faq.question}</Text>}
                className="mb-4 bg-slate-800/50 border border-slate-700/50 rounded-xl overflow-hidden backdrop-blur-sm"
              >
                <Paragraph className="text-slate-400 mb-0 text-base leading-relaxed">
                  {faq.answer}
                </Paragraph>
              </Panel>
            ))}
          </Collapse>
        </div>
      </section>

      {/* CTA Section */}
      <section className="py-24 px-6">
        <div className="max-w-4xl mx-auto text-center bg-gradient-to-br from-emerald-900/50 to-slate-900 border border-emerald-500/20 p-12 rounded-3xl relative overflow-hidden">
          <div className="absolute inset-0 bg-emerald-500/5 opacity-0 hover:opacity-100 transition-opacity duration-500"></div>
          <Title level={2} className="!text-white mb-6">Ready to Automate Your Success?</Title>
          <Paragraph className="text-xl text-slate-400 mb-8 max-w-2xl mx-auto">
            Join the elite community of algorithmic traders and take the emotion out of your trading.
          </Paragraph>
          <Button
            size="large"
            onClick={() => navigate('/register')}
            className="h-14 px-10 text-lg rounded-xl !bg-emerald-500 !border-emerald-500 !text-white hover:!bg-emerald-400 hover:!border-emerald-400 shadow-lg shadow-emerald-500/20 transition-all transform hover:scale-105"
          >
            Get Started Now
          </Button>
        </div>
      </section>

      {/* Footer */}
      <footer className="py-8 px-6 bg-slate-900 border-t border-slate-800 text-center">
        <Text className="text-slate-500">
          © 2024 RobotTraderHub. Institutional Grade Trading Technology.
        </Text>
      </footer>
    </div>
  );
};

export default PricingPage;
