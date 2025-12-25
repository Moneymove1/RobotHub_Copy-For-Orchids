/**
 * Member Layout - Liquid Glass Edition
 * Premium dark theme sidebar navigation
 */
import React, { useState } from 'react';
import { Layout, Menu, Avatar, Dropdown, Button, Typography, Tag, Space } from 'antd';
import {
  DashboardOutlined,
  RobotOutlined,
  SignalFilled,
  ShoppingOutlined,
  SettingOutlined,
  LogoutOutlined,
  MenuFoldOutlined,
  MenuUnfoldOutlined,
  DesktopOutlined,
  TeamOutlined,
  CustomerServiceOutlined,
  DollarOutlined,
  ThunderboltOutlined,
  LineChartOutlined,
  GiftOutlined,
  QuestionCircleOutlined,
  UsergroupAddOutlined,
  WalletOutlined,
  ToolOutlined,
  ApiOutlined,
} from '@ant-design/icons';
import { useNavigate, useLocation } from 'react-router-dom';
import apiService from '../../services/api';
import { useAuth } from '../../hooks/useAuth';
import NotificationCenter from '../common/NotificationCenter';
import ThemeToggle from '../common/ThemeToggle';

const { Header, Sider, Content } = Layout;
const { Text } = Typography;

interface MemberLayoutProps {
  children: React.ReactNode;
}

const MemberLayout: React.FC<MemberLayoutProps> = ({ children }) => {
  const [collapsed, setCollapsed] = useState(false);
  const navigate = useNavigate();
  const location = useLocation();
  const { user, logout } = useAuth();

  const isAdmin = user?.role === 'admin';

  const menuItems = [
    {
      key: '/dashboard',
      icon: <DashboardOutlined />,
      label: 'Dashboard',
    },
    {
      key: '/robot',
      icon: <RobotOutlined />,
      label: 'Robot',
    },
    {
      key: '/signals',
      icon: <SignalFilled />,
      label: 'Signals',
    },
    {
      key: '/trades',
      icon: <ShoppingOutlined />,
      label: 'Trades',
    },
    {
      key: '/terminal',
      icon: <DesktopOutlined />,
      label: 'Terminal',
    },
    {
      key: '/copy-trading',
      icon: <UsergroupAddOutlined />,
      label: 'Copy Trading',
    },
    {
      key: '/wallet',
      icon: <WalletOutlined />,
      label: 'Wallet',
    },
    {
      key: '/community',
      icon: <TeamOutlined />,
      label: 'Community',
    },
    {
      key: 'divider1',
      type: 'divider' as const,
    },
    {
      key: '/referral',
      icon: <GiftOutlined />,
      label: 'Referral',
    },
    {
      key: '/support',
      icon: <CustomerServiceOutlined />,
      label: 'Support',
    },
    {
      key: '/finance',
      icon: <DollarOutlined />,
      label: 'Finance',
    },
    {
      key: '/analytics',
      icon: <LineChartOutlined />,
      label: 'Analytics',
    },
    {
      key: '/help',
      icon: <QuestionCircleOutlined />,
      label: 'Help Center',
    },
    {
      key: '/api-keys',
      icon: <ApiOutlined />,
      label: 'API Keys',
    },
    {
      key: 'divider2',
      type: 'divider' as const,
    },
    {
      key: '/settings',
      icon: <SettingOutlined />,
      label: 'Settings',
    },
  ];

  const handleMenuClick = ({ key }: { key: string }) => {
    navigate(key);
  };

  const handleLogout = async () => {
    logout();
    navigate('/login');
  };

  const userMenuItems = [
    ...(isAdmin ? [{
      key: 'admin',
      label: '⚙️ Admin Panel',
      icon: <ToolOutlined />,
      onClick: () => navigate('/admin'),
    }] : []),
    {
      key: 'settings',
      label: 'Settings',
      icon: <SettingOutlined />,
      onClick: () => navigate('/settings'),
    },
    {
      type: 'divider' as const,
    },
    {
      key: 'logout',
      label: 'Logout',
      icon: <LogoutOutlined />,
      onClick: handleLogout,
      danger: true,
    },
  ];

  return (
    <Layout className="min-h-screen">
      {/* Sidebar */}
      <Sider
        trigger={null}
        collapsible
        collapsed={collapsed}
        className="!bg-slate-900 border-r border-slate-800"
        width={240}
      >
        {/* Logo */}
        <div className="h-16 flex items-center justify-center border-b border-slate-800 px-4">
          <div className="flex items-center gap-2">
            <div className="w-9 h-9 bg-gradient-to-br from-emerald-400 to-emerald-600 rounded-xl flex items-center justify-center shadow-lg shadow-emerald-500/30">
              <RobotOutlined className="text-white text-lg" />
            </div>
            {!collapsed && (
              <Text className="text-white font-bold text-lg">RobotTraderHub</Text>
            )}
          </div>
        </div>

        {/* Menu */}
        <Menu
          theme="dark"
          mode="inline"
          selectedKeys={[location.pathname]}
          items={menuItems}
          onClick={handleMenuClick}
          className="!bg-transparent border-none !text-slate-400"
          style={{ marginTop: 8 }}
        />
      </Sider>

      <Layout>
        {/* Header */}
        <Header className="!bg-slate-800/50 backdrop-blur-xl !px-4 flex items-center justify-between border-b border-slate-800 !h-16">
          <div className="flex items-center gap-4">
            <Button
              type="text"
              icon={collapsed ? <MenuUnfoldOutlined /> : <MenuFoldOutlined />}
              onClick={() => setCollapsed(!collapsed)}
              className="!text-slate-400 hover:!text-white hover:!bg-slate-700"
            />
          </div>

          <Space size="middle">
            <ThemeToggle />
            <NotificationCenter />

            <Dropdown menu={{ items: userMenuItems as any }} placement="bottomRight">
              <div className="flex items-center gap-3 cursor-pointer hover:bg-slate-700/50 px-3 py-2 rounded-xl transition-all">
                <Avatar
                  src={user?.avatar}
                  className="bg-gradient-to-br from-emerald-400 to-emerald-600"
                >
                  {user?.firstName?.charAt(0) || user?.email?.charAt(0)?.toUpperCase() || 'U'}
                </Avatar>
                <div className="hidden md:block text-left">
                  <Text className="text-white text-sm font-medium block leading-tight">
                    {user?.firstName || 'User'} {user?.lastName || ''}
                  </Text>
                  <Text className="text-slate-500 text-xs">
                    {isAdmin ? 'Administrator' : 'Member'}
                  </Text>
                </div>
                {isAdmin && (
                  <Tag color="orange" className="!m-0 !text-xs">Admin</Tag>
                )}
              </div>
            </Dropdown>
          </Space>
        </Header>

        {/* Content */}
        <Content className="p-6 overflow-auto" style={{
          background: 'linear-gradient(135deg, #0f172a 0%, #1e1b4b 50%, #0f172a 100%)',
          minHeight: 'calc(100vh - 64px)'
        }}>
          {children}
        </Content>
      </Layout>
    </Layout>
  );
};

export default MemberLayout;
