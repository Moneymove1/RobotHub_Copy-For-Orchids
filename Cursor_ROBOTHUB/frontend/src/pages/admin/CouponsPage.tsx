/**
 * Coupons Page
 * Admin coupon management
 */
import React, { useState, useEffect } from 'react';
import { Card, Table, Button, Modal, Form, Input, Select, DatePicker, InputNumber, Typography, Tag, Space, message, Switch } from 'antd';
import { GiftOutlined, PlusOutlined, EditOutlined, DeleteOutlined } from '@ant-design/icons';
import { apiService } from '../../services/api';

const { Title, Text } = Typography;
const { Option } = Select;

interface Coupon {
  id: string;
  code: string;
  description: string;
  discountType: string;
  discountValue: number;
  maxUses: number | null;
  usesCount: number;
  active: boolean;
  expiresAt: string | null;
  createdAt: string;
}

const CouponsPage: React.FC = () => {
  const [coupons, setCoupons] = useState<Coupon[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [editingCoupon, setEditingCoupon] = useState<Coupon | null>(null);
  const [form] = Form.useForm();

  useEffect(() => {
    fetchCoupons();
  }, []);

  const fetchCoupons = async () => {
    try {
      setIsLoading(true);
      const response = await apiService.get('/admin/coupons');
      setCoupons(response.data);
    } catch (error) {
      console.error('Failed to fetch coupons:', error);
      message.error('Failed to load coupons');
    } finally {
      setIsLoading(false);
    }
  };

  const handleSubmit = async (values: any) => {
    try {
      if (editingCoupon) {
        await apiService.put(`/admin/coupons/${editingCoupon.id}`, values);
        message.success('Coupon updated successfully');
      } else {
        await apiService.post('/admin/coupons', values);
        message.success('Coupon created successfully');
      }
      setIsModalOpen(false);
      setEditingCoupon(null);
      form.resetFields();
      fetchCoupons();
    } catch (error: any) {
      message.error(error.response?.data?.message || 'Failed to save coupon');
    }
  };

  const handleDelete = async (id: string) => {
    try {
      await apiService.delete(`/admin/coupons/${id}`);
      message.success('Coupon deleted successfully');
      fetchCoupons();
    } catch (error: any) {
      message.error(error.response?.data?.message || 'Failed to delete coupon');
    }
  };

  const handleEdit = (coupon: Coupon) => {
    setEditingCoupon(coupon);
    form.setFieldsValue({
      code: coupon.code,
      description: coupon.description,
      discountType: coupon.discountType,
      discountValue: coupon.discountValue,
      maxUses: coupon.maxUses,
      active: coupon.active,
    });
    setIsModalOpen(true);
  };

  const columns = [
    {
      title: 'Code',
      dataIndex: 'code',
      key: 'code',
      render: (code: string) => (
        <Tag color="blue" className="font-mono">{code}</Tag>
      ),
    },
    {
      title: 'Description',
      dataIndex: 'description',
      key: 'description',
    },
    {
      title: 'Discount',
      key: 'discount',
      render: (record: Coupon) => (
        <Text className="text-emerald-400">
          {record.discountType === 'percentage' ? `${record.discountValue}%` : `$${record.discountValue}`}
        </Text>
      ),
    },
    {
      title: 'Usage',
      key: 'usage',
      render: (record: Coupon) => (
        <Text>
          {record.usesCount} / {record.maxUses || '∞'}
        </Text>
      ),
    },
    {
      title: 'Status',
      dataIndex: 'active',
      key: 'active',
      render: (active: boolean) => (
        <Tag color={active ? 'green' : 'red'}>
          {active ? 'ACTIVE' : 'INACTIVE'}
        </Tag>
      ),
    },
    {
      title: 'Expires',
      dataIndex: 'expiresAt',
      key: 'expiresAt',
      render: (date: string | null) => (
        date ? new Date(date).toLocaleDateString() : 'Never'
      ),
    },
    {
      title: 'Actions',
      key: 'actions',
      render: (record: Coupon) => (
        <Space>
          <Button
            type="text"
            icon={<EditOutlined />}
            onClick={() => handleEdit(record)}
          />
          <Button
            type="text"
            danger
            icon={<DeleteOutlined />}
            onClick={() => handleDelete(record.id)}
          />
        </Space>
      ),
    },
  ];

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <Title level={2} className="!text-white !mb-0">
          <GiftOutlined className="mr-3" />
          Coupons
        </Title>
        <Button
          type="primary"
          icon={<PlusOutlined />}
          onClick={() => {
            setEditingCoupon(null);
            form.resetFields();
            setIsModalOpen(true);
          }}
        >
          Create Coupon
        </Button>
      </div>

      <Card className="bg-slate-800 border-slate-700">
        <Table
          columns={columns}
          dataSource={coupons}
          rowKey="id"
          loading={isLoading}
          pagination={{ pageSize: 10 }}
          className="custom-table"
        />
      </Card>

      <Modal
        title={editingCoupon ? 'Edit Coupon' : 'Create Coupon'}
        open={isModalOpen}
        onCancel={() => {
          setIsModalOpen(false);
          setEditingCoupon(null);
          form.resetFields();
        }}
        footer={null}
      >
        <Form form={form} layout="vertical" onFinish={handleSubmit}>
          <Form.Item
            name="code"
            label="Coupon Code"
            rules={[{ required: true, message: 'Please enter coupon code' }]}
          >
            <Input placeholder="SAVE20" style={{ textTransform: 'uppercase' }} />
          </Form.Item>

          <Form.Item name="description" label="Description">
            <Input placeholder="20% off all products" />
          </Form.Item>

          <Form.Item
            name="discountType"
            label="Discount Type"
            rules={[{ required: true }]}
            initialValue="percentage"
          >
            <Select>
              <Option value="percentage">Percentage (%)</Option>
              <Option value="fixed">Fixed Amount ($)</Option>
            </Select>
          </Form.Item>

          <Form.Item
            name="discountValue"
            label="Discount Value"
            rules={[{ required: true }]}
          >
            <InputNumber min={0} max={100} style={{ width: '100%' }} />
          </Form.Item>

          <Form.Item name="maxUses" label="Max Uses (leave empty for unlimited)">
            <InputNumber min={1} style={{ width: '100%' }} />
          </Form.Item>

          <Form.Item name="expiresAt" label="Expiration Date">
            <DatePicker style={{ width: '100%' }} />
          </Form.Item>

          <Form.Item name="active" label="Active" valuePropName="checked" initialValue={true}>
            <Switch />
          </Form.Item>

          <Form.Item>
            <Button type="primary" htmlType="submit" block>
              {editingCoupon ? 'Update Coupon' : 'Create Coupon'}
            </Button>
          </Form.Item>
        </Form>
      </Modal>
    </div>
  );
};

export default CouponsPage;
