/**
 * Tests for Feature Matrix
 */
import { describe, it, expect } from 'vitest';
import {
  hasPlan,
  hasFeatureAccess,
  getRequiredPlan,
  inferPlansFromScopes,
  getHighestPlan,
  getPlanLevel,
  getUpgradePath,
} from './featureMatrix';

describe('featureMatrix', () => {
  describe('getPlanLevel', () => {
    it('returns correct level for signals', () => {
      expect(getPlanLevel('signals')).toBe(0);
    });

    it('returns correct level for robot', () => {
      expect(getPlanLevel('robot')).toBe(1);
    });

    it('returns correct level for vip', () => {
      expect(getPlanLevel('vip')).toBe(2);
    });
  });

  describe('hasPlan', () => {
    it('signals user has access to signals tier', () => {
      expect(hasPlan('signals', ['signals'])).toBe(true);
    });

    it('signals user does not have access to robot tier', () => {
      expect(hasPlan('robot', ['signals'])).toBe(false);
    });

    it('robot user has access to signals tier', () => {
      expect(hasPlan('signals', ['robot'])).toBe(true);
    });

    it('robot user has access to robot tier', () => {
      expect(hasPlan('robot', ['robot'])).toBe(true);
    });

    it('robot user does not have access to vip tier', () => {
      expect(hasPlan('vip', ['robot'])).toBe(false);
    });

    it('vip user has access to all tiers', () => {
      expect(hasPlan('signals', ['vip'])).toBe(true);
      expect(hasPlan('robot', ['vip'])).toBe(true);
      expect(hasPlan('vip', ['vip'])).toBe(true);
    });

    it('user with no scopes has no access', () => {
      expect(hasPlan('signals', [])).toBe(false);
      expect(hasPlan('robot', [])).toBe(false);
      expect(hasPlan('vip', [])).toBe(false);
    });

    it('user with multiple scopes has combined access', () => {
      expect(hasPlan('signals', ['signals', 'robot'])).toBe(true);
      expect(hasPlan('robot', ['signals', 'robot'])).toBe(true);
    });
  });

  describe('hasFeatureAccess', () => {
    describe('signals tier features', () => {
      it('signals user can view signals', () => {
        expect(hasFeatureAccess('signals.view', ['signals'])).toBe(true);
      });

      it('signals user can read community', () => {
        expect(hasFeatureAccess('community.read', ['signals'])).toBe(true);
      });

      it('signals user cannot view robots', () => {
        expect(hasFeatureAccess('robots.view', ['signals'])).toBe(false);
      });

      it('signals user cannot access terminal', () => {
        expect(hasFeatureAccess('terminal.access', ['signals'])).toBe(false);
      });
    });

    describe('robot tier features', () => {
      it('robot user can view robots', () => {
        expect(hasFeatureAccess('robots.view', ['robot'])).toBe(true);
      });

      it('robot user can manage robots', () => {
        expect(hasFeatureAccess('robots.manage', ['robot'])).toBe(true);
      });

      it('robot user can access terminal', () => {
        expect(hasFeatureAccess('terminal.access', ['robot'])).toBe(true);
      });

      it('robot user can use copy trading', () => {
        expect(hasFeatureAccess('copytrading.use', ['robot'])).toBe(true);
      });

      it('robot user can post in community', () => {
        expect(hasFeatureAccess('community.post', ['robot'])).toBe(true);
      });

      it('robot user can also access signals features', () => {
        expect(hasFeatureAccess('signals.view', ['robot'])).toBe(true);
        expect(hasFeatureAccess('community.read', ['robot'])).toBe(true);
      });

      it('robot user cannot access vip features', () => {
        expect(hasFeatureAccess('vip.lounge', ['robot'])).toBe(false);
        expect(hasFeatureAccess('analytics.advanced', ['robot'])).toBe(false);
      });
    });

    describe('vip tier features', () => {
      it('vip user can access everything', () => {
        expect(hasFeatureAccess('signals.view', ['vip'])).toBe(true);
        expect(hasFeatureAccess('robots.view', ['vip'])).toBe(true);
        expect(hasFeatureAccess('terminal.access', ['vip'])).toBe(true);
        expect(hasFeatureAccess('vip.lounge', ['vip'])).toBe(true);
        expect(hasFeatureAccess('analytics.advanced', ['vip'])).toBe(true);
      });
    });

    describe('no scopes', () => {
      it('user with no scopes has no access to protected features', () => {
        expect(hasFeatureAccess('signals.view', [])).toBe(false);
        expect(hasFeatureAccess('robots.view', [])).toBe(false);
        expect(hasFeatureAccess('terminal.access', [])).toBe(false);
      });
    });
  });

  describe('getRequiredPlan', () => {
    it('returns signals for signals features', () => {
      expect(getRequiredPlan('signals.view')).toBe('signals');
      expect(getRequiredPlan('community.read')).toBe('signals');
    });

    it('returns robot for robot features', () => {
      expect(getRequiredPlan('robots.view')).toBe('robot');
      expect(getRequiredPlan('terminal.access')).toBe('robot');
    });

    it('returns vip for vip features', () => {
      expect(getRequiredPlan('vip.lounge')).toBe('vip');
      expect(getRequiredPlan('analytics.advanced')).toBe('vip');
    });
  });

  describe('inferPlansFromScopes', () => {
    it('returns empty array for no scopes', () => {
      expect(inferPlansFromScopes([])).toEqual([]);
    });

    it('returns signals for signals scope', () => {
      expect(inferPlansFromScopes(['signals'])).toEqual(['signals']);
    });

    it('returns robot for robot scope', () => {
      expect(inferPlansFromScopes(['robot'])).toEqual(['robot']);
    });

    it('returns all matching plans', () => {
      expect(inferPlansFromScopes(['signals', 'robot', 'vip'])).toEqual([
        'signals',
        'robot',
        'vip',
      ]);
    });

    it('ignores non-plan scopes', () => {
      expect(inferPlansFromScopes(['signals', 'community', 'other'])).toEqual([
        'signals',
      ]);
    });
  });

  describe('getHighestPlan', () => {
    it('returns null for no scopes', () => {
      expect(getHighestPlan([])).toBeNull();
    });

    it('returns signals for signals only', () => {
      expect(getHighestPlan(['signals'])).toBe('signals');
    });

    it('returns robot for robot only', () => {
      expect(getHighestPlan(['robot'])).toBe('robot');
    });

    it('returns vip for vip', () => {
      expect(getHighestPlan(['vip'])).toBe('vip');
    });

    it('returns highest when multiple', () => {
      expect(getHighestPlan(['signals', 'robot'])).toBe('robot');
      expect(getHighestPlan(['signals', 'robot', 'vip'])).toBe('vip');
    });
  });

  describe('getUpgradePath', () => {
    it('shows upgrade from signals to robot', () => {
      const path = getUpgradePath(['signals'], 'robots.view');
      expect(path).toEqual({ from: 'signals', to: 'robot' });
    });

    it('shows upgrade from robot to vip', () => {
      const path = getUpgradePath(['robot'], 'vip.lounge');
      expect(path).toEqual({ from: 'robot', to: 'vip' });
    });

    it('shows no current plan', () => {
      const path = getUpgradePath([], 'signals.view');
      expect(path).toEqual({ from: null, to: 'signals' });
    });
  });
});

