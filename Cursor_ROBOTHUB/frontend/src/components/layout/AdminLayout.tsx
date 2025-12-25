/**
 * Admin Layout Component
 * Layout for admin panel pages
 */
import React, { useState } from 'react';
import { Layout, Menu, Button, Avatar, Dropdown, Space, Typography, Tag } from 'antd';
import { Outlet, useNavigate, useLocation } from 'react-router-dom';
import {
  DashboardOutlined,
  UserOutlined,
  LogoutOutlined,
  MenuFoldOutlined,
  MenuUnfoldOutlined,
  TeamOutlined,
  ShoppingOutlined,
  DollarOutlined,
  SettingOutlined,
  FileTextOutlined,
  RobotOutlined,
  SignalFilled,
  ExperimentOutlined,
  MonitorOutlined,
  GiftOutlined,
  CreditCardOutlined,
} from '@ant-design/icons';
import { useAuth } from '../../hooks/useAuth';
import NotificationCenter from '../common/NotificationCenter';
import ThemeToggle from '../common/ThemeToggle';

const { Header, Sider, Content } = Layout;
const { Text } = Typography;

const AdminLayout: React.FC = () => {
  const [collapsed, setCollapsed] = useState(false);
  const navigate = useNavigate();
  const location = useLocation();
  const { user, logout } = useAuth();

  const menuItems = [
    {
      key: '/admin',
      icon: <DashboardOutlined />,
      label: 'Dashboard',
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
      label: 'Finance',
    },
    {
      key: '/admin/coupons',
      icon: <GiftOutlined />,
      label: 'Coupons',
    },
    {
      key: 'robots-group',
      icon: <RobotOutlined />,
      label: 'Robots',
      children: [
        {
          key: '/admin/robots',
          label: 'Overview',
        },
        {
          key: '/admin/robots/manage',
          label: '💻 Robot IDE',
        },
        {
          key: '/admin/robot-monitoring',
          label: 'Monitoring',
        },
      ],
    },
    {
      key: '/admin/signals',
      icon: <SignalFilled />,
      label: 'Signals',
    },
    {
      key: '/admin/sandbox',
      icon: <ExperimentOutlined />,
      label: 'Sandbox Lab',
    },
    {
      key: '/admin/monitoring',
      icon: <MonitorOutlined />,
      label: 'System Monitoring',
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
      label: 'Settings',
    },
  ];

  const userMenu = [
    {
      key: 'member',
      icon: <UserOutlined />,
      label: 'Member Hub',
      onClick: () => navigate('/dashboard'),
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
            <div className="w-8 h-8 bg-red-500 rounded-lg flex items-center justify-center">
              <SettingOutlined className="text-white text-lg" />
            </div>
            {!collapsed && (
              <div className="flex items-center gap-2">
                <Text className="text-white font-bold text-lg">Admin</Text>
                <Tag color="red" className="!m-0">Panel</Tag>
              </div>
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
          <div className="flex items-center gap-4">
            <Button
              type="text"
              icon={collapsed ? <MenuUnfoldOutlined /> : <MenuFoldOutlined />}
              onClick={() => setCollapsed(!collapsed)}
              className="text-slate-300 hover:!bg-slate-700"
            />
            <Tag color="red">Admin Mode</Tag>
          </div>

          <Space size="middle">
            <ThemeToggle />
            <NotificationCenter />

            <Dropdown menu={{ items: userMenu as any }} placement="bottomRight">
              <div className="flex items-center gap-2 cursor-pointer hover:bg-slate-700 px-3 py-1 rounded-lg">
                <Avatar
                  src={user?.avatar}
                  icon={<UserOutlined />}
                  className="bg-red-500"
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

export default AdminLayout;
