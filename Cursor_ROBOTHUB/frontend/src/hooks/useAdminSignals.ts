import { useState, useEffect, useCallback } from 'react';
import apiService from '../services/api';
import { Signal } from '../types';

interface UseAdminSignalsFilters {
  symbol?: string;
  signalType?: string;
  page?: number;
  limit?: number;
}

interface UseAdminSignalsReturn {
  signals: Signal[];
  loading: boolean;
  error: string | null;
  total: number;
  loadSignals: (filters?: UseAdminSignalsFilters) => Promise<void>;
}

export const useAdminSignals = (): UseAdminSignalsReturn => {
  const [signals, setSignals] = useState<Signal[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [total, setTotal] = useState(0);

  const loadSignals = useCallback(async (filters: UseAdminSignalsFilters = {}) => {
    try {
      setLoading(true);
      setError(null);
      // TODO: Replace with actual admin API endpoint
      // const response = await apiService.get('/admin/signals', { params: filters });
      // Mock data for now
      const mockSignals: Signal[] = [];
      setSignals(mockSignals);
      setTotal(mockSignals.length);
    } catch (err: any) {
      setError(err.message || 'Failed to load signals');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadSignals();
  }, [loadSignals]);

  return {
    signals,
    loading,
    error,
    total,
    loadSignals,
  };
};

