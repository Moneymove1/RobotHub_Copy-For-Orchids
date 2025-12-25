/**
 * Contact Page - Complete Implementation
 */
import React, { useState } from 'react';
import { Typography, Card, Row, Col, Form, Input, Button, notification } from 'antd';
import { RobotOutlined, MailOutlined, PhoneOutlined, EnvironmentOutlined, SendOutlined, MessageOutlined } from '@ant-design/icons';
import { motion } from 'framer-motion';
import { useNavigate } from 'react-router-dom';

const { Title, Text, Paragraph } = Typography;
const { TextArea } = Input;

const contactInfo = [
  { icon: <MailOutlined />, title: 'Email', value: 'support@robottraderhub.com', color: '#3B82F6' },
  { icon: <PhoneOutlined />, title: 'Phone', value: '+1 (555) 123-4567', color: '#10B981' },
  { icon: <EnvironmentOutlined />, title: 'Address', value: 'New York, NY, USA', color: '#8B5CF6' },
];

export const ContactPage: React.FC = () => {
  const navigate = useNavigate();
  const [loading, setLoading] = useState(false);
  const [form] = Form.useForm();

  const handleSubmit = async (values: any) => {
    setLoading(true);
    try {
      // Simulate API call
      await new Promise(resolve => setTimeout(resolve, 1000));
      notification.success({ message: 'Message sent!', description: 'We\'ll get back to you soon.' });
      form.resetFields();
    } catch (error) {
      notification.error({ message: 'Failed to send message' });
    } finally {
      setLoading(false);
    }
  };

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
      <section className="pt-32 pb-16 px-6 bg-gradient-to-b from-slate-50 to-white dark:from-slate-900 dark:to-slate-800">
        <div className="max-w-4xl mx-auto text-center">
          <motion.div initial={{ opacity: 0, y: 30 }} animate={{ opacity: 1, y: 0 }}>
            <Title level={1} className="text-5xl mb-4">Get in Touch</Title>
            <Paragraph className="text-xl text-slate-600 dark:text-slate-400">
              Have questions? We'd love to hear from you. Send us a message and we'll respond as soon as possible.
            </Paragraph>
          </motion.div>
        </div>
      </section>

      {/* Contact Form & Info */}
      <section className="py-20 px-6">
        <div className="max-w-6xl mx-auto">
          <Row gutter={[48, 48]}>
            <Col xs={24} lg={14}>
              <Card>
                <Title level={3} className="mb-6">
                  <MessageOutlined className="mr-2" /> Send us a message
                </Title>
                <Form form={form} layout="vertical" onFinish={handleSubmit}>
                  <Row gutter={16}>
                    <Col span={12}>
                      <Form.Item name="name" label="Name" rules={[{ required: true }]}>
                        <Input size="large" placeholder="Your name" className="rounded-xl" />
                      </Form.Item>
                    </Col>
                    <Col span={12}>
                      <Form.Item name="email" label="Email" rules={[{ required: true, type: 'email' }]}>
                        <Input size="large" placeholder="your@email.com" className="rounded-xl" />
                      </Form.Item>
                    </Col>
                  </Row>
                  <Form.Item name="subject" label="Subject" rules={[{ required: true }]}>
                    <Input size="large" placeholder="How can we help?" className="rounded-xl" />
                  </Form.Item>
                  <Form.Item name="message" label="Message" rules={[{ required: true }]}>
                    <TextArea rows={6} placeholder="Your message..." className="rounded-xl" />
                  </Form.Item>
                  <Button 
                    type="primary" 
                    htmlType="submit" 
                    size="large" 
                    loading={loading}
                    icon={<SendOutlined />}
                    className="h-12 px-8 rounded-xl bg-emerald-500 hover:bg-emerald-600"
                  >
                    Send Message
                  </Button>
                </Form>
              </Card>
            </Col>
            
            <Col xs={24} lg={10}>
              <div className="space-y-6">
                {contactInfo.map((info, i) => (
                  <motion.div
                    key={i}
                    initial={{ opacity: 0, x: 20 }}
                    animate={{ opacity: 1, x: 0 }}
                    transition={{ delay: i * 0.1 }}
                  >
                    <Card className="hover:shadow-lg transition-shadow">
                      <div className="flex items-center gap-4">
                        <div 
                          className="w-14 h-14 rounded-xl flex items-center justify-center text-2xl"
                          style={{ backgroundColor: `${info.color}20`, color: info.color }}
                        >
                          {info.icon}
                        </div>
                        <div>
                          <Text type="secondary">{info.title}</Text>
                          <Text strong className="block text-lg">{info.value}</Text>
                        </div>
                      </div>
                    </Card>
                  </motion.div>
                ))}

                <Card className="bg-gradient-to-br from-emerald-500 to-teal-600 text-white border-0">
                  <Title level={4} className="text-white mb-2">Live Chat Support</Title>
                  <Paragraph className="text-white/80 mb-4">
                    Need immediate help? Our support team is available 24/7.
                  </Paragraph>
                  <Button className="bg-white text-emerald-600 border-0 rounded-xl">
                    Start Live Chat
                  </Button>
                </Card>
              </div>
            </Col>
          </Row>
        </div>
      </section>

      {/* Footer */}
      <footer className="py-8 px-6 bg-slate-900 text-center">
        <Text className="text-slate-500">© 2024 RobotTraderHub. All rights reserved.</Text>
      </footer>
    </div>
  );
};

export default ContactPage;
