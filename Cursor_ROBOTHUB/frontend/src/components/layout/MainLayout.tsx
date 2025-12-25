/**
 * Main Layout Component
 * Layout for authenticated member pages
 * Shows admin sections when user is admin
 */
import React, { useState } from 'react';
import { Layout, Menu, Button, Avatar, Dropdown, Space, Typography, Tag } from 'antd';
import { Outlet, useNavigate, useLocation } from 'react-router-dom';
import {
  DashboardOutlined,
  RobotOutlined,
  LineChartOutlined,
  WalletOutlined,
  SettingOutlined,
  UserOutlined,
  LogoutOutlined,
  MenuFoldOutlined,
  MenuUnfoldOutlined,
  TeamOutlined,
  QuestionCircleOutlined,
  CustomerServiceOutlined,
  ShareAltOutlined,
  DesktopOutlined,
  SignalFilled,
  KeyOutlined,
  BankOutlined,
  CopyOutlined,
  // Admin icons
  ShoppingOutlined,
  DollarOutlined,
  GiftOutlined,
  CreditCardOutlined,
  ExperimentOutlined,
  MonitorOutlined,
  FileTextOutlined,
} from '@ant-design/icons';
import { useAuth } from '../../hooks/useAuth';
import NotificationCenter from '../common/NotificationCenter';
import ThemeToggle from '../common/ThemeToggle';

const { Header, Sider, Content } = Layout;
const { Text } = Typography;

const MainLayout: React.FC = () => {
  const [collapsed, setCollapsed] = useState(false);
  const navigate = useNavigate();
  const location = useLocation();
  const { user, logout } = useAuth();

  // Check if user is admin
  const isAdmin = user?.role === 'admin' || user?.role === 'superadmin';

  // Base menu items for all users
  const baseMenuItems = [
    // --- Core Trading ---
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
      icon: <LineChartOutlined />,
      label: 'Trades',
    },
    // --- Accounts & Terminal ---
    {
      key: '/mt5-accounts',
      icon: <BankOutlined />,
      label: 'Trading Accounts',
    },
    {
      key: '/terminal',
      icon: <DesktopOutlined />,
      label: 'Terminal',
    },
    // --- Social & Copy ---
    {
      key: '/copy-trading',
      icon: <CopyOutlined />,
      label: 'Copy Trading',
    },
    // --- Finance & Wallet ---
    {
      key: '/wallet',
      icon: <WalletOutlined />,
      label: 'Wallet',
    },
    // --- Community & Referral ---
    {
      key: '/community',
      icon: <ShareAltOutlined />,
      label: 'Community',
    },
    {
      key: '/referral',
      icon: <TeamOutlined />,
      label: 'Referral',
    },
    // --- Support & Help ---
    {
      key: '/support',
      icon: <CustomerServiceOutlined />,
      label: 'Support',
    },
    {
      key: '/finance',
      icon: <WalletOutlined />,
      label: 'Finance',
    },
    {
      key: '/member-analytics',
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
      icon: <KeyOutlined />,
      label: 'API Keys',
    },
    {
      key: '/settings',
      icon: <SettingOutlined />,
      label: 'Settings',
    },
  ];

  // Admin menu items - only shown when user is admin
  const adminMenuItems = [
    { type: 'divider' as const },
    {
      key: 'admin-section',
      type: 'group' as const,
      label: <span className="text-red-400 font-bold">🔐 ADMIN PANEL</span>,
      children: [
        {
          key: '/admin',
          icon: <DashboardOutlined />,
          label: 'Admin Dashboard',
        },
        {
          key: '/admin/clients',
          icon: <TeamOutlined />,
          label: 'Clients',
        },
        {
          key: '/admin/products',
          icon: <ShoppingOutlined />,
          label: 'Products',
        },
        {
          key: '/admin/subscriptions',
          icon: <CreditCardOutlined />,
          label: 'Subscriptions',
        },
        {
          key: '/admin/finance',
          icon: <DollarOutlined />,
          label: 'Admin Finance',
        },
        {
          key: '/admin/coupons',
          icon: <GiftOutlined />,
          label: 'Coupons',
        },
        {
          key: '/admin/robots',
          icon: <RobotOutlined />,
          label: 'Robots',
        },
        {
          key: '/admin/signals',
          icon: <SignalFilled />,
          label: 'Admin Signals',
        },
        {
          key: '/admin/sandbox',
          icon: <ExperimentOutlined />,
          label: 'Sandbox Lab',
        },
        {
          key: '/admin/monitoring',
          icon: <MonitorOutlined />,
          label: 'Monitoring',
        },
        {
          key: '/admin/affiliates',
          icon: <TeamOutlined />,
          label: 'Affiliates',
        },
        {
          key: '/admin/support-tickets',
          icon: <FileTextOutlined />,
          label: 'Support Tickets',
        },
        {
          key: '/admin/audit-logs',
          icon: <FileTextOutlined />,
          label: 'Audit Logs',
        },
        {
          key: '/admin/settings',
          icon: <SettingOutlined />,
          label: 'Admin Settings',
        },
      ],
    },
  ];

  // Combine menu items based on user role
  const menuItems = isAdmin ? [...baseMenuItems, ...adminMenuItems] : baseMenuItems;

  const userMenu = [
    {
      key: 'profile',
      icon: <UserOutlined />,
      label: 'Profile',
      onClick: () => navigate('/settings'),
    },
    {
      type: 'divider',
    },
    {
      key: 'logout',
      icon: <LogoutOutlined />,
      label: 'Logout',
      onClick: () => {
        logout();
        navigate('/login');
      },
    },
  ];

  return (
    <Layout className="min-h-screen">
      {/* Sidebar */}
      <Sider
        trigger={null}
        collapsible
        collapsed={collapsed}
        className="!bg-slate-900 border-r border-slate-700"
        width={250}
      >
        {/* Logo */}
        <div className="h-16 flex items-center justify-center border-b border-slate-700">
          <div className="flex items-center gap-2">
            <div className="w-8 h-8 bg-emerald-500 rounded-lg flex items-center justify-center">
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
          onClick={({ key }) => navigate(key)}
          className="!bg-transparent border-none"
        />
      </Sider>

      <Layout>
        {/* Header */}
        <Header className="!bg-slate-800 !px-4 flex items-center justify-between border-b border-slate-700">
          <Button
            type="text"
            icon={collapsed ? <MenuUnfoldOutlined /> : <MenuFoldOutlined />}
            onClick={() => setCollapsed(!collapsed)}
            className="text-slate-300 hover:!bg-slate-700"
          />

          <Space size="middle">
            <ThemeToggle />
            <NotificationCenter />

            <Dropdown menu={{ items: userMenu as any }} placement="bottomRight">
              <div className="flex items-center gap-2 cursor-pointer hover:bg-slate-700 px-3 py-1 rounded-lg">
                <Avatar
                  src={user?.avatar}
                  icon={<UserOutlined />}
                  className="bg-emerald-500"
                />
                <div className="hidden md:block">
                  <Text className="text-white text-sm">
                    {user?.firstName} {user?.lastName}
                  </Text>
                </div>
              </div>
            </Dropdown>
          </Space>
        </Header>

        {/* Content */}
        <Content className="p-6 bg-slate-900 overflow-auto">
          <Outlet />
        </Content>
      </Layout>
    </Layout>
  );
};

export default MainLayout;
