/**
 * Capabilities Hook
 * Check user entitlements and feature access
 */
import { useState, useEffect, useCallback } from 'react';
import { apiService } from '../services/api';
import { useAuth } from './useAuth';

interface Entitlement {
  scope: string;
  expiresAt: string;
}

interface UseCapabilitiesReturn {
  capabilities: string[];
  isLoading: boolean;
  error: string | null;
  hasCapability: (capability: string) => boolean;
  hasAnyCapability: (capabilities: string[]) => boolean;
  hasAllCapabilities: (capabilities: string[]) => boolean;
  refresh: () => Promise<void>;
}

// Feature to capability mapping
const FEATURE_CAPABILITIES: Record<string, string[]> = {
  signals: ['signals', 'vip'],
  robot: ['robot', 'vip'],
  terminal: ['terminal', 'robot', 'vip'],
  community: ['community', 'vip'],
  copyTrading: ['copy_trading', 'vip'],
  analytics: ['signals', 'robot', 'vip'],
};

export const useCapabilities = (): UseCapabilitiesReturn => {
  const { isAuthenticated } = useAuth();
  const [capabilities, setCapabilities] = useState<string[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchCapabilities = useCallback(async () => {
    if (!isAuthenticated) {
      setCapabilities([]);
      setIsLoading(false);
      return;
    }

    setIsLoading(true);
    setError(null);

    try {
      const response = await apiService.get('/user/entitlements');
      const entitlements: Entitlement[] = response.data;

      // Filter active entitlements
      const now = new Date();
      const activeScopes = entitlements
        .filter(ent => new Date(ent.expiresAt) > now)
        .map(ent => ent.scope);

      setCapabilities(activeScopes);
    } catch (err: any) {
      console.error('Failed to fetch capabilities:', err);
      setError(err.message || 'Failed to load capabilities');
      setCapabilities([]);
    } finally {
      setIsLoading(false);
    }
  }, [isAuthenticated]);

  useEffect(() => {
    fetchCapabilities();
  }, [fetchCapabilities]);

  const hasCapability = useCallback((capability: string): boolean => {
    // Get user from localStorage to check role
    const userStr = localStorage.getItem('user');
    if (userStr) {
      try {
        const user = JSON.parse(userStr);
        // Admin has access to everything
        if (user.role === 'admin') {
          return true;
        }
      } catch (e) { }
    }

    // VIP has access to everything
    if (capabilities.includes('vip')) {
      return true;
    }
    return capabilities.includes(capability);
  }, [capabilities]);

  const hasAnyCapability = useCallback((caps: string[]): boolean => {
    return caps.some(cap => hasCapability(cap));
  }, [hasCapability]);

  const hasAllCapabilities = useCallback((caps: string[]): boolean => {
    return caps.every(cap => hasCapability(cap));
  }, [hasCapability]);

  return {
    capabilities,
    isLoading,
    error,
    hasCapability,
    hasAnyCapability,
    hasAllCapabilities,
    refresh: fetchCapabilities,
  };
};

// Helper hook for feature-based access
export const useFeatureAccess = (feature: keyof typeof FEATURE_CAPABILITIES): boolean => {
  const { hasAnyCapability, isLoading } = useCapabilities();

  if (isLoading) return false;

  const requiredCapabilities = FEATURE_CAPABILITIES[feature];
  return hasAnyCapability(requiredCapabilities);
};

export default useCapabilities;
