/**
 * Landing Page
 * Main public landing page with premium modern design
 */
import React from 'react';
import { Button, Row, Col, Typography, Space, Badge } from 'antd';
import { useNavigate } from 'react-router-dom';
import {
  RobotOutlined,
  LineChartOutlined,
  CloudServerOutlined,
  SafetyCertificateOutlined,
  ThunderboltOutlined,
  ArrowRightOutlined,
  CheckCircleOutlined,
  GlobalOutlined,
  RocketOutlined,
} from '@ant-design/icons';
import { motion } from 'framer-motion';

const { Title, Text, Paragraph } = Typography;

const LandingPage: React.FC = () => {
  const navigate = useNavigate();

  const features = [
    {
      icon: <RobotOutlined className="text-4xl text-emerald-400" />,
      title: 'AI Trading Robot',
      description: 'Automated 24/7 trading powered by advanced machine learning algorithms that adapt to market conditions.',
    },
    {
      icon: <LineChartOutlined className="text-4xl text-blue-400" />,
      title: 'Pro Signals',
      description: 'High-accuracy real-time trading signals curated by expert analysts and AI validation.',
    },
    {
      icon: <CloudServerOutlined className="text-4xl text-purple-400" />,
      title: 'Cloud Execution',
      description: 'Zero latency execution on our secure enterprise-grade cloud infrastructure. No VPS needed.',
    },
    {
      icon: <SafetyCertificateOutlined className="text-4xl text-orange-400" />,
      title: 'Risk Guard™',
      description: 'Review every trade with our built-in protection system featuring dynamic stop-loss and drawdown limits.',
    },
  ];

  const pricing = [
    {
      name: 'Signals Pro',
      price: 150,
      period: 'month',
      features: ['Real-time alerts', 'Multi-pair coverage', 'Entry & Exit levels', 'Risk guidance', 'Telegram notifications'],
      popular: false,
      glowColor: 'blue',
    },
    {
      name: 'Robot License',
      price: 8000,
      period: 'lifetime',
      features: ['Lifetime license', '24/7 automated trading', 'Cloud execution', 'All pairs included', 'Priority support', 'Free updates'],
      popular: true,
      glowColor: 'emerald',
    },
    {
      name: 'VIP Package',
      price: 500,
      period: 'month',
      features: ['Robot + Signals', 'Copy Trading', 'Personal manager', 'Custom strategies', 'API access', 'Everything included'],
      popular: false,
      glowColor: 'purple',
    },
  ];

  return (
    <div className="min-h-screen bg-slate-900 overflow-hidden relative selection:bg-emerald-500/30">
      {/* Background Ambience */}
      <div className="fixed inset-0 pointer-events-none">
        <div className="absolute top-[-20%] left-[-10%] w-[600px] h-[600px] rounded-full bg-emerald-500/10 blur-[120px] animate-pulse-soft" />
        <div className="absolute bottom-[-20%] right-[-10%] w-[600px] h-[600px] rounded-full bg-blue-500/10 blur-[120px] animate-pulse-soft" style={{ animationDelay: '1.5s' }} />
      </div>

      {/* Header */}
      <header className="relative z-50 backdrop-blur-md border-b border-white/5 bg-slate-900/50 sticky top-0">
        <div className="container mx-auto px-4 py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3 cursor-pointer" onClick={() => navigate('/')}>
              <div className="w-10 h-10 bg-gradient-to-br from-emerald-500 to-cyan-500 rounded-xl flex items-center justify-center shadow-lg shadow-emerald-500/20">
                <RobotOutlined className="text-2xl text-white" />
              </div>
              <span className="text-xl font-bold text-white tracking-tight">RobotTraderHub</span>
            </div>
            <Space size="large" className="hidden md:flex">
              <Button type="text" className="text-slate-300 hover:text-white" onClick={() => navigate('/login')}>
                Sign In
              </Button>
              <Button
                type="primary"
                onClick={() => navigate('/register')}
                className="btn-primary-glow !border-none !h-10 px-6 font-medium"
              >
                Get Started
              </Button>
            </Space>
          </div>
        </div>
      </header>

      {/* Hero */}
      <section className="relative pt-32 pb-20 container mx-auto px-4 text-center z-10">
        <div className="inline-flex items-center gap-2 px-4 py-2 rounded-full bg-slate-800/50 border border-emerald-500/20 mb-8 animate-float">
          <Badge status="processing" color="#10b981" />
          <span className="text-emerald-400 font-medium text-sm">Now Live: Version 2.0 AI Algorithm</span>
        </div>

        <Title className="!text-white !text-6xl md:!text-7xl !mb-8 tracking-tight font-extrabold leading-tight">
          Trade Smarter with <br />
          <span className="text-gradient">AI-Powered Automation</span>
        </Title>

        <Paragraph className="text-slate-400 text-xl max-w-2xl mx-auto mb-10 leading-relaxed">
          Maximize your trading potential with our institutional-grade algorithmic trading robot.
          Run 24/7 on our secure cloud infrastructure with zero latency.
        </Paragraph>

        <Space size="large" className="flex-col sm:flex-row justify-center items-center gap-4">
          <Button
            type="primary"
            size="large"
            icon={<ArrowRightOutlined />}
            onClick={() => navigate('/register')}
            className="!h-14 !px-10 !text-lg !rounded-full btn-primary-glow !border-none"
          >
            Start Trading Now
          </Button>
          <Button
            size="large"
            icon={<GlobalOutlined />}
            onClick={() => navigate('/leaderboard')}
            className="!h-14 !px-10 !text-lg !rounded-full !bg-slate-800/50 !border-slate-700 !text-white hover:!border-emerald-500/50 hover:!text-emerald-400 transition-all backdrop-blur-sm"
          >
            View Live Results
          </Button>
        </Space>

        {/* Hero Stats */}
        <div className="mt-24 grid grid-cols-2 md:grid-cols-4 gap-8 max-w-5xl mx-auto">
          {[
            { value: '$2.5M+', label: 'Monthly Volume', icon: <RocketOutlined /> },
            { value: '1,200+', label: 'Active Traders', icon: <GlobalOutlined /> },
            { value: '72%', label: 'Win Rate', icon: <LineChartOutlined /> },
            { value: '99.9%', label: 'Uptime', icon: <CloudServerOutlined /> },
          ].map((stat, i) => (
            <div key={i} className="glass-card p-6 rounded-2xl text-center glass-card-hover group">
              <div className="text-emerald-500/50 text-2xl mb-3 group-hover:scale-110 transition-transform duration-300">
                {stat.icon}
              </div>
              <div className="text-3xl font-bold text-white mb-1 group-hover:text-emerald-400 transition-colors">
                {stat.value}
              </div>
              <div className="text-slate-400 text-sm uppercase tracking-wider font-medium">
                {stat.label}
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* Features Grid */}
      <section className="py-24 relative z-10">
        <div className="container mx-auto px-4">
          <div className="text-center max-w-3xl mx-auto mb-16">
            <span className="text-emerald-400 font-semibold tracking-wider text-sm uppercase mb-3 block">Why Choose Us</span>
            <Title level={2} className="!text-white !text-4xl md:!text-5xl !mb-4">
              Institutional Grade Technology
            </Title>
            <Paragraph className="text-slate-400 text-lg">
              We've democratized access to the same tools used by hedge funds and professional trading floors.
            </Paragraph>
          </div>

          <Row gutter={[32, 32]}>
            {features.map((feature, i) => (
              <Col xs={24} md={12} lg={6} key={i}>
                <div className="glass-card p-8 rounded-3xl h-full glass-card-hover group relative overflow-hidden">
                  <div className="absolute top-0 right-0 p-8 opacity-5 group-hover:scale-125 transition-transform duration-500">
                    {feature.icon}
                  </div>
                  <div className="w-14 h-14 rounded-2xl bg-slate-800 border border-slate-700 flex items-center justify-center mb-6 group-hover:border-emerald-500/50 transition-colors">
                    {feature.icon}
                  </div>
                  <Title level={4} className="!text-white !mb-3 group-hover:text-emerald-400 transition-colors">
                    {feature.title}
                  </Title>
                  <Text className="text-slate-400 leading-relaxed block">
                    {feature.description}
                  </Text>
                </div>
              </Col>
            ))}
          </Row>
        </div>
      </section>

      {/* Pricing Section */}
      <section className="py-24 relative z-10 bg-slate-900/50">
        <div className="container mx-auto px-4">
          <div className="text-center max-w-3xl mx-auto mb-16">
            <span className="text-emerald-400 font-semibold tracking-wider text-sm uppercase mb-3 block">Transparent Pricing</span>
            <Title level={2} className="!text-white !text-4xl md:!text-5xl !mb-4">
              Unlock Your Potential
            </Title>
          </div>

          <Row gutter={[32, 32]} justify="center">
            {pricing.map((plan, i) => (
              <Col xs={24} md={12} lg={8} key={i}>
                <div
                  className={`relative p-8 rounded-3xl h-full transition-all duration-300 ${plan.popular
                    ? 'bg-gradient-to-b from-slate-800 to-slate-900 border border-emerald-500 shadow-2xl shadow-emerald-900/20 transform scale-105 z-10'
                    : 'glass-card hover:border-slate-600'
                    }`}
                >
                  {plan.popular && (
                    <div className="absolute top-0 left-1/2 -translate-x-1/2 -translate-y-1/2 bg-gradient-to-r from-emerald-500 to-emerald-400 text-white px-6 py-1.5 rounded-full text-sm font-bold shadow-lg shadow-emerald-500/30 tracking-wide uppercase">
                      Most Popular
                    </div>
                  )}

                  <div className="text-center mb-8 pt-4">
                    <Title level={3} className="!text-white !mb-2">{plan.name}</Title>
                    <div className="flex items-baseline justify-center gap-1">
                      <span className="text-sm text-slate-400">$</span>
                      <span className={`text-5xl font-bold bg-clip-text text-transparent bg-gradient-to-r ${plan.popular ? 'from-white to-emerald-200' : 'from-white to-slate-300'}`}>
                        {plan.price}
                      </span>
                      <span className="text-slate-500 font-medium">/{plan.period}</span>
                    </div>
                  </div>

                  <div className="space-y-4 mb-8">
                    {plan.features.map((feature, j) => (
                      <div key={j} className="flex items-start gap-3">
                        <CheckCircleOutlined className={`${plan.popular ? 'text-emerald-400' : 'text-slate-500'} mt-1`} />
                        <span className="text-slate-300">{feature}</span>
                      </div>
                    ))}
                  </div>

                  <Button
                    type={plan.popular ? 'primary' : 'default'}
                    block
                    size="large"
                    onClick={() => navigate(`/checkout?product=${plan.name.toLowerCase().replace(' ', '_')}`)}
                    className={plan.popular
                      ? 'btn-primary-glow !border-none !h-12 !rounded-xl !text-base font-semibold'
                      : '!bg-slate-800 !border-slate-700 !text-white hover:!border-emerald-500 !h-12 !rounded-xl'
                    }
                  >
                    Get Started
                  </Button>
                </div>
              </Col>
            ))}
          </Row>
        </div>
      </section>

      {/* CTA Section */}
      <section className="py-24 relative z-10 container mx-auto px-4">
        <div className="relative rounded-[2.5rem] overflow-hidden p-12 md:p-20 text-center border border-white/10 group">
          {/* Background Gradient */}
          <div className="absolute inset-0 bg-gradient-to-r from-emerald-900/40 to-blue-900/40 backdrop-blur-3xl transition-all duration-500 group-hover:scale-105" />

          <div className="relative z-10 max-w-3xl mx-auto">
            <h2 className="text-4xl md:text-5xl font-bold text-white mb-6">
              Ready to automate your wealth?
            </h2>
            <p className="text-xl text-slate-300 mb-10">
              Join the new generation of traders using AI to outperform the market.
            </p>
            <Button
              type="primary"
              size="large"
              icon={<ThunderboltOutlined />}
              onClick={() => navigate('/register')}
              className="!h-16 !px-12 !text-xl !rounded-full btn-primary-glow !border-none"
            >
              Start Trading Free
            </Button>
          </div>
        </div>
      </section>

      {/* Modern Footer */}
      <footer className="border-t border-white/5 bg-slate-900/80 backdrop-blur-xl py-16 relative z-10">
        <div className="container mx-auto px-4">
          <Row gutter={[64, 48]}>
            <Col xs={24} md={8}>
              <div className="flex items-center gap-2 mb-6 cursor-pointer" onClick={() => navigate('/')}>
                <div className="w-8 h-8 bg-emerald-500/20 rounded-lg flex items-center justify-center">
                  <RobotOutlined className="text-lg text-emerald-400" />
                </div>
                <span className="text-lg font-bold text-white">RobotTraderHub</span>
              </div>
              <p className="text-slate-400 leading-relaxed mb-6">
                Pioneering the future of retail trading with institutional-grade AI technology and secure cloud infrastructure.
              </p>
              <Space>
                <div className="w-10 h-10 rounded-full bg-slate-800 flex items-center justify-center text-slate-400 hover:bg-emerald-500 hover:text-white transition-all cursor-pointer">
                  <span className="font-bold">X</span>
                </div>
                <div className="w-10 h-10 rounded-full bg-slate-800 flex items-center justify-center text-slate-400 hover:bg-blue-600 hover:text-white transition-all cursor-pointer">
                  <span className="font-bold">in</span>
                </div>
              </Space>
            </Col>

            <Col xs={12} md={5}>
              <h4 className="text-white font-semibold mb-6">Platform</h4>
              <ul className="space-y-4 text-slate-400">
                <li className="hover:text-emerald-400 transition-colors cursor-pointer" onClick={() => navigate('/pricing')}>Pricing</li>
                <li className="hover:text-emerald-400 transition-colors cursor-pointer" onClick={() => navigate('/signals')}>Signals</li>
                <li className="hover:text-emerald-400 transition-colors cursor-pointer" onClick={() => navigate('/leaderboard')}>Live Results</li>
              </ul>
            </Col>

            <Col xs={12} md={5}>
              <h4 className="text-white font-semibold mb-6">Success</h4>
              <ul className="space-y-4 text-slate-400">
                <li className="hover:text-emerald-400 transition-colors cursor-pointer" onClick={() => navigate('/help')}>Help Center</li>
                <li className="hover:text-emerald-400 transition-colors cursor-pointer" onClick={() => navigate('/guides')}>Trading Guides</li>
                <li className="hover:text-emerald-400 transition-colors cursor-pointer" onClick={() => navigate('/faq')}>FAQ</li>
              </ul>
            </Col>

            <Col xs={12} md={6}>
              <h4 className="text-white font-semibold mb-6">Legal</h4>
              <ul className="space-y-4 text-slate-400 block">
                <li className="hover:text-emerald-400 transition-colors cursor-pointer" onClick={() => navigate('/terms')}>Terms of Service</li>
                <li className="hover:text-emerald-400 transition-colors cursor-pointer" onClick={() => navigate('/privacy')}>Privacy Policy</li>
                <li className="hover:text-emerald-400 transition-colors cursor-pointer" onClick={() => navigate('/risk')}>Risk Disclosure</li>
              </ul>
            </Col>
          </Row>

          <div className="border-t border-white/5 mt-16 pt-8 text-center text-slate-500 text-sm">
            <p>&copy; {new Date().getFullYear()} RobotTraderHub. All rights reserved.</p>
          </div>
        </div>
      </footer>
    </div>
  );
};

export default LandingPage;
