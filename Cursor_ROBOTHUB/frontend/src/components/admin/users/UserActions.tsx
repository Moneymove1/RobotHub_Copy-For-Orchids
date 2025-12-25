import React from 'react';
import { Button, Dropdown, Popconfirm, message } from 'antd';
import { MoreOutlined, CheckCircleOutlined, StopOutlined, DeleteOutlined } from '@ant-design/icons';
import type { MenuProps } from 'antd';

interface UserActionsProps {
  user: any;
  onStatusChange: (userId: string, status: string) => Promise<void>;
  onDelete: (userId: string) => Promise<void>;
}

const UserActions: React.FC<UserActionsProps> = ({
  user,
  onStatusChange,
  onDelete,
}) => {
  const handleStatusChange = async (status: string) => {
    try {
      await onStatusChange(user.id, status);
      message.success(`User status updated to ${status}`);
    } catch (error: any) {
      message.error(error.message || 'Failed to update user status');
    }
  };

  const handleDelete = async () => {
    try {
      await onDelete(user.id);
      message.success('User deleted successfully');
    } catch (error: any) {
      message.error(error.message || 'Failed to delete user');
    }
  };

  const getMenuItems = (): MenuProps['items'] => {
    const items: MenuProps['items'] = [];

    if (user.status === 'active') {
      items.push({
        key: 'suspend',
        label: 'Suspend User',
        icon: <StopOutlined />,
        onClick: () => handleStatusChange('suspended'),
      });
    } else if (user.status === 'suspended') {
      items.push({
        key: 'activate',
        label: 'Activate User',
        icon: <CheckCircleOutlined />,
        onClick: () => handleStatusChange('active'),
      });
    }

    if (user.status !== 'banned') {
      items.push({
        key: 'ban',
        label: 'Ban User',
        icon: <StopOutlined />,
        onClick: () => handleStatusChange('banned'),
      });
    }

    items.push({
      key: 'delete',
      label: (
        <Popconfirm
          title="Are you sure you want to delete this user?"
          description="This action cannot be undone."
          onConfirm={handleDelete}
          okText="Yes"
          cancelText="No"
          okType="danger"
        >
          <span style={{ color: 'red' }}>Delete User</span>
        </Popconfirm>
      ),
      icon: <DeleteOutlined style={{ color: 'red' }} />,
      danger: true,
    });

    return items;
  };

  return (
    <Dropdown menu={{ items: getMenuItems() }} trigger={['click']}>
      <Button icon={<MoreOutlined />} />
    </Dropdown>
  );
};

export default UserActions;

