/**
 * Support Page
 * User support tickets and help
 */
import React, { useState, useEffect } from 'react';
import { Card, Row, Col, Typography, Button, Input, Form, Select, Table, Tag, Modal, message, Collapse, Empty } from 'antd';
import {
  CustomerServiceOutlined,
  PlusOutlined,
  MessageOutlined,
  QuestionCircleOutlined,
  ClockCircleOutlined,
  CheckCircleOutlined,
  SendOutlined,
} from '@ant-design/icons';
import { apiService } from '../../services/api';
import { useAuth } from '../../hooks/useAuth';

const { Title, Text, Paragraph } = Typography;
const { TextArea } = Input;
const { Option } = Select;
const { Panel } = Collapse;

interface Ticket {
  id: string;
  subject: string;
  status: string;
  priority: string;
  createdAt: string;
  lastUpdated: string;
}

interface TicketMessage {
  id: string;
  content: string;
  isAdmin: boolean;
  createdAt: string;
}

interface FAQ {
  id: string;
  question: string;
  answer: string;
  category: string;
}

const SupportPage: React.FC = () => {
  useAuth(); // Ensure user is authenticated
  const [tickets, setTickets] = useState<Ticket[]>([]);
  const [faqs, setFaqs] = useState<FAQ[]>([]);
  const [selectedTicket, setSelectedTicket] = useState<Ticket | null>(null);
  const [messages, setMessages] = useState<TicketMessage[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [isNewTicketModalOpen, setIsNewTicketModalOpen] = useState(false);
  const [isTicketModalOpen, setIsTicketModalOpen] = useState(false);
  const [replyText, setReplyText] = useState('');
  const [form] = Form.useForm();

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    try {
      setIsLoading(true);
      const [ticketsRes, faqsRes] = await Promise.all([
        apiService.get('/support/tickets'),
        apiService.get('/support/faqs'),
      ]);
      setTickets(ticketsRes.data);
      setFaqs(faqsRes.data);
    } catch (error) {
      console.error('Failed to fetch support data:', error);
      // Mock data
      setTickets([
        { id: '1', subject: 'Robot configuration help', status: 'open', priority: 'medium', createdAt: new Date().toISOString(), lastUpdated: new Date().toISOString() },
        { id: '2', subject: 'Payment question', status: 'closed', priority: 'low', createdAt: new Date(Date.now() - 86400000).toISOString(), lastUpdated: new Date().toISOString() },
      ]);
      setFaqs([
        { id: '1', question: 'How do I connect my MT5 account?', answer: 'Go to Settings → Trading Accounts, click "Add Account", enter your broker server, login, and password. The connection will be verified automatically.', category: 'trading' },
        { id: '2', question: 'How do I activate the robot?', answer: 'Once you have the Robot License, go to Robot Hub, select your trading account, configure the settings, and click "Start Robot".', category: 'robot' },
        { id: '3', question: 'How do I cancel my subscription?', answer: 'Go to Settings → Billing → Subscriptions, find the subscription you want to cancel, and click "Cancel Subscription".', category: 'billing' },
      ]);
    } finally {
      setIsLoading(false);
    }
  };

  const handleCreateTicket = async (values: any) => {
    try {
      await apiService.post('/support/tickets', values);
      message.success('Ticket created successfully');
      setIsNewTicketModalOpen(false);
      form.resetFields();
      fetchData();
    } catch (error: any) {
      message.error(error.response?.data?.message || 'Failed to create ticket');
    }
  };

  const handleOpenTicket = async (ticket: Ticket) => {
    setSelectedTicket(ticket);
    try {
      const response = await apiService.get(`/support/tickets/${ticket.id}/messages`);
      setMessages(response.data);
    } catch (error) {
      // Mock messages
      setMessages([
        { id: '1', content: 'I need help with robot configuration', isAdmin: false, createdAt: new Date(Date.now() - 7200000).toISOString() },
        { id: '2', content: 'Hi! I\'d be happy to help. What specific settings are you having trouble with?', isAdmin: true, createdAt: new Date(Date.now() - 3600000).toISOString() },
      ]);
    }
    setIsTicketModalOpen(true);
  };

  const handleReply = async () => {
    if (!replyText.trim() || !selectedTicket) return;
    
    try {
      await apiService.post(`/support/tickets/${selectedTicket.id}/messages`, { content: replyText });
      setMessages([...messages, { id: Date.now().toString(), content: replyText, isAdmin: false, createdAt: new Date().toISOString() }]);
      setReplyText('');
      message.success('Message sent');
    } catch (error: any) {
      message.error(error.response?.data?.message || 'Failed to send message');
    }
  };

  const columns = [
    {
      title: 'Subject',
      dataIndex: 'subject',
      key: 'subject',
      render: (text: string) => <Text className="text-white">{text}</Text>,
    },
    {
      title: 'Status',
      dataIndex: 'status',
      key: 'status',
      render: (status: string) => (
        <Tag color={status === 'open' ? 'green' : status === 'pending' ? 'orange' : 'default'} icon={status === 'open' ? <ClockCircleOutlined /> : <CheckCircleOutlined />}>
          {status.toUpperCase()}
        </Tag>
      ),
    },
    {
      title: 'Priority',
      dataIndex: 'priority',
      key: 'priority',
      render: (priority: string) => (
        <Tag color={priority === 'high' ? 'red' : priority === 'medium' ? 'orange' : 'blue'}>
          {priority.toUpperCase()}
        </Tag>
      ),
    },
    {
      title: 'Created',
      dataIndex: 'createdAt',
      key: 'createdAt',
      render: (date: string) => new Date(date).toLocaleDateString(),
    },
    {
      title: 'Action',
      key: 'action',
      render: (record: Ticket) => (
        <Button type="text" icon={<MessageOutlined />} onClick={() => handleOpenTicket(record)}>
          View
        </Button>
      ),
    },
  ];

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <Title level={2} className="!text-white !mb-1">
            <CustomerServiceOutlined className="mr-3" />
            Support
          </Title>
          <Text className="text-slate-400">
            Get help and manage your support tickets
          </Text>
        </div>
        <Button type="primary" icon={<PlusOutlined />} onClick={() => setIsNewTicketModalOpen(true)} className="!bg-emerald-500 !border-emerald-500">
          New Ticket
        </Button>
      </div>

      <Row gutter={[24, 24]}>
        {/* My Tickets */}
        <Col xs={24} lg={14}>
          <Card className="bg-slate-800 border-slate-700" title={<Text className="text-white">My Tickets</Text>}>
            <Table
              columns={columns}
              dataSource={tickets}
              rowKey="id"
              loading={isLoading}
              pagination={{ pageSize: 5 }}
              className="custom-table"
              locale={{ emptyText: <Empty description="No tickets yet" /> }}
            />
          </Card>
        </Col>

        {/* FAQ */}
        <Col xs={24} lg={10}>
          <Card className="bg-slate-800 border-slate-700" title={<Text className="text-white"><QuestionCircleOutlined className="mr-2" />Frequently Asked Questions</Text>}>
            <Collapse className="bg-slate-800 border-slate-700" ghost>
              {faqs.map((faq) => (
                <Panel
                  header={<Text className="text-white">{faq.question}</Text>}
                  key={faq.id}
                  className="border-slate-700"
                >
                  <Paragraph className="text-slate-300 !mb-0">
                    {faq.answer}
                  </Paragraph>
                </Panel>
              ))}
            </Collapse>
          </Card>
        </Col>
      </Row>

      {/* New Ticket Modal */}
      <Modal
        title="Create New Ticket"
        open={isNewTicketModalOpen}
        onCancel={() => setIsNewTicketModalOpen(false)}
        footer={null}
      >
        <Form form={form} layout="vertical" onFinish={handleCreateTicket}>
          <Form.Item name="subject" label="Subject" rules={[{ required: true }]}>
            <Input placeholder="Brief description of your issue" />
          </Form.Item>
          <Form.Item name="priority" label="Priority" rules={[{ required: true }]}>
            <Select placeholder="Select priority">
              <Option value="low">Low</Option>
              <Option value="medium">Medium</Option>
              <Option value="high">High</Option>
            </Select>
          </Form.Item>
          <Form.Item name="message" label="Message" rules={[{ required: true }]}>
            <TextArea rows={4} placeholder="Describe your issue in detail..." />
          </Form.Item>
          <div className="flex justify-end gap-2">
            <Button onClick={() => setIsNewTicketModalOpen(false)}>Cancel</Button>
            <Button type="primary" htmlType="submit">Create Ticket</Button>
          </div>
        </Form>
      </Modal>

      {/* Ticket Detail Modal */}
      <Modal
        title={selectedTicket?.subject || 'Ticket'}
        open={isTicketModalOpen}
        onCancel={() => setIsTicketModalOpen(false)}
        footer={null}
        width={600}
      >
        {selectedTicket && (
          <div className="space-y-4">
            <div className="flex items-center gap-2">
              <Tag color={selectedTicket.status === 'open' ? 'green' : 'default'}>
                {selectedTicket.status.toUpperCase()}
              </Tag>
              <Text className="text-slate-400 text-sm">
                Created: {new Date(selectedTicket.createdAt).toLocaleString()}
              </Text>
            </div>
            
            <div className="max-h-80 overflow-y-auto space-y-3 p-2">
              {messages.map((msg) => (
                <div
                  key={msg.id}
                  className={`p-3 rounded-lg ${msg.isAdmin ? 'bg-slate-700 mr-8' : 'bg-emerald-500/20 ml-8'}`}
                >
                  <Text className="text-slate-400 text-xs block mb-1">
                    {msg.isAdmin ? 'Support Team' : 'You'}
                  </Text>
                  <Text className="text-white block">{msg.content}</Text>
                  <Text className="text-slate-400 text-xs">
                    {new Date(msg.createdAt).toLocaleString()}
                  </Text>
                </div>
              ))}
            </div>
            
            {selectedTicket.status !== 'closed' && (
              <div className="flex gap-2">
                <TextArea
                  value={replyText}
                  onChange={(e: React.ChangeEvent<HTMLTextAreaElement>) => setReplyText(e.target.value)}
                  placeholder="Type your message..."
                  rows={2}
                />
                <Button type="primary" icon={<SendOutlined />} onClick={handleReply} className="!h-auto" />
              </div>
            )}
          </div>
        )}
      </Modal>
    </div>
  );
};

export default SupportPage;
