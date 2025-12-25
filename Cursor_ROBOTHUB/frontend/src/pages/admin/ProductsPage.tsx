/**
 * Products Page
 * Admin product management
 */
import React, { useState, useEffect } from 'react';
import { Card, Table, Typography, Button, Modal, Form, Input, InputNumber, Select, Tag, Space, Switch, message } from 'antd';
import { ShoppingOutlined, PlusOutlined, EditOutlined, DeleteOutlined } from '@ant-design/icons';
import { apiService } from '../../services/api';

const { Title, Text } = Typography;
const { Option } = Select;

interface Product {
  id: string;
  name: string;
  sku: string;
  price: number;
  billingInterval: string;
  description: string;
  features: string[];
  isActive: boolean;
  category: string;
}

const ProductsPage: React.FC = () => {
  const [products, setProducts] = useState<Product[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [editingProduct, setEditingProduct] = useState<Product | null>(null);
  const [form] = Form.useForm();

  useEffect(() => {
    fetchProducts();
  }, []);

  const fetchProducts = async () => {
    try {
      setIsLoading(true);
      const response = await apiService.get('/admin/products');
      setProducts(response.data);
    } catch (error) {
      console.error('Failed to fetch products:', error);
      // Mock data
      setProducts([
        { id: '1', name: 'Robot License', sku: 'robot_license', price: 8000, billingInterval: 'one-time', description: 'Lifetime robot license', features: ['24/7 trading', 'Cloud execution', 'Risk management'], isActive: true, category: 'robot' },
        { id: '2', name: 'Signals Monthly', sku: 'signals_monthly', price: 150, billingInterval: 'monthly', description: 'Monthly trading signals', features: ['Real-time alerts', 'Multi-pair coverage'], isActive: true, category: 'signals' },
        { id: '3', name: 'VIP Package', sku: 'vip_monthly', price: 500, billingInterval: 'monthly', description: 'All-inclusive VIP access', features: ['Robot + Signals', 'Copy Trading', 'Priority support'], isActive: true, category: 'vip' },
      ]);
    } finally {
      setIsLoading(false);
    }
  };

  const handleSubmit = async (values: any) => {
    try {
      if (editingProduct) {
        await apiService.put(`/admin/products/${editingProduct.id}`, values);
        message.success('Product updated');
      } else {
        await apiService.post('/admin/products', values);
        message.success('Product created');
      }
      setIsModalOpen(false);
      setEditingProduct(null);
      form.resetFields();
      fetchProducts();
    } catch (error: any) {
      message.error(error.response?.data?.message || 'Failed to save product');
    }
  };

  const handleDelete = async (id: string) => {
    Modal.confirm({
      title: 'Delete Product',
      content: 'Are you sure you want to delete this product?',
      onOk: async () => {
        try {
          await apiService.delete(`/admin/products/${id}`);
          message.success('Product deleted');
          fetchProducts();
        } catch (error: any) {
          message.error(error.response?.data?.message || 'Failed to delete');
        }
      },
    });
  };

  const openEditModal = (product: Product) => {
    setEditingProduct(product);
    form.setFieldsValue(product);
    setIsModalOpen(true);
  };

  const columns = [
    {
      title: 'Product',
      key: 'product',
      render: (record: Product) => (
        <div>
          <Text className="text-white block">{record.name}</Text>
          <Text className="text-slate-400 text-sm font-mono">{record.sku}</Text>
        </div>
      ),
    },
    {
      title: 'Price',
      key: 'price',
      render: (record: Product) => (
        <div>
          <Text className="text-emerald-400 text-lg">${record.price}</Text>
          <Text className="text-slate-400 text-sm block">/{record.billingInterval}</Text>
        </div>
      ),
    },
    {
      title: 'Category',
      dataIndex: 'category',
      key: 'category',
      render: (cat: string) => <Tag color="blue">{cat.toUpperCase()}</Tag>,
    },
    {
      title: 'Status',
      dataIndex: 'isActive',
      key: 'isActive',
      render: (active: boolean) => (
        <Tag color={active ? 'green' : 'red'}>
          {active ? 'ACTIVE' : 'INACTIVE'}
        </Tag>
      ),
    },
    {
      title: 'Actions',
      key: 'actions',
      render: (record: Product) => (
        <Space>
          <Button type="text" icon={<EditOutlined />} onClick={() => openEditModal(record)}>
            Edit
          </Button>
          <Button type="text" danger icon={<DeleteOutlined />} onClick={() => handleDelete(record.id)}>
            Delete
          </Button>
        </Space>
      ),
    },
  ];

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <Title level={2} className="!text-white !mb-1">
            <ShoppingOutlined className="mr-3" />
            Products
          </Title>
          <Text className="text-slate-400">Manage products and pricing</Text>
        </div>
        <Button type="primary" icon={<PlusOutlined />} onClick={() => { form.resetFields(); setEditingProduct(null); setIsModalOpen(true); }}>
          Add Product
        </Button>
      </div>

      <Card className="bg-slate-800 border-slate-700">
        <Table
          columns={columns}
          dataSource={products}
          rowKey="id"
          loading={isLoading}
          className="custom-table"
        />
      </Card>

      <Modal
        title={editingProduct ? 'Edit Product' : 'Add Product'}
        open={isModalOpen}
        onCancel={() => { setIsModalOpen(false); setEditingProduct(null); form.resetFields(); }}
        footer={null}
        width={600}
      >
        <Form form={form} layout="vertical" onFinish={handleSubmit}>
          <Form.Item name="name" label="Name" rules={[{ required: true }]}>
            <Input />
          </Form.Item>
          <Form.Item name="sku" label="SKU" rules={[{ required: true }]}>
            <Input placeholder="e.g., robot_license" />
          </Form.Item>
          <Form.Item name="price" label="Price" rules={[{ required: true }]}>
            <InputNumber prefix="$" min={0} className="w-full" />
          </Form.Item>
          <Form.Item name="billingInterval" label="Billing" rules={[{ required: true }]}>
            <Select>
              <Option value="one-time">One-time</Option>
              <Option value="monthly">Monthly</Option>
              <Option value="yearly">Yearly</Option>
            </Select>
          </Form.Item>
          <Form.Item name="category" label="Category" rules={[{ required: true }]}>
            <Select>
              <Option value="robot">Robot</Option>
              <Option value="signals">Signals</Option>
              <Option value="vip">VIP</Option>
              <Option value="addon">Add-on</Option>
            </Select>
          </Form.Item>
          <Form.Item name="description" label="Description">
            <Input.TextArea rows={3} />
          </Form.Item>
          <Form.Item name="isActive" label="Active" valuePropName="checked">
            <Switch defaultChecked />
          </Form.Item>
          <div className="flex gap-2 justify-end">
            <Button onClick={() => setIsModalOpen(false)}>Cancel</Button>
            <Button type="primary" htmlType="submit">Save</Button>
          </div>
        </Form>
      </Modal>
    </div>
  );
};

export default ProductsPage;
