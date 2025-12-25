/// <reference types="cypress" />

describe('User Settings', () => {
  beforeEach(() => {
    cy.loginByApi();
    cy.visit('/settings');
  });

  describe('Settings Page Layout', () => {
    it('should display settings tabs', () => {
      cy.get('.ant-tabs').should('be.visible');
      
      // Check for main tabs
      cy.contains('Profile').should('be.visible');
      cy.contains('Security').should('be.visible');
      cy.contains('Notifications').should('be.visible');
    });
  });

  describe('Profile Settings', () => {
    it('should display profile form', () => {
      cy.contains('Profile').click();
      
      cy.get('input[name="email"], input[id*="email"]').should('be.visible');
      cy.get('input[name="first_name"], input[id*="first"]').should('be.visible');
      cy.get('input[name="last_name"], input[id*="last"]').should('be.visible');
    });

    it('should allow updating profile', () => {
      cy.contains('Profile').click();
      
      // Update first name
      cy.get('input[name="first_name"], input[id*="first"]')
        .clear()
        .type('Updated Name');
      
      // Submit form
      cy.contains('button', /save/i).click();
      
      // Should show success message
      cy.contains(/success|updated/i).should('be.visible');
    });
  });

  describe('Security Settings', () => {
    it('should display security options', () => {
      cy.contains('Security').click();
      
      // Password change option
      cy.contains(/password/i).should('be.visible');
      
      // 2FA option
      cy.contains(/two-factor|2fa/i).should('be.visible');
    });

    it('should open 2FA setup modal', () => {
      cy.contains('Security').click();
      cy.contains(/enable 2fa|two-factor/i).click();
      
      // Modal should appear
      cy.get('.ant-modal').should('be.visible');
      cy.contains(/authenticator|qr code/i).should('be.visible');
    });

    it('should show password change modal', () => {
      cy.contains('Security').click();
      cy.contains(/change password/i).click();
      
      cy.get('.ant-modal').should('be.visible');
      cy.get('input[type="password"]').should('have.length.at.least', 2);
    });
  });

  describe('Notification Settings', () => {
    it('should display notification toggles', () => {
      cy.contains('Notifications').click();
      
      cy.get('.ant-switch').should('have.length.at.least', 2);
    });

    it('should toggle notification settings', () => {
      cy.contains('Notifications').click();
      
      // Click a switch
      cy.get('.ant-switch').first().click();
      
      // Save
      cy.contains('button', /save/i).click();
      
      cy.contains(/success|saved/i).should('be.visible');
    });
  });

  describe('Trading Accounts', () => {
    it('should display trading accounts tab', () => {
      cy.contains(/trading accounts|connected/i).click();
      
      // Should show connect button or list of accounts
      cy.contains(/connect|add/i).should('be.visible');
    });
  });
});

