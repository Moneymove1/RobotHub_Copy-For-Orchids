/// <reference types="cypress" />

describe('Member Dashboard', () => {
  beforeEach(() => {
    cy.loginByApi();
    cy.visit('/dashboard');
  });

  describe('Dashboard Layout', () => {
    it('should display main dashboard components', () => {
      // Stats cards
      cy.get('.ant-statistic').should('have.length.at.least', 3);
      
      // Recent activity section
      cy.contains(/recent|activity|trades/i).should('be.visible');
    });

    it('should display sidebar navigation', () => {
      cy.get('.ant-layout-sider').should('be.visible');
      
      // Check navigation items
      cy.contains('Dashboard').should('be.visible');
      cy.contains('Robot').should('be.visible');
      cy.contains('Signals').should('be.visible');
      cy.contains('Settings').should('be.visible');
    });

    it('should navigate to different pages', () => {
      cy.contains('Robot').click();
      cy.url().should('include', '/robot');
      
      cy.contains('Settings').click();
      cy.url().should('include', '/settings');
      
      cy.contains('Dashboard').click();
      cy.url().should('include', '/dashboard');
    });
  });

  describe('Quick Stats', () => {
    it('should display account balance', () => {
      cy.contains(/balance/i).should('be.visible');
    });

    it('should display equity', () => {
      cy.contains(/equity/i).should('be.visible');
    });

    it('should display profit/loss', () => {
      cy.contains(/profit|p&l/i).should('be.visible');
    });
  });

  describe('Notifications', () => {
    it('should display notification bell', () => {
      cy.get('[data-testid="notification-bell"]').should('be.visible');
    });

    it('should open notifications panel when clicked', () => {
      cy.get('[data-testid="notification-bell"]').click();
      cy.get('.notification-panel, .ant-dropdown').should('be.visible');
    });
  });
});
