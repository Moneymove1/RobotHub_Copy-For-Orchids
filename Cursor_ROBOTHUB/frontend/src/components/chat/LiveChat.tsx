/**
 * Live Chat Component - Complete Implementation
 * Real-time chat support with WebSocket
 */
import React, { useState, useEffect, useRef, useCallback } from 'react';
import { Card, Input, Button, Avatar, Badge, Typography, Upload, Tooltip, notification, Spin } from 'antd';
import {
  SendOutlined, CloseOutlined, MessageOutlined, PaperClipOutlined,
  UserOutlined, CheckOutlined, ClockCircleOutlined, SmileOutlined,
  MinusOutlined, CustomerServiceOutlined,
} from '@ant-design/icons';
import { motion, AnimatePresence } from 'framer-motion';
import dayjs from 'dayjs';
import { useWebSocket } from '../../hooks/useWebSocket';
import { useAuth } from '../../hooks/useAuth';

const { Text } = Typography;
const { TextArea } = Input;

interface Message {
  id: string;
  sender: 'user' | 'agent' | 'system';
  content: string;
  timestamp: string;
  status: 'sending' | 'sent' | 'delivered' | 'read';
  agentName?: string;
  agentAvatar?: string;
  attachment?: {
    filename: string;
    url: string;
    type: string;
  };
}

interface ChatAgent {
  id: string;
  name: string;
  avatar?: string;
  status: 'online' | 'away' | 'offline';
}

