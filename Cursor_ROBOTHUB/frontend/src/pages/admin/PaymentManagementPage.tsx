import React from 'react';
import { Card } from 'antd';
import PaymentMonitor from '../../components/admin/subscriptions/PaymentMonitor';

const PaymentManagementPage: React.FC = () => {
  return (
    <div>
      <h1 style={{ marginBottom: '24px' }}>Payment Management</h1>
      <Card>
        <PaymentMonitor />
      </Card>
    </div>
  );
};

export default PaymentManagementPage;

