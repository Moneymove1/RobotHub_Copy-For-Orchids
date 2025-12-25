/// <reference types="cypress" />

describe('Authentication Flow', () => {
  beforeEach(() => {
    cy.clearLocalStorage();
  });

  describe('Login', () => {
    it('should display login page', () => {
      cy.visit('/login');
      cy.contains('Sign In').should('be.visible');
      cy.get('input[type="email"]').should('be.visible');
      cy.get('input[type="password"]').should('be.visible');
    });

    it('should show error for invalid credentials', () => {
      cy.visit('/login');
      cy.get('input[type="email"]').type('invalid@email.com');
      cy.get('input[type="password"]').type('wrongpassword');
      cy.get('button[type="submit"]').click();
      
      // Should show error message
      cy.contains(/invalid|incorrect|error/i).should('be.visible');
    });

    it('should login successfully with valid credentials', () => {
      cy.login();
      
      // Should be on dashboard
      cy.url().should('include', '/dashboard');
      
      // Should see welcome message or dashboard elements
      cy.contains(/dashboard|welcome/i).should('be.visible');
    });

    it('should persist login state after refresh', () => {
      cy.login();
      cy.reload();
      
      // Should still be logged in
      cy.url().should('include', '/dashboard');
    });
  });

  describe('Logout', () => {
    it('should logout successfully', () => {
      cy.login();
      
      // Find and click logout button/link
      cy.get('[data-testid="user-menu"]').click();
      cy.contains('Logout').click();
      
      // Should be redirected to home or login
      cy.url().should('not.include', '/dashboard');
    });
  });

  describe('Protected Routes', () => {
    it('should redirect to login when accessing protected route while logged out', () => {
      cy.visit('/dashboard');
      
      // Should redirect to login
      cy.url().should('include', '/login');
    });

    it('should allow access to protected routes when logged in', () => {
      cy.loginByApi();
      cy.visit('/dashboard');
      
      // Should not redirect
      cy.url().should('include', '/dashboard');
    });
  });

  describe('Password Reset', () => {
    it('should show password reset form', () => {
      cy.visit('/login');
      cy.contains(/forgot password/i).click();
      
      cy.url().should('include', '/reset-password');
      cy.get('input[type="email"]').should('be.visible');
    });
  });
});
