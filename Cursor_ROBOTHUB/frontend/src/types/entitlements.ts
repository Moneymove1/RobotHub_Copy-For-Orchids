/**
 * Entitlements Type Definitions
 */

export enum EntitlementScope {
  SIGNALS = 'signals',
  ROBOT = 'robot',
  VIP = 'vip',
  COMMUNITY = 'community',
  TERMINAL = 'terminal',
  SANDBOX = 'sandbox',
  ADMIN = 'admin',
}

export interface Entitlement {
  id: string;
  scope: EntitlementScope;
  status: 'active' | 'inactive' | 'revoked' | 'expired';
  source: 'subscription' | 'order' | 'admin_grant';
  source_ref_id?: string;
  starts_at: string;
  ends_at?: string;
  limits_json: Record<string, unknown>;
  created_at: string;
}

export interface Addon {
  id: string;
  type: 'indicator' | 'feature' | 'extra';
  name: string;
  status: 'active' | 'revoked' | 'expired';
  meta_json: Record<string, unknown>;
  created_at: string;
}

export interface UserCapabilities {
  scopes: EntitlementScope[];
  canViewSignals: boolean;
  canUseRobot: boolean;
  canUseTerminal: boolean;
  canAccessCommunity: boolean;
  canAccessSandbox: boolean;
  isAdmin: boolean;
  isVIP: boolean;
  maxRobots: number;
  maxIndicators: number;
  purchasedIndicators: string[];
  limits: Record<string, unknown>;
}

export interface EntitlementsResponse {
  entitlements: Entitlement[];
  addons: Addon[];
  capabilities: UserCapabilities;
}

