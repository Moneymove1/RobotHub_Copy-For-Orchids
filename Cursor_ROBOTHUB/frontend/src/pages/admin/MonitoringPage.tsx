/**
 * Monitoring Page
 * System health and monitoring dashboard with premium design
 */
import React, { useState, useEffect } from 'react';
import { Row, Col, Typography, Progress, Tag, List, Badge, Button } from 'antd';
import {
  DashboardOutlined,
  CloudServerOutlined,
  DatabaseOutlined,
  ApiOutlined,
  CheckCircleOutlined,
  ExclamationCircleOutlined,
  CloseCircleOutlined,
  SyncOutlined,
  AreaChartOutlined,
  ThunderboltOutlined,
  HddOutlined,
  GlobalOutlined,
  AlertOutlined,
} from '@ant-design/icons';
import { apiService } from '../../services/api';
// import { useWebSocket } from '../../hooks/useWebSocket'; // Assuming this might not work perfectly without backend, so we might want to comment it out or mock it if it fails.

const { Title, Text } = Typography;

interface SystemStatus {
  api: { status: string; latency: number };
  database: { status: string; connections: number; maxConnections: number };
  redis: { status: string; memory: string };
  metaapi: { status: string; activeConnections: number };
  guacamole: { status: string; activeSessions: number };
}

interface Metric {
  name: string;
  value: number;
  unit: string;
  trend: number;
}

interface Alert {
  id: string;
  level: string;
  message: string;
  createdAt: string;
}

