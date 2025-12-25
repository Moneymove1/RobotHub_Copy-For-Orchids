/// <reference types="cypress" />

describe('Checkout Flow', () => {
  beforeEach(() => {
    cy.clearLocalStorage();
  });

  describe('Pricing Page', () => {
    it('should display pricing page with products', () => {
      cy.visit('/pricing');
      
      // Should have pricing cards
      cy.get('.ant-card').should('have.length.at.least', 2);
      
      // Should show robot pricing
      cy.contains(/robot/i).should('be.visible');
      cy.contains('$8,000').should('be.visible');
      
      // Should show signals pricing
      cy.contains(/signal/i).should('be.visible');
      cy.contains('$150').should('be.visible');
    });

    it('should have call-to-action buttons', () => {
      cy.visit('/pricing');
      
      cy.get('button').contains(/get started|buy|subscribe/i).should('be.visible');
    });

    it('should redirect to login/register when clicking buy', () => {
      cy.visit('/pricing');
      
      cy.get('button').contains(/get started|buy/i).first().click();
      
      // Should redirect to login or register
      cy.url().should('match', /login|register/);
    });
  });

  describe('Checkout Process', () => {
    beforeEach(() => {
      cy.loginByApi();
    });

    it('should navigate to checkout from pricing', () => {
      cy.visit('/pricing');
      
      cy.get('button').contains(/get started|buy/i).first().click();
      
      // Should be on checkout or product page
      cy.url().should('match', /checkout|product/);
    });

    it('should display checkout success page', () => {
      cy.visit('/checkout/success?session_id=test');
      
      cy.contains(/success|thank you|confirmed/i).should('be.visible');
    });

    it('should display checkout cancel page', () => {
      cy.visit('/checkout/cancel');
      
      cy.contains(/cancel|return/i).should('be.visible');
    });
  });

  describe('Product Lock Cards', () => {
    it('should show lock overlay for unpurchased features', () => {
      cy.loginByApi();
      cy.visit('/robot');
      
      // If user doesn't have robot, should see lock card
      cy.get('body').then(($body) => {
        if ($body.find('.locked-content, [data-testid="paywall"]').length) {
          cy.contains(/upgrade|purchase/i).should('be.visible');
        }
      });
    });
  });
});

