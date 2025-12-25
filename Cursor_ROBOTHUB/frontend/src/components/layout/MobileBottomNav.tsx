/**
 * Mobile Bottom Navigation Component
 * Touch-friendly navigation for mobile devices
 */
import React from 'react';
import { Link, useLocation } from 'react-router-dom';
import { Badge } from 'antd';
import {
  HomeOutlined,
  RobotOutlined,
  LineChartOutlined,
  WalletOutlined,
  UserOutlined,
  BellOutlined,
  ThunderboltOutlined,
  SettingOutlined,
} from '@ant-design/icons';

interface NavItem {
  path: string;
  icon: React.ReactNode;
  label: string;
  badge?: number;
}

interface MobileBottomNavProps {
  unreadNotifications?: number;
}

const MobileBottomNav: React.FC<MobileBottomNavProps> = ({
  unreadNotifications = 0,
}) => {
  const location = useLocation();
  
  const navItems: NavItem[] = [
    {
      path: '/dashboard',
      icon: <HomeOutlined />,
      label: 'Home',
    },
    {
      path: '/robot',
      icon: <RobotOutlined />,
      label: 'Robot',
    },
    {
      path: '/trades',
      icon: <LineChartOutlined />,
      label: 'Trades',
    },
    {
      path: '/signals',
      icon: <ThunderboltOutlined />,
      label: 'Signals',
    },
    {
      path: '/settings',
      icon: <SettingOutlined />,
      label: 'More',
    },
  ];
  
  const isActive = (path: string) => {
    if (path === '/dashboard') {
      return location.pathname === '/dashboard' || location.pathname === '/';
    }
    return location.pathname.startsWith(path);
  };
  
  return (
    <nav className="mobile-bottom-nav md:hidden">
      {navItems.map((item) => (
        <Link
          key={item.path}
          to={item.path}
          className={`nav-item ${isActive(item.path) ? 'active' : ''}`}
        >
          {item.badge ? (
            <Badge count={item.badge} size="small" offset={[2, -2]}>
              {item.icon}
            </Badge>
          ) : item.path === '/settings' && unreadNotifications > 0 ? (
            <Badge dot offset={[2, -2]}>
              {item.icon}
            </Badge>
          ) : (
            item.icon
          )}
          <span>{item.label}</span>
        </Link>
      ))}
    </nav>
  );
};

export default MobileBottomNav;