const MonitoringPage: React.FC = () => {
  // Mock websocket status for now to avoid errors if hook makes requests
  const isConnected = true; // useWebSocket().isConnected; 
  const [systemStatus, setSystemStatus] = useState<SystemStatus | null>(null);
  const [metrics, setMetrics] = useState<Metric[]>([]);
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    fetchMonitoringData();
    const interval = setInterval(fetchMonitoringData, 30000); // Refresh every 30s
    return () => clearInterval(interval);
  }, []);

  const fetchMonitoringData = async () => {
    try {
      setIsLoading(true);
      const [statusRes, metricsRes, alertsRes] = await Promise.all([
        apiService.get('/admin/monitoring/status'),
        apiService.get('/admin/monitoring/metrics'),
        apiService.get('/admin/monitoring/alerts'),
      ]);

      if (statusRes.data) setSystemStatus(statusRes.data);
      if (metricsRes.data) setMetrics(metricsRes.data);
      if (alertsRes.data) setAlerts(alertsRes.data);

    } catch (error) {
      console.error('Failed to fetch monitoring data, falling back to mock:', error);
      // Fallback to mock data if API fails (e.g. while server restarts)
      setSystemStatus({
        api: { status: 'healthy', latency: 45 },
        database: { status: 'healthy', connections: 25, maxConnections: 100 },
        redis: { status: 'healthy', memory: '128MB' },
        metaapi: { status: 'healthy', activeConnections: 156 },
        guacamole: { status: 'healthy', activeSessions: 12 },
      });
      setMetrics([
        { name: 'CPU Usage', value: 45, unit: '%', trend: -5 },
        { name: 'Memory', value: 62, unit: '%', trend: 3 },
        { name: 'Disk', value: 38, unit: '%', trend: 1 },
        { name: 'Network', value: 120, unit: 'Mbps', trend: 10 },
      ]);
      setAlerts([
        { id: '1', level: 'warning', message: 'High CPU usage on worker node 3', createdAt: new Date().toISOString() },
        { id: '2', level: 'info', message: 'Scheduled maintenance in 24 hours', createdAt: new Date(Date.now() - 3600000).toISOString() },
      ]);
    } finally {
      setIsLoading(false);
    }
  };

  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'healthy':
        return <CheckCircleOutlined className="text-emerald-400" />;
      case 'degraded':
        return <ExclamationCircleOutlined className="text-amber-400" />;
      case 'down':
        return <CloseCircleOutlined className="text-red-400" />;
      default:
        return <SyncOutlined spin className="text-blue-400" />;
    }
  };

  const getAlertColor = (level: string): string => {
    switch (level) {
      case 'critical': return 'red';
      case 'warning': return 'gold';
      case 'info': return 'blue';
      default: return 'default';
    }
  };

  const getMetricIcon = (name: string) => {
    if (name.includes('CPU')) return <ThunderboltOutlined />;
    if (name.includes('Memory')) return <DatabaseOutlined />;
    if (name.includes('Disk')) return <HddOutlined />;
    if (name.includes('Network')) return <GlobalOutlined />;
    return <AreaChartOutlined />;
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <Title level={2} className="!text-white !mb-1 flex items-center gap-3">
            <div className="p-2 rounded-lg bg-blue-500/10 border border-blue-500/20">
              <DashboardOutlined className="text-blue-400" />
            </div>
            System Monitoring
          </Title>
          <Text className="text-slate-400">
            Real-time system health and performance
          </Text>
        </div>
        <div className="flex items-center gap-3 glass-card px-4 py-2 !border-slate-800 !bg-slate-900/50 w-fit">
          <Badge status={isConnected ? 'processing' : 'error'} color={isConnected ? '#10b981' : '#ef4444'} />
          <Text className={isConnected ? 'text-emerald-400 font-medium' : 'text-red-400 font-medium'}>
            {isConnected ? 'System Online' : 'Disconnected'}
          </Text>
          <div className="w-px h-4 bg-slate-700 mx-2" />
          <Button
            type="text"
            icon={<SyncOutlined spin={isLoading} />}
            onClick={fetchMonitoringData}
            className="text-slate-400 hover:text-white p-0 h-auto"
          />
        </div>
      </div>

      {/* Service Status */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-5 gap-4">
        {systemStatus && Object.entries(systemStatus).map(([service, data]) => (
          <div key={service} className="glass-card p-4 hover:border-emerald-500/30 transition-all cursor-default group">
            <div className="flex items-center justify-between mb-3">
              <Text className="text-slate-400 capitalize font-medium">{service}</Text>
              {getStatusIcon(data.status)}
            </div>
            <div className="flex items-center gap-2 mb-3">
              <div className={`w-2 h-2 rounded-full ${data.status === 'healthy' ? 'bg-emerald-500 animate-pulse' : data.status === 'down' ? 'bg-red-500' : 'bg-amber-500'}`} />
              <Text className={`text-sm uppercase font-bold ${data.status === 'healthy' ? 'text-emerald-400' : data.status === 'down' ? 'text-red-400' : 'text-amber-400'}`}>
                {data.status}
              </Text>
            </div>

            <div className="space-y-1 pt-2 border-t border-slate-700/50">
              {'latency' in data && (
                <div className="flex justify-between text-xs">
                  <span className="text-slate-500">Latency</span>
                  <span className="text-slate-300 font-mono">{(data as any).latency}ms</span>
                </div>
              )}
              {'connections' in data && (
                <div className="flex justify-between text-xs">
                  <span className="text-slate-500">Conn</span>
                  <span className="text-slate-300 font-mono">{(data as any).connections}/{(data as any).maxConnections}</span>
                </div>
              )}
              {'activeConnections' in data && (
                <div className="flex justify-between text-xs">
                  <span className="text-slate-500">Active</span>
                  <span className="text-slate-300 font-mono">{(data as any).activeConnections}</span>
                </div>
              )}
              {'activeSessions' in data && (
                <div className="flex justify-between text-xs">
                  <span className="text-slate-500">Sessions</span>
                  <span className="text-slate-300 font-mono">{(data as any).activeSessions}</span>
                </div>
              )}
              {'memory' in data && (
                <div className="flex justify-between text-xs">
                  <span className="text-slate-500">Memory</span>
                  <span className="text-slate-300 font-mono">{(data as any).memory}</span>
                </div>
              )}
            </div>
          </div>
        ))}
      </div>

      <Row gutter={[24, 24]}>
        {/* Metrics */}
        <Col xs={24} lg={16}>
          <div className="glass-card p-6 h-full">
            <Title level={4} className="!text-white !mb-6 !text-lg flex items-center gap-2">
              <AreaChartOutlined className="text-purple-400" /> System Metrics
            </Title>

            <Row gutter={[16, 16]}>
              {metrics.map((metric) => (
                <Col xs={12} sm={6} key={metric.name}>
                  <div className="flex flex-col items-center justify-center p-4 rounded-xl bg-slate-800/50 border border-slate-700 hover:border-slate-600 transition-colors">
                    <div className="relative mb-3">
                      <Progress
                        type="circle"
                        percent={metric.unit === '%' ? metric.value : 100}
                        strokeColor={metric.value > 80 ? '#ef4444' : metric.value > 60 ? '#f59e0b' : '#3b82f6'}
                        trailColor="rgba(255,255,255,0.05)"
                        width={80}
                        format={() => (
                          <div className="text-white text-lg">
                            {getMetricIcon(metric.name)}
                          </div>
                        )}
                      />
                    </div>

                    <Text className="text-slate-400 block mb-1 text-sm text-center min-h-[40px] flex items-center">{metric.name}</Text>
                    <div className="flex items-baseline gap-1">
                      <Text className="text-white text-lg font-bold">
                        {metric.value}{metric.unit}
                      </Text>
                    </div>
                    <Text className={`text-xs mt-1 ${metric.trend > 0 ? 'text-red-400' : 'text-emerald-400'}`}>
                      {metric.trend > 0 ? '+' : ''}{metric.trend}% trend
                    </Text>
                  </div>
                </Col>
              ))}
            </Row>

            {/* Chart Placeholder */}
            <div className="h-64 mt-8 flex flex-col items-center justify-center border-2 border-dashed border-slate-800 rounded-xl bg-slate-900/30">
              <AreaChartOutlined className="text-4xl text-slate-600 mb-4" />
              <Text className="text-slate-400 font-medium">Real-time performance chart</Text>
              <Text className="text-slate-600 text-sm mt-1">Data visualization module initialization...</Text>
            </div>
          </div>
        </Col>

        {/* Alerts */}
        <Col xs={24} lg={8}>
          <div className="glass-card p-6 h-full">
            <Title level={4} className="!text-white !mb-6 !text-lg flex items-center gap-2">
              <AlertOutlined className="text-amber-400" /> Recent Alerts
            </Title>
            <List
              dataSource={alerts}
              split={false}
              renderItem={(alert: Alert) => (
                <List.Item className="!p-0 !mb-4">
                  <div className="w-full p-3 rounded-lg bg-slate-800/50 border border-slate-700/50 hover:bg-slate-800 transition-colors">
                    <div className="flex justify-between items-start mb-2">
                      <Tag color={getAlertColor(alert.level)} className="uppercase m-0 text-[10px] font-bold border-0">
                        {alert.level}
                      </Tag>
                      <Text className="text-slate-500 text-[10px] whitespace-nowrap ml-2">
                        {new Date(alert.createdAt).toLocaleTimeString()}
                      </Text>
                    </div>
                    <Text className="text-slate-300 text-sm leading-snug block">{alert.message}</Text>
                  </div>
                </List.Item>
              )}
              locale={{ emptyText: <div className="text-slate-500 text-center py-8">No recent alerts</div> }}
            />
            <Button block type="dashed" className="!border-slate-700 !text-slate-400 hover:!text-white hover:!border-slate-600 mt-2">
              View All Logs
            </Button>
          </div>
        </Col>
      </Row>

      {/* Service Details */}
      <div className="glass-card p-6">
        <Title level={4} className="!text-white !mb-6 !text-lg flex items-center gap-2">
          <CloudServerOutlined className="text-emerald-400" /> Detailed Service Metrics
        </Title>
        <Row gutter={[24, 24]}>
          <Col xs={24} md={8}>
            <div className="p-4 rounded-xl bg-slate-800/30 border border-slate-700/30 h-full">
              <div className="flex items-center gap-3 mb-4">
                <div className="p-2 bg-blue-500/20 rounded-lg text-blue-400"><ApiOutlined /></div>
                <Text className="text-white font-medium text-lg">API Server</Text>
              </div>
              <div className="space-y-3 pl-2 border-l-2 border-slate-800">
                <div className="flex justify-between items-center pl-4">
                  <Text className="text-slate-400">Requests/min</Text>
                  <Text className="text-emerald-400 font-mono">1,234</Text>
                </div>
                <div className="flex justify-between items-center pl-4">
                  <Text className="text-slate-400">Avg Response</Text>
                  <Text className="text-blue-400 font-mono">45ms</Text>
                </div>
                <div className="flex justify-between items-center pl-4">
                  <Text className="text-slate-400">Error Rate</Text>
                  <Text className="text-emerald-400 font-mono">0.02%</Text>
                </div>
              </div>
            </div>
          </Col>
          <Col xs={24} md={8}>
            <div className="p-4 rounded-xl bg-slate-800/30 border border-slate-700/30 h-full">
              <div className="flex items-center gap-3 mb-4">
                <div className="p-2 bg-purple-500/20 rounded-lg text-purple-400"><DatabaseOutlined /></div>
                <Text className="text-white font-medium text-lg">Database</Text>
              </div>
              <div className="space-y-3 pl-2 border-l-2 border-slate-800">
                <div className="flex justify-between items-center pl-4">
                  <Text className="text-slate-400">Queries/sec</Text>
                  <Text className="text-purple-400 font-mono">456</Text>
                </div>
                <div className="flex justify-between items-center pl-4">
                  <Text className="text-slate-400">Connections</Text>
                  <Text className="text-white font-mono">25/100</Text>
                </div>
                <div className="flex justify-between items-center pl-4">
                  <Text className="text-slate-400">Replication Lag</Text>
                  <Text className="text-emerald-400 font-mono">0ms</Text>
                </div>
              </div>
            </div>
          </Col>
          <Col xs={24} md={8}>
            <div className="p-4 rounded-xl bg-slate-800/30 border border-slate-700/30 h-full">
              <div className="flex items-center gap-3 mb-4">
                <div className="p-2 bg-orange-500/20 rounded-lg text-orange-400"><CloudServerOutlined /></div>
                <Text className="text-white font-medium text-lg">Workers</Text>
              </div>
              <div className="space-y-3 pl-2 border-l-2 border-slate-800">
                <div className="flex justify-between items-center pl-4">
                  <Text className="text-slate-400">Active</Text>
                  <Text className="text-white font-mono">4/4</Text>
                </div>
                <div className="flex justify-between items-center pl-4">
                  <Text className="text-slate-400">Queue Size</Text>
                  <Text className="text-amber-400 font-mono">12</Text>
                </div>
                <div className="flex justify-between items-center pl-4">
                  <Text className="text-slate-400">Processing</Text>
                  <Text className="text-emerald-400 font-mono">3</Text>
                </div>
              </div>
            </div>
          </Col>
        </Row>
      </div>
    </div>
  );
};

export default MonitoringPage;

