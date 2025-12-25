/**
 * Feature Matrix
 * Maps features to required subscription tiers (scopes)
 */

// Plan tiers in order of increasing access
export type PlanTier = 'signals' | 'robot' | 'vip';

// All gated features in the application
export type FeatureKey =
  | 'signals.view'
  | 'signals.alerts'
  | 'robots.view'
  | 'robots.manage'
  | 'robots.create'
  | 'terminal.access'
  | 'copytrading.view'
  | 'copytrading.use'
  | 'community.read'
  | 'community.post'
  | 'analytics.basic'
  | 'analytics.advanced'
  | 'support.priority'
  | 'vip.lounge';

/**
 * Minimum plan required for each feature
 */
export const FEATURE_TO_MIN_PLAN: Record<FeatureKey, PlanTier> = {
  // Signals tier features
  'signals.view': 'signals',
  'signals.alerts': 'signals',
  'community.read': 'signals',
  'analytics.basic': 'signals',
  
  // Robot tier features (includes signals)
  'robots.view': 'robot',
  'robots.manage': 'robot',
  'robots.create': 'robot',
  'terminal.access': 'robot',
  'copytrading.view': 'robot',
  'copytrading.use': 'robot',
  'community.post': 'robot',
  
  // VIP tier features (includes all)
  'analytics.advanced': 'vip',
  'support.priority': 'vip',
  'vip.lounge': 'vip',
};

/**
 * Plan hierarchy - higher index = more access
 */
export const PLAN_ORDER: PlanTier[] = ['signals', 'robot', 'vip'];

/**
 * Get the index/level of a plan
 */
export function getPlanLevel(plan: PlanTier): number {
  return PLAN_ORDER.indexOf(plan);
}

/**
 * Check if user has access to a plan tier based on their scopes
 */
export function hasPlan(minPlan: PlanTier, userScopes: string[]): boolean {
  // VIP always has access to everything
  if (userScopes.includes('vip')) {
    return true;
  }
  
  const minLevel = getPlanLevel(minPlan);
  
  for (const scope of userScopes) {
    const userLevel = getPlanLevel(scope as PlanTier);
    if (userLevel >= 0 && userLevel >= minLevel) {
      return true;
    }
  }
  
  return false;
}

/**
 * Check if user has access to a specific feature
 */
export function hasFeatureAccess(feature: FeatureKey, userScopes: string[]): boolean {
  const minPlan = FEATURE_TO_MIN_PLAN[feature];
  if (!minPlan) {
    // Unknown feature - allow by default (fail open for unknown features)
    return true;
  }
  return hasPlan(minPlan, userScopes);
}

/**
 * Get the required plan for a feature
 */
export function getRequiredPlan(feature: FeatureKey): PlanTier {
  return FEATURE_TO_MIN_PLAN[feature];
}

/**
 * Infer plan tiers from user scopes
 */
export function inferPlansFromScopes(scopes: string[]): PlanTier[] {
  const plans: PlanTier[] = [];
  
  for (const tier of PLAN_ORDER) {
    if (scopes.includes(tier)) {
      plans.push(tier);
    }
  }
  
  return plans;
}

/**
 * Get the highest plan tier from scopes
 */
export function getHighestPlan(scopes: string[]): PlanTier | null {
  const plans = inferPlansFromScopes(scopes);
  if (plans.length === 0) return null;
  
  return plans.reduce((highest, current) => {
    return getPlanLevel(current) > getPlanLevel(highest) ? current : highest;
  });
}

/**
 * Plan display information
 */
export const PLAN_INFO: Record<PlanTier, { name: string; color: string; icon: string }> = {
  signals: {
    name: 'Signals',
    color: '#1890ff',
    icon: 'ThunderboltOutlined',
  },
  robot: {
    name: 'Robot',
    color: '#52c41a',
    icon: 'RobotOutlined',
  },
  vip: {
    name: 'VIP',
    color: '#722ed1',
    icon: 'CrownOutlined',
  },
};

/**
 * Get upgrade path from current scopes
 */
export function getUpgradePath(
  currentScopes: string[],
  targetFeature: FeatureKey
): { from: PlanTier | null; to: PlanTier } {
  const currentPlan = getHighestPlan(currentScopes);
  const targetPlan = getRequiredPlan(targetFeature);
  
  return {
    from: currentPlan,
    to: targetPlan,
  };
}

