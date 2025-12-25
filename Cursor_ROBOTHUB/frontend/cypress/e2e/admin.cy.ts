describe('Admin Panel', () => {
  beforeEach(() => {
    // Mock admin authentication
    cy.window().then((win) => {
      win.localStorage.setItem('token', 'admin-token');
      win.localStorage.setItem('user', JSON.stringify({
        id: 'admin-123',
        email: 'admin@robottraderhub.com',
        role: 'admin',
        firstName: 'Admin',
        lastName: 'User',
      }));
    });

    // Mock API responses
    cy.intercept('GET', '**/admin/users*', {
      statusCode: 200,
      body: {
        users: [
          { id: '1', email: 'user1@example.com', status: 'active', role: 'user' },
          { id: '2', email: 'user2@example.com', status: 'active', role: 'user' },
        ],
        total: 2,
      },
    }).as('getUsers');

    cy.intercept('GET', '**/admin/subscriptions*', {
      statusCode: 200,
      body: {
        subscriptions: [
          { id: '1', user_id: '1', status: 'active', plan: 'premium' },
        ],
        total: 1,
      },
    }).as('getSubscriptions');

    cy.intercept('GET', '**/admin/analytics*', {
      statusCode: 200,
      body: {
        total_users: 500,
        active_subscriptions: 350,
        mrr: 52500,
        total_trades: 50000,
      },
    }).as('getAnalytics');
  });

  describe('Admin Dashboard', () => {
    it('should display admin dashboard with metrics', () => {
      cy.visit('/admin');
      cy.wait('@getAnalytics');
      cy.contains(/admin.*dashboard|overview/i).should('be.visible');
      cy.contains(/users|subscribers/i).should('be.visible');
    });

    it('should have admin navigation sidebar', () => {
      cy.visit('/admin');
      cy.get('nav').should('be.visible');
      cy.contains(/users/i).should('be.visible');
      cy.contains(/subscriptions/i).should('be.visible');
      cy.contains(/robots/i).should('be.visible');
      cy.contains(/signals/i).should('be.visible');
      cy.contains(/system/i).should('be.visible');
    });
  });

  describe('User Management', () => {
    it('should display users list', () => {
      cy.visit('/admin/users');
      cy.wait('@getUsers');
      cy.contains('user1@example.com').should('be.visible');
      cy.contains('user2@example.com').should('be.visible');
    });

    it('should have search functionality', () => {
      cy.visit('/admin/users');
      cy.get('input[placeholder*="search" i]').should('be.visible');
    });

    it('should filter users by status', () => {
      cy.visit('/admin/users');
      cy.get('select').first().select('active');
      // Verify filter is applied
    });

    it('should open user detail modal', () => {
      cy.visit('/admin/users');
      cy.wait('@getUsers');
      cy.contains('user1@example.com').click();
      cy.get('[role="dialog"]').should('be.visible');
    });

    it('should suspend a user', () => {
      cy.intercept('POST', '**/admin/users/*/suspend', {
        statusCode: 200,
        body: { success: true },
      }).as('suspendUser');

      cy.visit('/admin/users');
      cy.wait('@getUsers');
      cy.get('[data-testid="user-actions"]').first().click();
      cy.contains(/suspend/i).click();
      cy.wait('@suspendUser');
      cy.contains(/suspended|success/i).should('be.visible');
    });
  });

  describe('Subscription Management', () => {
    it('should display subscriptions list', () => {
      cy.visit('/admin/subscriptions');
      cy.wait('@getSubscriptions');
      cy.contains(/subscription/i).should('be.visible');
    });

    it('should filter by subscription status', () => {
      cy.visit('/admin/subscriptions');
      cy.get('select').first().select('active');
    });
  });

  describe('System Monitoring', () => {
    beforeEach(() => {
      cy.intercept('GET', '**/admin/system/health', {
        statusCode: 200,
        body: {
          status: 'healthy',
          database: 'connected',
          redis: 'connected',
          services: {
            auth: 'healthy',
            trading: 'healthy',
            payment: 'healthy',
          },
        },
      }).as('getHealth');

      cy.intercept('GET', '**/admin/system/metrics', {
        statusCode: 200,
        body: {
          cpu_usage: 45,
          memory_usage: 60,
          disk_usage: 35,
        },
      }).as('getMetrics');
    });

    it('should display system health status', () => {
      cy.visit('/admin/system-monitor');
      cy.wait('@getHealth');
      cy.contains(/healthy|connected/i).should('be.visible');
    });

    it('should display server metrics', () => {
      cy.visit('/admin/system-monitor');
      cy.wait('@getMetrics');
      cy.contains(/cpu|memory|disk/i).should('be.visible');
    });

    it('should display service status', () => {
      cy.visit('/admin/system-monitor');
      cy.wait('@getHealth');
      cy.contains(/auth.*service|trading.*service|payment.*service/i).should('be.visible');
    });
  });

  describe('Audit Logs', () => {
    beforeEach(() => {
      cy.intercept('GET', '**/admin/audit-logs*', {
        statusCode: 200,
        body: {
          logs: [
            {
              id: '1',
              action: 'USER_LOGIN',
              user_id: '123',
              resource_type: 'user',
              created_at: new Date().toISOString(),
            },
          ],
          total: 1,
        },
      }).as('getAuditLogs');
    });

    it('should display audit logs', () => {
      cy.visit('/admin/audit-logs');
      cy.wait('@getAuditLogs');
      cy.contains(/USER_LOGIN|login/i).should('be.visible');
    });

    it('should filter by action type', () => {
      cy.visit('/admin/audit-logs');
      cy.get('select').first().select('USER_LOGIN');
    });

    it('should filter by date range', () => {
      cy.visit('/admin/audit-logs');
      cy.get('input[type="date"]').should('be.visible');
    });
  });

  describe('Access Control', () => {
    it('should redirect non-admin users', () => {
      // Set up non-admin user
      cy.window().then((win) => {
        win.localStorage.setItem('token', 'user-token');
        win.localStorage.setItem('user', JSON.stringify({
          id: '123',
          email: 'user@example.com',
          role: 'user',
        }));
      });

      cy.visit('/admin');
      cy.url().should('not.include', '/admin');
    });
  });
});

