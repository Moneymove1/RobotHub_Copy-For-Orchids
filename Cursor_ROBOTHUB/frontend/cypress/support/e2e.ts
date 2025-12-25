/// <reference types="cypress" />

// ***********************************************************
// This support file is loaded automatically before every spec file.
// ***********************************************************

import './commands';

// Prevent Cypress from failing on uncaught exceptions from app
Cypress.on('uncaught:exception', (err, runnable) => {
  // Ignore certain errors that don't affect test functionality
  if (err.message.includes('ResizeObserver loop')) {
    return false;
  }
  return true;
});

// Log console errors to Cypress console
Cypress.on('window:before:load', (win) => {
  cy.spy(win.console, 'error').as('consoleError');
  cy.spy(win.console, 'warn').as('consoleWarn');
});

// Preserve auth tokens across tests
beforeEach(() => {
  // Check if we have stored auth tokens
  const accessToken = window.localStorage.getItem('accessToken');
  if (accessToken) {
    cy.window().then((win) => {
      win.localStorage.setItem('accessToken', accessToken);
    });
  }
});

declare global {
  namespace Cypress {
    interface Chainable {
      /**
       * Custom command to login via UI
       */
      login(email?: string, password?: string): Chainable<void>;
      
      /**
       * Custom command to login via API
       */
      loginByApi(email?: string, password?: string): Chainable<void>;
      
      /**
       * Custom command to logout
       */
      logout(): Chainable<void>;
      
      /**
       * Custom command to get element by data-testid
       */
      getByTestId(testId: string): Chainable<JQuery<HTMLElement>>;
      
      /**
       * Custom command to register a new user
       */
      register(email: string, password: string): Chainable<void>;
      
      /**
       * Custom command to wait for API request
       */
      waitForApi(alias: string): Chainable<void>;
    }
  }
}
