/**
 * Entitlements Service Client
 * Calls entitlements-service to check user capabilities
 */
import axios, { AxiosInstance } from 'axios';
import { logger } from './logger';

export interface Capabilities {
  scopes: string[];
  limits: Record<string, number>;
}

export class EntitlementsClient {
  private client: AxiosInstance;

  constructor(baseUrl: string) {
    this.client = axios.create({
      baseURL: baseUrl,
      timeout: 5000,
      headers: {
        'Content-Type': 'application/json',
      },
    });
  }

  /**
   * Get user capabilities (scopes and limits)
   */
  async getCapabilities(bearerToken: string): Promise<Capabilities> {
    try {
      const response = await this.client.get('/api/me/capabilities', {
        headers: {
          Authorization: bearerToken,
        },
      });

      return response.data;
    } catch (error: any) {
      logger.error(`Failed to get capabilities: ${error.message}`);

      if (error.response?.status === 401) {
        throw new Error('Unauthorized');
      }

      if (error.response?.status === 403) {
        throw new Error('Forbidden');
      }

      // Return empty capabilities on error (fail closed)
      return {
        scopes: [],
        limits: {},
      };
    }
  }

  /**
   * Check if user has a specific scope
   */
  async hasScope(bearerToken: string, scope: string): Promise<boolean> {
    const capabilities = await this.getCapabilities(bearerToken);
    return capabilities.scopes.includes(scope);
  }

  /**
   * Check if user has any of the specified scopes
   */
  async hasAnyScope(bearerToken: string, scopes: string[]): Promise<boolean> {
    const capabilities = await this.getCapabilities(bearerToken);
    return scopes.some(scope => capabilities.scopes.includes(scope));
  }

  /**
   * Require a scope, throw if not present
   */
  async requireScope(bearerToken: string, scope: string): Promise<void> {
    const hasScope = await this.hasScope(bearerToken, scope);
    if (!hasScope) {
      const error = new Error(`Scope required: ${scope}`) as any;
      error.response = { status: 403, data: { required: scope } };
      throw error;
    }
  }
}

