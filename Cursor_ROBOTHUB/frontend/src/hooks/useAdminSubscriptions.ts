import { useState, useEffect, useCallback } from 'react';
import apiService from '../services/api';
import { Subscription } from '../types';

interface UseAdminSubscriptionsFilters {
  status?: string;
  productType?: string;
  page?: number;
  limit?: number;
}

interface UseAdminSubscriptionsReturn {
  subscriptions: Subscription[];
  loading: boolean;
  error: string | null;
  total: number;
  loadSubscriptions: (filters?: UseAdminSubscriptionsFilters) => Promise<void>;
}

export const useAdminSubscriptions = (): UseAdminSubscriptionsReturn => {
  const [subscriptions, setSubscriptions] = useState<Subscription[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [total, setTotal] = useState(0);

  const loadSubscriptions = useCallback(async (filters: UseAdminSubscriptionsFilters = {}) => {
    try {
      setLoading(true);
      setError(null);
      // TODO: Replace with actual admin API endpoint
      // const response = await apiService.get('/admin/subscriptions', { params: filters });
      // Mock data for now
      const mockSubscriptions: Subscription[] = [];
      setSubscriptions(mockSubscriptions);
      setTotal(mockSubscriptions.length);
    } catch (err: any) {
      setError(err.message || 'Failed to load subscriptions');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadSubscriptions();
  }, [loadSubscriptions]);

  return {
    subscriptions,
    loading,
    error,
    total,
    loadSubscriptions,
  };
};

