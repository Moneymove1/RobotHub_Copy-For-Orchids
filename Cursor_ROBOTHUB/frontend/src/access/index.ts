/**
 * Access Control Module
 * Feature gating and permission checking
 */

export {
  FeatureGate,
  LockedFeatureCard,
  useFeatureAccess,
} from './FeatureGate';

export {
  type PlanTier,
  type FeatureKey,
  FEATURE_TO_MIN_PLAN,
  PLAN_ORDER,
  PLAN_INFO,
  getPlanLevel,
  hasPlan,
  hasFeatureAccess,
  getRequiredPlan,
  inferPlansFromScopes,
  getHighestPlan,
  getUpgradePath,
} from './featureMatrix';

