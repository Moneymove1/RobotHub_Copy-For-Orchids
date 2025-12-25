/**
 * About Page - Complete Implementation
 */
import React from 'react';
import { Typography, Card, Row, Col, Avatar, Button } from 'antd';
import { RobotOutlined, TeamOutlined, SafetyOutlined, GlobalOutlined, ArrowRightOutlined } from '@ant-design/icons';
import { motion } from 'framer-motion';
import { useNavigate } from 'react-router-dom';

const { Title, Text, Paragraph } = Typography;

const team = [
  { name: 'Alex Chen', role: 'CEO & Founder', bio: '15+ years in algorithmic trading' },
  { name: 'Sarah Miller', role: 'CTO', bio: 'Former quant at major hedge fund' },
  { name: 'David Kim', role: 'Head of Trading', bio: 'Expert in forex and commodities' },
  { name: 'Emily Johnson', role: 'Lead Developer', bio: 'Full-stack & AI specialist' },
];

const values = [
  { icon: <SafetyOutlined />, title: 'Security First', description: 'Bank-level encryption for all your data', color: '#10B981' },
  { icon: <GlobalOutlined />, title: 'Global Access', description: 'Trade from anywhere in the world', color: '#3B82F6' },
  { icon: <TeamOutlined />, title: 'Community', description: 'Join thousands of successful traders', color: '#8B5CF6' },
];

export const AboutPage: React.FC = () => {
  const navigate = useNavigate();

  return (
    <div className="min-h-screen bg-white dark:bg-slate-900">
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

      {/* Hero */}
      <section className="pt-32 pb-20 px-6 bg-gradient-to-b from-slate-50 to-white dark:from-slate-900 dark:to-slate-800">
        <div className="max-w-4xl mx-auto text-center">
          <motion.div
            initial={{ opacity: 0, y: 30 }}
            animate={{ opacity: 1, y: 0 }}
          >
            <Title level={1} className="text-5xl mb-6">About RobotTraderHub</Title>
            <Paragraph className="text-xl text-slate-600 dark:text-slate-400">
              We're on a mission to democratize algorithmic trading, making professional-grade 
              trading tools accessible to everyone.
            </Paragraph>
          </motion.div>
        </div>
      </section>

      {/* Story */}
      <section className="py-20 px-6">
        <div className="max-w-6xl mx-auto">
          <Row gutter={[48, 48]} align="middle">
            <Col xs={24} lg={12}>
              <Title level={2}>Our Story</Title>
              <Paragraph className="text-lg text-slate-600 dark:text-slate-400">
                Founded in 2020, RobotTraderHub was born from a simple observation: professional trading 
                tools were only available to the wealthy. We set out to change that.
              </Paragraph>
              <Paragraph className="text-lg text-slate-600 dark:text-slate-400">
                Today, we serve thousands of traders worldwide, helping them automate their strategies 
                and trade more efficiently. Our AI-powered platform runs 24/7, analyzing markets and 
                executing trades with precision.
              </Paragraph>
            </Col>
            <Col xs={24} lg={12}>
              <Card className="bg-gradient-to-br from-emerald-500 to-teal-600 text-white border-0">
                <Row gutter={[16, 24]} className="text-center">
                  <Col span={12}>
                    <div className="text-4xl font-bold">$12M+</div>
                    <Text className="text-white/80">Trading Volume</Text>
                  </Col>
                  <Col span={12}>
                    <div className="text-4xl font-bold">2,500+</div>
                    <Text className="text-white/80">Active Traders</Text>
                  </Col>
                  <Col span={12}>
                    <div className="text-4xl font-bold">68%</div>
                    <Text className="text-white/80">Avg Win Rate</Text>
                  </Col>
                  <Col span={12}>
                    <div className="text-4xl font-bold">24/7</div>
                    <Text className="text-white/80">Uptime</Text>
                  </Col>
                </Row>
              </Card>
            </Col>
          </Row>
        </div>
      </section>

      {/* Values */}
      <section className="py-20 px-6 bg-slate-50 dark:bg-slate-800">
        <div className="max-w-6xl mx-auto">
          <Title level={2} className="text-center mb-12">Our Values</Title>
          <Row gutter={[32, 32]}>
            {values.map((value, i) => (
              <Col xs={24} md={8} key={i}>
                <motion.div
                  initial={{ opacity: 0, y: 20 }}
                  whileInView={{ opacity: 1, y: 0 }}
                  transition={{ delay: i * 0.1 }}
                >
                  <Card className="text-center h-full">
                    <div 
                      className="w-16 h-16 rounded-2xl flex items-center justify-center mx-auto mb-4 text-2xl"
                      style={{ backgroundColor: `${value.color}20`, color: value.color }}
                    >
                      {value.icon}
                    </div>
                    <Title level={4}>{value.title}</Title>
                    <Text type="secondary">{value.description}</Text>
                  </Card>
                </motion.div>
              </Col>
            ))}
          </Row>
        </div>
      </section>

      {/* Team */}
      <section className="py-20 px-6">
        <div className="max-w-6xl mx-auto">
          <Title level={2} className="text-center mb-12">Our Team</Title>
          <Row gutter={[32, 32]}>
            {team.map((member, i) => (
              <Col xs={24} sm={12} md={6} key={i}>
                <motion.div
                  initial={{ opacity: 0, y: 20 }}
                  whileInView={{ opacity: 1, y: 0 }}
                  transition={{ delay: i * 0.1 }}
                >
                  <Card className="text-center">
                    <Avatar size={80} icon={<TeamOutlined />} className="bg-emerald-500 mb-4" />
                    <Title level={5} className="mb-1">{member.name}</Title>
                    <Text type="secondary" className="block mb-2">{member.role}</Text>
                    <Text className="text-sm">{member.bio}</Text>
                  </Card>
                </motion.div>
              </Col>
            ))}
          </Row>
        </div>
      </section>

      {/* CTA */}
      <section className="py-20 px-6 bg-gradient-to-r from-emerald-500 to-teal-600 text-white text-center">
        <Title level={2} className="text-white mb-6">Join Our Journey</Title>
        <Paragraph className="text-xl text-white/80 mb-8">
          Start trading smarter today with RobotTraderHub.
        </Paragraph>
        <Button 
          size="large" 
          onClick={() => navigate('/register')}
          className="h-14 px-10 text-lg rounded-xl bg-white text-emerald-600 hover:bg-white/90 border-0"
        >
          Get Started Free <ArrowRightOutlined />
        </Button>
      </section>

      {/* Footer */}
      <footer className="py-8 px-6 bg-slate-900 text-center">
        <Text className="text-slate-500">© 2024 RobotTraderHub. All rights reserved.</Text>
      </footer>
    </div>
  );
};

export default AboutPage;
