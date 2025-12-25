/// <reference types="cypress" />

// ***********************************************
// Custom commands for RobotTraderHub E2E testing
// ***********************************************

/**
 * Login via UI
 */
Cypress.Commands.add('login', (email?: string, password?: string) => {
  const userEmail = email || Cypress.env('testUserEmail');
  const userPassword = password || Cypress.env('testUserPassword');
  
  cy.visit('/login');
  
  cy.get('input[type="email"]').clear().type(userEmail);
  cy.get('input[type="password"]').clear().type(userPassword);
  cy.get('button[type="submit"]').click();
  
  // Wait for redirect to dashboard
  cy.url().should('include', '/dashboard');
});

/**
 * Login via API (faster for test setup)
 */
Cypress.Commands.add('loginByApi', (email?: string, password?: string) => {
  const userEmail = email || Cypress.env('testUserEmail');
  const userPassword = password || Cypress.env('testUserPassword');
  const apiUrl = Cypress.env('apiUrl');
  
  cy.request({
    method: 'POST',
    url: `${apiUrl}/api/auth/login`,
    body: {
      email: userEmail,
      password: userPassword,
    },
  }).then((response) => {
    expect(response.status).to.eq(200);
    
    const { access_token, refresh_token } = response.body;
    
    window.localStorage.setItem('accessToken', access_token);
    window.localStorage.setItem('refreshToken', refresh_token);
  });
});

/**
 * Logout
 */
Cypress.Commands.add('logout', () => {
  cy.window().then((win) => {
    win.localStorage.removeItem('accessToken');
    win.localStorage.removeItem('refreshToken');
  });
  cy.visit('/');
});

/**
 * Get element by data-testid attribute
 */
Cypress.Commands.add('getByTestId', (testId: string) => {
  return cy.get(`[data-testid="${testId}"]`);
});

/**
 * Register a new user
 */
Cypress.Commands.add('register', (email: string, password: string) => {
  cy.visit('/register');
  
  cy.get('input[name="email"]').type(email);
  cy.get('input[name="password"]').type(password);
  cy.get('input[name="confirmPassword"]').type(password);
  cy.get('input[name="firstName"]').type('Test');
  cy.get('input[name="lastName"]').type('User');
  cy.get('input[type="checkbox"]').check();
  cy.get('button[type="submit"]').click();
  
  // Wait for redirect
  cy.url().should('not.include', '/register');
});

/**
 * Wait for API request to complete
 */
Cypress.Commands.add('waitForApi', (alias: string) => {
  cy.wait(`@${alias}`);
});

export {};
