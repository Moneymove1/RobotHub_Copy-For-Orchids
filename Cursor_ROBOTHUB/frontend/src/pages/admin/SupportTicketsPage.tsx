/**
 * Support Tickets Page
 * Admin support ticket management with premium design
 */
import React, { useState, useEffect } from 'react';
import { Card, Table, Typography, Button, Tag, Select, Input, Space, Modal, message, Avatar, Badge } from 'antd';
import {
  CustomerServiceOutlined,
  UserOutlined,
  MessageOutlined,
  SendOutlined,
  SearchOutlined,
  ClockCircleOutlined,
  CloseCircleOutlined,
  CheckCircleOutlined
} from '@ant-design/icons';
import { apiService } from '../../services/api';

const { Title, Text } = Typography;
const { TextArea } = Input;
const { Option } = Select;

interface Ticket {
  id: string;
  userId: string;
  userName: string;
  userEmail: string;
  subject: string;
  status: string;
  priority: string;
  createdAt: string;
  lastMessage: string;
}

interface TicketMessage {
  id: string;
  content: string;
  isAdmin: boolean;
  createdAt: string;
}

const SupportTicketsPage: React.FC = () => {
  const [tickets, setTickets] = useState<Ticket[]>([]);
  const [selectedTicket, setSelectedTicket] = useState<Ticket | null>(null);
  const [messages, setMessages] = useState<TicketMessage[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [replyText, setReplyText] = useState('');
  const [statusFilter, setStatusFilter] = useState<string>('');
  const [searchQuery, setSearchQuery] = useState('');

  useEffect(() => {
    fetchTickets();
  }, [statusFilter]);

  const fetchTickets = async () => {
    try {
      setIsLoading(true);
      let url = '/admin/support/tickets';
      if (statusFilter) url += `?status=${statusFilter}`;
      const response = await apiService.get(url);
      setTickets(response.data);
    } catch (error) {
      console.error('Failed to fetch tickets:', error);
      // Mock data
      setTickets([
        { id: '1', userId: '1', userName: 'John Doe', userEmail: 'john@example.com', subject: 'Robot not starting', status: 'open', priority: 'high', createdAt: new Date().toISOString(), lastMessage: 'My robot shows an error...' },
        { id: '2', userId: '2', userName: 'Jane Smith', userEmail: 'jane@example.com', subject: 'Payment issue', status: 'pending', priority: 'medium', createdAt: new Date().toISOString(), lastMessage: 'I was charged twice...' },
        { id: '3', userId: '3', userName: 'Bob Wilson', userEmail: 'bob@example.com', subject: 'Feature request', status: 'closed', priority: 'low', createdAt: new Date().toISOString(), lastMessage: 'Thanks for your help!' },
      ]);
    } finally {
      setIsLoading(false);
    }
  };

  const fetchMessages = async (ticketId: string) => {
    try {
      const response = await apiService.get(`/admin/support/tickets/${ticketId}/messages`);
      setMessages(response.data);
    } catch (error) {
      console.error('Failed to fetch messages:', error);
      // Mock messages
      setMessages([
        { id: '1', content: 'My robot is not starting. Can you help?', isAdmin: false, createdAt: new Date(Date.now() - 3600000).toISOString() },
        { id: '2', content: 'I\'ll look into this for you right away. Can you check the logs?', isAdmin: true, createdAt: new Date(Date.now() - 1800000).toISOString() },
        { id: '3', content: 'Sure, here they are...', isAdmin: false, createdAt: new Date(Date.now() - 900000).toISOString() },
      ]);
    }
  };

  const handleOpenTicket = (ticket: Ticket) => {
    setSelectedTicket(ticket);
    fetchMessages(ticket.id);
    setIsModalOpen(true);
  };

  const handleReply = async () => {
    if (!replyText.trim() || !selectedTicket) return;

    try {
      await apiService.post(`/admin/support/tickets/${selectedTicket.id}/reply`, {
        content: replyText,
      });
      setMessages(prev => [...prev, {
        id: Date.now().toString(),
        content: replyText,
        isAdmin: true,
        createdAt: new Date().toISOString(),
      }]);
      setReplyText('');
      message.success('Reply sent');
    } catch (error: any) {
      // Mock success for demo
      setMessages(prev => [...prev, {
        id: Date.now().toString(),
        content: replyText,
        isAdmin: true,
        createdAt: new Date().toISOString(),
      }]);
      setReplyText('');
      message.success('Reply sent (Mock)');
    }
  };

  const handleUpdateStatus = async (ticketId: string, newStatus: string) => {
    try {
      await apiService.put(`/admin/support/tickets/${ticketId}`, { status: newStatus });
      message.success('Status updated');
      fetchTickets();
      if (selectedTicket && selectedTicket.id === ticketId) {
        setSelectedTicket({ ...selectedTicket, status: newStatus });
      }
    } catch (error: any) {
      // Mock success
      message.success('Status updated (Mock)');
      setTickets(tickets.map(t => t.id === ticketId ? { ...t, status: newStatus } : t));
      if (selectedTicket && selectedTicket.id === ticketId) {
        setSelectedTicket({ ...selectedTicket, status: newStatus });
      }
    }
  };

  const getPriorityColor = (priority: string) => {
    switch (priority) {
      case 'high': return 'red';
      case 'medium': return 'orange';
      case 'low': return 'blue';
      default: return 'default';
    }
  };

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'open': return 'success';
      case 'pending': return 'warning';
      case 'closed': return 'default';
      default: return 'default';
    }
  };

  const columns = [
    {
      title: 'Ticket',
      key: 'ticket',
      render: (record: Ticket) => (
        <div>
          <Text className="text-white block font-medium mb-1">{record.subject}</Text>
          <Text className="text-slate-500 text-xs font-mono">#{record.id}</Text>
        </div>
      ),
    },
    {
      title: 'User',
      key: 'user',
      render: (record: Ticket) => (
        <div className="flex items-center gap-3">
          <Avatar icon={<UserOutlined />} size="small" className="bg-slate-700" />
          <div>
            <Text className="text-slate-200 block text-sm">{record.userName}</Text>
            <Text className="text-slate-500 text-xs">{record.userEmail}</Text>
          </div>
        </div>
      ),
    },
    {
      title: 'Priority',
      dataIndex: 'priority',
      key: 'priority',
      render: (priority: string) => (
        <Tag color={getPriorityColor(priority)} className="uppercase border-0">
          {priority}
        </Tag>
      ),
    },
    {
      title: 'Status',
      dataIndex: 'status',
      key: 'status',
      render: (status: string) => (
        <Tag color={getStatusColor(status)} className="uppercase border-0 flex items-center gap-1 w-fit">
          {status === 'open' && <CheckCircleOutlined />}
          {status === 'pending' && <ClockCircleOutlined />}
          {status === 'closed' && <CloseCircleOutlined />}
          {status}
        </Tag>
      ),
    },
    {
      title: 'Created',
      dataIndex: 'createdAt',
      key: 'createdAt',
      render: (date: string) => <Text className="text-slate-400">{new Date(date).toLocaleDateString()}</Text>,
    },
    {
      title: 'Actions',
      key: 'actions',
      render: (record: Ticket) => (
        <Space>
          <Button
            type="primary"
            ghost
            size="small"
            icon={<MessageOutlined />}
            onClick={() => handleOpenTicket(record)}
            className="!border-slate-600 !text-slate-300 hover:!text-white hover:!border-emerald-500 hover:!bg-emerald-500/10"
          >
            View
          </Button>
          <Select
            size="small"
            value={record.status}
            onChange={(value: string) => handleUpdateStatus(record.id, value)}
            style={{ width: 100 }}
            className="custom-select-small"
          >
            <Option value="open">Open</Option>
            <Option value="pending">Pending</Option>
            <Option value="closed">Closed</Option>
          </Select>
        </Space>
      ),
    },
  ];

  const filteredTickets = tickets.filter(t =>
    t.subject.toLowerCase().includes(searchQuery.toLowerCase()) ||
    t.userName.toLowerCase().includes(searchQuery.toLowerCase()) ||
    t.userEmail.toLowerCase().includes(searchQuery.toLowerCase())
  );

  return (
    <div className="space-y-6">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <Title level={2} className="!text-white !mb-1 flex items-center gap-3">
            <div className="p-2 rounded-lg bg-indigo-500/10 border border-indigo-500/20">
              <CustomerServiceOutlined className="text-indigo-400" />
            </div>
            Support Tickets
          </Title>
          <Text className="text-slate-400">
            Manage customer support requests and inquiries
          </Text>
        </div>
        <div className="glass-card px-4 py-2 flex items-center gap-3 !border-slate-800 !bg-slate-900/50">
          <Badge count={tickets.filter(t => t.status === 'open').length} showZero color="#10b981" />
          <Text className="text-slate-300 font-medium">Open Tickets</Text>
        </div>
      </div>

      <Card className="glass-card !border-slate-800">
        <div className="flex flex-col md:flex-row gap-4 mb-6">
          <Input
            prefix={<SearchOutlined className="text-slate-400" />}
            placeholder="Search tickets..."
            className="input-modern md:w-80"
            allowClear
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
          />
          <Select
            placeholder="Filter by status"
            className="custom-select md:w-48"
            allowClear
            onChange={setStatusFilter}
            dropdownClassName="glass-dropdown"
          >
            <Option value="open">Open</Option>
            <Option value="pending">Pending</Option>
            <Option value="closed">Closed</Option>
          </Select>
        </div>

        <Table
          columns={columns}
          dataSource={filteredTickets}
          rowKey="id"
          loading={isLoading}
          className="custom-table"
          pagination={{ pageSize: 10 }}
        />
      </Card>

      <Modal
        title={
          <div className="flex items-center gap-3">
            <MessageOutlined className="text-emerald-400" />
            <span className="text-white text-lg font-bold">Ticket Details</span>
          </div>
        }
        open={isModalOpen}
        onCancel={() => setIsModalOpen(false)}
        footer={null}
        width={700}
        className="glass-modal"
        closeIcon={<CloseCircleOutlined className="text-slate-400 hover:text-white text-xl" />}
      >
        {selectedTicket && (
          <div className="space-y-6 mt-4">
            <div className="p-4 bg-slate-800/50 rounded-xl border border-slate-700/50 flex flex-col md:flex-row md:items-center justify-between gap-4">
              <div className="flex items-center gap-4">
                <Avatar icon={<UserOutlined />} size="large" className="bg-emerald-500" />
                <div>
                  <Text className="text-white block font-medium text-lg">{selectedTicket.userName}</Text>
                  <Text className="text-slate-400 text-sm">{selectedTicket.userEmail}</Text>
                </div>
              </div>
              <div className="flex flex-col items-end gap-1">
                <Tag color={getStatusColor(selectedTicket.status)} className="uppercase m-0">
                  {selectedTicket.status}
                </Tag>
                <Text className="text-slate-500 text-xs font-mono">ID: {selectedTicket.id}</Text>
              </div>
            </div>

            <div className="glass-card p-4 !bg-slate-900/30">
              <Text className="text-slate-400 text-xs uppercase font-bold tracking-wider mb-2 block">Subject</Text>
              <Text className="text-white text-lg font-medium">{selectedTicket.subject}</Text>
            </div>

            <div className="flex flex-col gap-4 max-h-[400px] overflow-y-auto pr-2 custom-scrollbar p-2">
              {messages.map((msg) => (
                <div
                  key={msg.id}
                  className={`flex ${msg.isAdmin ? 'justify-end' : 'justify-start'}`}
                >
                  <div
                    className={`max-w-[80%] p-4 rounded-xl ${msg.isAdmin
                      ? 'bg-emerald-600/20 border border-emerald-500/30 rounded-tr-sm text-emerald-50'
                      : 'bg-slate-700/50 border border-slate-600/50 rounded-tl-sm text-slate-200'
                      }`}
                  >
                    <div className="text-sm leading-relaxed whitespace-pre-wrap">{msg.content}</div>
                    <div className={`text-[10px] mt-2 ${msg.isAdmin ? 'text-emerald-400/70' : 'text-slate-400'}`}>
                      {new Date(msg.createdAt).toLocaleString()}
                    </div>
                  </div>
                </div>
              ))}
            </div>

            <div className="pt-4 border-t border-slate-700/50 space-y-4">
              <TextArea
                value={replyText}
                onChange={(e) => setReplyText(e.target.value)}
                placeholder="Type your reply here..."
                rows={4}
                className="input-modern !resize-none"
              />
              <div className="flex justify-between items-center">
                <Space>
                  {selectedTicket.status !== 'closed' && (
                    <Button
                      danger
                      ghost
                      onClick={() => handleUpdateStatus(selectedTicket.id, 'closed')}
                      className="hover:!bg-red-500/10"
                    >
                      Close Ticket
                    </Button>
                  )}
                  {selectedTicket.status === 'closed' && (
                    <Button
                      onClick={() => handleUpdateStatus(selectedTicket.id, 'open')}
                      className="!border-slate-600 !text-slate-300 hover:!text-white"
                    >
                      Re-open Ticket
                    </Button>
                  )}
                </Space>
                <Button
                  type="primary"
                  icon={<SendOutlined />}
                  onClick={handleReply}
                  disabled={!replyText.trim()}
                  className="!bg-emerald-500 !border-emerald-500 h-10 px-6 font-medium"
                >
                  Send Reply
                </Button>
              </div>
            </div>
          </div>
        )}
      </Modal>
    </div>
  );
};

export default SupportTicketsPage;

