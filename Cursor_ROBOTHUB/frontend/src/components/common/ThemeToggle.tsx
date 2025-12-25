/**
 * Theme Toggle Component
 * Switch between light and dark modes
 */
import React, { useState, useEffect } from 'react';
import { Button, Tooltip } from 'antd';
import { SunOutlined, MoonOutlined } from '@ant-design/icons';

type Theme = 'light' | 'dark';

const ThemeToggle: React.FC = () => {
  const [theme, setTheme] = useState<Theme>(() => {
    const saved = localStorage.getItem('theme');
    return (saved as Theme) || 'dark';
  });

  useEffect(() => {
    // Apply theme to document
    document.documentElement.classList.remove('light', 'dark');
    document.documentElement.classList.add(theme);
    document.documentElement.setAttribute('data-theme', theme);
    localStorage.setItem('theme', theme);
  }, [theme]);

  const toggleTheme = () => {
    setTheme(prev => (prev === 'dark' ? 'light' : 'dark'));
  };

  return (
    <Tooltip title={`Switch to ${theme === 'dark' ? 'light' : 'dark'} mode`}>
      <Button
        type="text"
        icon={theme === 'dark' ? (
          <SunOutlined className="text-yellow-400 text-lg" />
        ) : (
          <MoonOutlined className="text-slate-600 text-lg" />
        )}
        onClick={toggleTheme}
        className="hover:!bg-slate-700"
      />
    </Tooltip>
  );
};

export default ThemeToggle;