const LiveChat: React.FC = () => {
  const { user } = useAuth();
  const { sendMessage: wsSend, lastMessage, isConnected } = useWebSocket('ws/chat');
  
  const [messages, setMessages] = useState<Message[]>([]);
  const [inputMessage, setInputMessage] = useState('');
  const [isMinimized, setIsMinimized] = useState(true);
  const [isClosed, setIsClosed] = useState(false);
  const [unreadCount, setUnreadCount] = useState(0);
  const [isTyping, setIsTyping] = useState(false);
  const [agent, setAgent] = useState<ChatAgent | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);

  // Auto-scroll to bottom
  const scrollToBottom = useCallback(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, []);

  useEffect(() => {
    scrollToBottom();
  }, [messages, scrollToBottom]);

  // Handle incoming WebSocket messages
  useEffect(() => {
    if (lastMessage) {
      try {
        const data = JSON.parse(lastMessage.data);
        
        switch (data.type) {
          case 'message':
            setMessages(prev => [...prev, data.payload]);
            if (isMinimized) {
              setUnreadCount(prev => prev + 1);
              notification.info({
                message: 'New Message',
                description: data.payload.content.substring(0, 50) + '...',
                placement: 'bottomRight',
              });
            }
            break;
          case 'agent_typing':
            setIsTyping(true);
            setTimeout(() => setIsTyping(false), 3000);
            break;
          case 'agent_joined':
            setAgent(data.payload);
            setMessages(prev => [...prev, {
              id: `system-${Date.now()}`,
              sender: 'system',
              content: `${data.payload.name} has joined the chat`,
              timestamp: new Date().toISOString(),
              status: 'delivered',
            }]);
            break;
          case 'message_read':
            setMessages(prev => 
              prev.map(m => m.id === data.payload.messageId ? { ...m, status: 'read' } : m)
            );
            break;
        }
      } catch (error) {
        console.error('Failed to parse chat message:', error);
      }
    }
  }, [lastMessage, isMinimized]);

  const handleSendMessage = () => {
    if (!inputMessage.trim() || !isConnected) return;

    const newMessage: Message = {
      id: `temp-${Date.now()}`,
      sender: 'user',
      content: inputMessage.trim(),
      timestamp: new Date().toISOString(),
      status: 'sending',
    };

    setMessages(prev => [...prev, newMessage]);
    wsSend(JSON.stringify({
      type: 'chat_message',
      content: inputMessage.trim(),
    }));
    setInputMessage('');

    // Simulate message sent
    setTimeout(() => {
      setMessages(prev =>
        prev.map(m => m.id === newMessage.id ? { ...m, status: 'sent' } : m)
      );
    }, 500);
  };

  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSendMessage();
    }
  };

  const toggleChat = () => {
    setIsMinimized(!isMinimized);
    if (isMinimized) {
      setUnreadCount(0);
    }
  };

  const closeChat = () => {
    setIsClosed(true);
    wsSend(JSON.stringify({ type: 'end_chat' }));
  };

  const startNewChat = () => {
    setIsClosed(false);
    setMessages([]);
    setAgent(null);
    setIsLoading(true);
    wsSend(JSON.stringify({ type: 'start_chat' }));
    
    // Simulate agent joining
    setTimeout(() => {
      setIsLoading(false);
      setAgent({
        id: '1',
        name: 'Support Agent',
        status: 'online',
      });
      setMessages([{
        id: 'welcome',
        sender: 'agent',
        agentName: 'Support Agent',
        content: 'Hello! How can I help you today?',
        timestamp: new Date().toISOString(),
        status: 'delivered',
      }]);
    }, 1500);
  };

  const getStatusIcon = (status: Message['status']) => {
    switch (status) {
      case 'sending': return <ClockCircleOutlined className="text-slate-400" />;
      case 'sent': return <CheckOutlined className="text-slate-400" />;
      case 'delivered': return <span className="text-slate-400">✓✓</span>;
      case 'read': return <span className="text-blue-500">✓✓</span>;
    }
  };

  // Minimized button
  if (isMinimized) {
    return (
      <motion.div
        initial={{ scale: 0 }}
        animate={{ scale: 1 }}
        className="fixed bottom-6 right-6 z-50"
      >
        <Badge count={unreadCount} offset={[-5, 5]}>
          <Button
            type="primary"
            shape="circle"
            size="large"
            icon={<MessageOutlined style={{ fontSize: 24 }} />}
            onClick={toggleChat}
            className="w-14 h-14 shadow-lg bg-emerald-500 hover:bg-emerald-600 border-none flex items-center justify-center"
          />
        </Badge>
      </motion.div>
    );
  }

  return (
    <AnimatePresence>
      <motion.div
        initial={{ opacity: 0, y: 100, scale: 0.8 }}
        animate={{ opacity: 1, y: 0, scale: 1 }}
        exit={{ opacity: 0, y: 100, scale: 0.8 }}
        className="fixed bottom-6 right-6 z-50"
      >
        <Card
          className="w-96 shadow-2xl rounded-2xl overflow-hidden"
          bodyStyle={{ padding: 0, display: 'flex', flexDirection: 'column', height: 500 }}
          title={
            <div className="flex items-center justify-between py-2">
              <div className="flex items-center gap-3">
                <Avatar 
                  icon={<CustomerServiceOutlined />} 
                  className="bg-emerald-500"
                />
                <div>
                  <Text strong className="text-white">Live Support</Text>
                  <div className="flex items-center gap-2">
                    <Badge status={isConnected ? 'success' : 'error'} />
                    <Text className="text-xs text-slate-300">
                      {isConnected ? (agent?.name || 'Connecting...') : 'Offline'}
                    </Text>
                  </div>
                </div>
              </div>
              <div className="flex items-center gap-2">
                <Button 
                  type="text" 
                  icon={<MinusOutlined className="text-white" />} 
                  onClick={toggleChat}
                  size="small"
                />
                <Button 
                  type="text" 
                  icon={<CloseOutlined className="text-white" />} 
                  onClick={closeChat}
                  size="small"
                />
              </div>
            </div>
          }
          headStyle={{ 
            background: 'linear-gradient(135deg, #10B981 0%, #059669 100%)',
            borderBottom: 'none',
          }}
        >
          {/* Messages */}
          <div className="flex-1 overflow-y-auto p-4 space-y-4 bg-slate-50 dark:bg-slate-800">
            {isLoading ? (
              <div className="flex items-center justify-center h-full">
                <Spin tip="Connecting to support..." />
              </div>
            ) : isClosed ? (
              <div className="flex flex-col items-center justify-center h-full text-center">
                <CustomerServiceOutlined className="text-5xl text-slate-400 mb-4" />
                <Text className="text-slate-500 mb-4">Chat ended</Text>
                <Button type="primary" onClick={startNewChat}>Start New Chat</Button>
              </div>
            ) : (
              <>
                {messages.map((message) => (
                  <motion.div
                    key={message.id}
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    className={`flex ${message.sender === 'user' ? 'justify-end' : 'justify-start'}`}
                  >
                    {message.sender === 'system' ? (
                      <div className="text-center w-full">
                        <Text className="text-xs text-slate-400">{message.content}</Text>
                      </div>
                    ) : (
                      <div className={`max-w-[80%] ${message.sender === 'user' ? 'order-1' : ''}`}>
                        <div className="flex items-end gap-2">
                          {message.sender === 'agent' && (
                            <Avatar size="small" className="bg-emerald-500">
                              {message.agentName?.[0] || 'A'}
                            </Avatar>
                          )}
                          <div
                            className={`px-4 py-2 rounded-2xl ${
                              message.sender === 'user'
                                ? 'bg-emerald-500 text-white rounded-br-sm'
                                : 'bg-white dark:bg-slate-700 rounded-bl-sm shadow-sm'
                            }`}
                          >
                            <p className="text-sm whitespace-pre-wrap">{message.content}</p>
                            {message.attachment && (
                              <a href={message.attachment.url} target="_blank" rel="noopener noreferrer" className="text-xs underline">
                                📎 {message.attachment.filename}
                              </a>
                            )}
                          </div>
                        </div>
                        <div className={`flex items-center gap-1 mt-1 text-xs text-slate-400 ${message.sender === 'user' ? 'justify-end' : ''}`}>
                          <span>{dayjs(message.timestamp).format('HH:mm')}</span>
                          {message.sender === 'user' && getStatusIcon(message.status)}
                        </div>
                      </div>
                    )}
                  </motion.div>
                ))}
                
                {isTyping && (
                  <div className="flex items-center gap-2">
                    <Avatar size="small" className="bg-emerald-500">A</Avatar>
                    <div className="bg-white dark:bg-slate-700 px-4 py-2 rounded-2xl shadow-sm">
                      <div className="flex gap-1">
                        <span className="w-2 h-2 bg-slate-400 rounded-full animate-bounce" style={{ animationDelay: '0ms' }} />
                        <span className="w-2 h-2 bg-slate-400 rounded-full animate-bounce" style={{ animationDelay: '150ms' }} />
                        <span className="w-2 h-2 bg-slate-400 rounded-full animate-bounce" style={{ animationDelay: '300ms' }} />
                      </div>
                    </div>
                  </div>
                )}
                
                <div ref={messagesEndRef} />
              </>
            )}
          </div>

          {/* Input */}
          {!isClosed && (
            <div className="p-3 border-t border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800">
              <div className="flex items-end gap-2">
                <Upload showUploadList={false}>
                  <Button type="text" icon={<PaperClipOutlined />} />
                </Upload>
                <TextArea
                  ref={inputRef as any}
                  value={inputMessage}
                  onChange={(e) => setInputMessage(e.target.value)}
                  onKeyPress={handleKeyPress}
                  placeholder="Type a message..."
                  autoSize={{ minRows: 1, maxRows: 4 }}
                  className="flex-1 rounded-xl"
                />
                <Button
                  type="primary"
                  icon={<SendOutlined />}
                  onClick={handleSendMessage}
                  disabled={!inputMessage.trim() || !isConnected}
                  className="bg-emerald-500"
                />
              </div>
            </div>
          )}
        </Card>
      </motion.div>
    </AnimatePresence>
  );
};

export default LiveChat;
