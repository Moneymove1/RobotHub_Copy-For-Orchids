/**
 * Terminal Service Client
 * Proxies requests to the terminal-service (FastAPI)
 */
import axios, { AxiosInstance } from 'axios';
import { logger } from './logger';

export interface TerminalSession {
  session_id: string;
  user_id: string;
  status: 'creating' | 'active' | 'disconnected' | 'terminated';
  instance_id?: string;
  connection_url?: string;
  created_at: string;
  last_activity?: string;
}

export interface HandoffToken {
  token: string;
  expires_at: string;
  connection_params: {
    hostname: string;
    port: number;
    protocol: string;
  };
}

export class TerminalClient {
  private client: AxiosInstance;

  constructor(baseUrl: string) {
    this.client = axios.create({
      baseURL: baseUrl,
      timeout: 15000,
      headers: {
        'Content-Type': 'application/json',
      },
    });
  }

  /**
   * Create a new terminal session
   */
  async createSession(
    bearerToken: string,
    body: Record<string, unknown> = {}
  ): Promise<TerminalSession> {
    try {
      const response = await this.client.post('/api/terminal/session', body, {
        headers: {
          Authorization: bearerToken,
        },
      });

      return response.data;
    } catch (error: any) {
      logger.error(`Failed to create session: ${error.message}`);
      throw error;
    }
  }

  /**
   * End a terminal session
   */
  async endSession(
    bearerToken: string,
    sessionId: string
  ): Promise<{ ok: boolean; message: string }> {
    try {
      const response = await this.client.post(
        `/api/terminal/session/${sessionId}/end`,
        {},
        {
          headers: {
            Authorization: bearerToken,
          },
        }
      );

      return response.data;
    } catch (error: any) {
      logger.error(`Failed to end session: ${error.message}`);
      throw error;
    }
  }

  /**
   * List active terminal sessions for user
   */
  async listSessions(bearerToken: string): Promise<TerminalSession[]> {
    try {
      const response = await this.client.get('/api/terminal/sessions', {
        headers: {
          Authorization: bearerToken,
        },
      });

      return response.data;
    } catch (error: any) {
      logger.error(`Failed to list sessions: ${error.message}`);
      throw error;
    }
  }

  /**
   * Get handoff token for Guacamole connection
   */
  async getHandoffToken(
    bearerToken: string,
    sessionId: string
  ): Promise<HandoffToken> {
    try {
      const response = await this.client.post(
        `/api/terminal/session/${sessionId}/handoff`,
        {},
        {
          headers: {
            Authorization: bearerToken,
          },
        }
      );

      return response.data;
    } catch (error: any) {
      logger.error(`Failed to get handoff token: ${error.message}`);
      throw error;
    }
  }

  /**
   * Health check for terminal service
   */
  async healthCheck(): Promise<boolean> {
    try {
      const response = await this.client.get('/health', {
        timeout: 2000,
      });
      return response.status === 200;
    } catch {
      return false;
    }
  }
}

