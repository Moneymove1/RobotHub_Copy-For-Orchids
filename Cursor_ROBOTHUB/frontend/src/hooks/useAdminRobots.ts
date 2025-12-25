import { useState, useEffect, useCallback } from 'react';
import apiService from '../services/api';
import { Robot } from '../types';

interface UseAdminRobotsFilters {
  status?: string;
  page?: number;
  limit?: number;
}

interface UseAdminRobotsReturn {
  robots: Robot[];
  loading: boolean;
  error: string | null;
  total: number;
  loadRobots: (filters?: UseAdminRobotsFilters) => Promise<void>;
}

export const useAdminRobots = (): UseAdminRobotsReturn => {
  const [robots, setRobots] = useState<Robot[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [total, setTotal] = useState(0);

  const loadRobots = useCallback(async (filters: UseAdminRobotsFilters = {}) => {
    try {
      setLoading(true);
      setError(null);
      // TODO: Replace with actual admin API endpoint
      // const response = await apiService.get('/admin/robots', { params: filters });
      // Mock data for now
      const mockRobots: Robot[] = [];
      setRobots(mockRobots);
      setTotal(mockRobots.length);
    } catch (err: any) {
      setError(err.message || 'Failed to load robots');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadRobots();
  }, [loadRobots]);

  return {
    robots,
    loading,
    error,
    total,
    loadRobots,
  };
};

