import { useState, useEffect, useCallback } from 'react';
import apiService from '../services/api';

interface SystemMetrics {
  services: ServiceHealth[];
  server: ServerMetrics;
  alerts: Alert[];
}

interface ServiceHealth {
  name: string;
  status: 'healthy' | 'degraded' | 'down';
  latency: number;
  errorRate: number;
  uptime: number;
}

interface ServerMetrics {
  cpu: number;
  memory: number;
  disk: number;
  network: {
    inbound: number;
    outbound: number;
  };
}

interface Alert {
  id: string;
  severity: 'critical' | 'warning' | 'info';
  message: string;
  timestamp: string;
}

export const useSystemMetrics = () => {
  const [metrics, setMetrics] = useState<SystemMetrics | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadMetrics = useCallback(async () => {
    try {
      setLoading(true);
      setError(null);
      // TODO: Replace with actual API endpoint
      // const response = await apiService.get('/admin/monitoring/metrics');
      const mockMetrics: SystemMetrics = {
        services: [],
        server: {
          cpu: 0,
          memory: 0,
          disk: 0,
          network: { inbound: 0, outbound: 0 },
        },
        alerts: [],
      };
      setMetrics(mockMetrics);
    } catch (err: any) {
      setError(err.message || 'Failed to load metrics');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadMetrics();
    const interval = setInterval(loadMetrics, 30000); // Refresh every 30 seconds
    return () => clearInterval(interval);
  }, [loadMetrics]);

  return {
    metrics,
    loading,
    error,
    loadMetrics,
  };
};

