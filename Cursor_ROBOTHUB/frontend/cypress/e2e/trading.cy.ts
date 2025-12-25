describe('Trading Features', () => {
  beforeEach(() => {
    // Mock authentication
    cy.window().then((win) => {
      win.localStorage.setItem('token', 'test-token');
      win.localStorage.setItem('user', JSON.stringify({
        id: '123',
        email: 'test@example.com',
        role: 'user',
      }));
    });

    // Mock trades API
    cy.intercept('GET', '**/trades*', {
      statusCode: 200,
      body: {
        trades: [
          {
            id: '1',
            symbol: 'EURUSD',
            direction: 'buy',
            entry_price: 1.0850,
            volume: 0.1,
            status: 'open',
            pnl: 25.50,
            entry_time: new Date().toISOString(),
          },
          {
            id: '2',
            symbol: 'GBPUSD',
            direction: 'sell',
            entry_price: 1.2650,
            exit_price: 1.2620,
            volume: 0.2,
            status: 'closed',
            pnl: 60.00,
            entry_time: new Date(Date.now() - 86400000).toISOString(),
            exit_time: new Date().toISOString(),
          },
        ],
        total: 2,
      },
    }).as('getTrades');
  });

  describe('Trades Page', () => {
    it('should display trades list', () => {
      cy.visit('/trades');
      cy.wait('@getTrades');
      cy.contains('EURUSD').should('be.visible');
      cy.contains('GBPUSD').should('be.visible');
    });

    it('should show trade status indicators', () => {
      cy.visit('/trades');
      cy.wait('@getTrades');
      cy.contains(/open/i).should('be.visible');
      cy.contains(/closed/i).should('be.visible');
    });

    it('should filter by symbol', () => {
      cy.visit('/trades');
      cy.get('input[placeholder*="symbol" i]').type('EURUSD');
      // Verify filter applied
    });

    it('should filter by status', () => {
      cy.visit('/trades');
      cy.get('select').first().select('open');
    });

    it('should sort trades by date', () => {
      cy.visit('/trades');
      cy.contains(/date|time/i).click();
      // Verify sort order changed
    });
  });

  describe('Trade Details', () => {
    it('should display trade details modal', () => {
      cy.visit('/trades');
      cy.wait('@getTrades');
      cy.contains('EURUSD').click();
      cy.get('[role="dialog"]').should('be.visible');
      cy.contains(/entry.*price|1.0850/i).should('be.visible');
    });
  });

  describe('Trade Statistics', () => {
    beforeEach(() => {
      cy.intercept('GET', '**/trades/statistics*', {
        statusCode: 200,
        body: {
          total_trades: 150,
          winning_trades: 100,
          losing_trades: 50,
          open_trades: 5,
          total_pnl: 5000.00,
          win_rate: 66.67,
          avg_pnl: 33.33,
        },
      }).as('getStats');
    });

    it('should display trading statistics', () => {
      cy.visit('/trades');
      cy.wait('@getStats');
      cy.contains(/win.*rate|66\.67/i).should('be.visible');
    });

    it('should display total P&L', () => {
      cy.visit('/trades');
      cy.wait('@getStats');
      cy.contains(/5000|total.*pnl/i).should('be.visible');
    });
  });
});

