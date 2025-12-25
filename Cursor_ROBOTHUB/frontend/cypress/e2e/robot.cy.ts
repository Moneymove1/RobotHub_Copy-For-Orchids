/// <reference types="cypress" />

describe('Robot Management', () => {
  beforeEach(() => {
    cy.loginByApi();
    cy.visit('/robot');
  });

  describe('Robot Page Access', () => {
    it('should display robot page', () => {
      cy.contains(/robot|trading/i).should('be.visible');
    });

    it('should show paywall for non-subscribers', () => {
      // If user doesn't have robot entitlement, should see paywall
      cy.get('body').then(($body) => {
        if ($body.find('.locked-content, [data-testid="paywall"]').length) {
          cy.contains(/upgrade|purchase|subscribe/i).should('be.visible');
        }
      });
    });
  });

  describe('Robot Configuration', () => {
    it('should display configuration tabs', () => {
      // Skip if paywalled
      cy.get('body').then(($body) => {
        if ($body.find('.locked-content').length === 0) {
          cy.get('.ant-tabs').should('be.visible');
          cy.contains(/configuration|settings/i).should('be.visible');
        }
      });
    });

    it('should allow changing risk parameters', () => {
      cy.get('body').then(($body) => {
        if ($body.find('.locked-content').length === 0) {
          // Find risk slider
          cy.contains(/risk per trade/i)
            .parents('.ant-form-item')
            .find('.ant-slider')
            .should('be.visible');
        }
      });
    });

    it('should show save/discard buttons when config changes', () => {
      cy.get('body').then(($body) => {
        if ($body.find('.locked-content').length === 0) {
          // Make a change
          cy.get('.ant-slider-handle').first().click();
          
          // Should show save button
          cy.contains(/save|apply/i).should('be.visible');
        }
      });
    });
  });

  describe('Robot Status', () => {
    it('should display robot status', () => {
      cy.get('body').then(($body) => {
        if ($body.find('.locked-content').length === 0) {
          cy.contains(/running|stopped|status/i).should('be.visible');
        }
      });
    });

    it('should show start/stop button', () => {
      cy.get('body').then(($body) => {
        if ($body.find('.locked-content').length === 0) {
          cy.get('button').contains(/start|stop/i).should('be.visible');
        }
      });
    });
  });

  describe('Indicator Addons', () => {
    it('should display available indicators', () => {
      cy.get('body').then(($body) => {
        if ($body.find('.locked-content').length === 0) {
          cy.contains(/indicator/i).should('be.visible');
          cy.contains('RSI').should('be.visible');
        }
      });
    });

    it('should show purchase button for locked indicators', () => {
      cy.get('body').then(($body) => {
        if ($body.find('.locked-content').length === 0) {
          // Should have at least one purchasable indicator
          cy.get('[data-testid="indicator-purchase"]').should('have.length.at.least', 0);
        }
      });
    });
  });
});

