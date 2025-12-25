/**
 * Terminal Gateway Service
 * 
 * Handles terminal session requests with JWT authentication
 * and entitlement verification before proxying to terminal-service.
 */
import express, { Express, Request, Response, NextFunction } from 'express';
import cors from 'cors';
import { v4 as uuidv4 } from 'uuid';
import { AuthMiddleware, AuthenticatedRequest } from './auth.middleware';
import { EntitlementsClient } from './entitlements.client';
import { TerminalClient } from './terminal.client';
import { logger } from './logger';

// ============================================================================
// CONFIGURATION
// ============================================================================

const PORT = parseInt(process.env.PORT || '8105', 10);
const JWT_SECRET = process.env.JWT_SECRET || 'dev-secret-change-in-production';
const ENTITLEMENTS_URL = process.env.ENTITLEMENTS_URL || 'http://entitlements-service:8006';
const TERMINAL_URL = process.env.TERMINAL_URL || 'http://terminal-service:8011';

// ============================================================================
// EXPRESS APP SETUP
// ============================================================================

const app: Express = express();

// Middleware
app.use(cors());
app.use(express.json());

// Request logging
app.use((req: Request, _res: Response, next: NextFunction) => {
  const requestId = uuidv4();
  (req as any).requestId = requestId;
  logger.info(`[${requestId}] ${req.method} ${req.path}`);
  next();
});

// Clients
const entitlementsClient = new EntitlementsClient(ENTITLEMENTS_URL);
const terminalClient = new TerminalClient(TERMINAL_URL);
const authMiddleware = new AuthMiddleware(JWT_SECRET);

// ============================================================================
// HEALTH CHECK
// ============================================================================

app.get('/health', (_req: Request, res: Response) => {
  res.json({
    status: 'healthy',
    service: 'terminal-gateway',
    timestamp: new Date().toISOString(),
  });
});

// ============================================================================
// TERMINAL ROUTES
// ============================================================================

/**
 * Create a new terminal session
 * Requires: robot OR vip scope
 */
app.post(
  '/api/terminal/session',
  authMiddleware.authenticate.bind(authMiddleware),
  async (req: AuthenticatedRequest, res: Response) => {
    const requestId = (req as any).requestId;
    
    try {
      const user = req.user!;
      const token = req.headers.authorization!;
      
      // Check entitlements
      logger.info(`[${requestId}] Checking entitlements for user ${user.sub}`);
      const capabilities = await entitlementsClient.getCapabilities(token);
      
      // Require robot OR vip scope
      const hasAccess = capabilities.scopes.includes('robot') || 
                        capabilities.scopes.includes('vip');
      
      if (!hasAccess) {
        logger.warn(`[${requestId}] User ${user.sub} lacks terminal access`);
        return res.status(403).json({
          code: 'ENTITLEMENT_REQUIRED',
          message: 'Terminal access requires Robot or VIP subscription',
          required: ['robot', 'vip'],
        });
      }
      
      // Forward to terminal-service
      logger.info(`[${requestId}] Creating session for user ${user.sub}`);
      const session = await terminalClient.createSession(token, req.body);
      
      logger.info(`[${requestId}] Session created: ${session.session_id}`);
      return res.status(201).json(session);
      
    } catch (error: any) {
      logger.error(`[${requestId}] Error creating session: ${error.message}`);
      
      if (error.response?.status === 403) {
        return res.status(403).json({
          code: 'ENTITLEMENT_REQUIRED',
          message: error.response.data?.message || 'Access denied',
        });
      }
      
      return res.status(500).json({
        code: 'INTERNAL_ERROR',
        message: 'Failed to create terminal session',
      });
    }
  }
);

/**
 * End a terminal session
 */
app.post(
  '/api/terminal/session/:sessionId/end',
  authMiddleware.authenticate.bind(authMiddleware),
  async (req: AuthenticatedRequest, res: Response) => {
    const requestId = (req as any).requestId;
    const { sessionId } = req.params;
    
    try {
      const user = req.user!;
      const token = req.headers.authorization!;
      
      // Check entitlements
      const capabilities = await entitlementsClient.getCapabilities(token);
      const hasAccess = capabilities.scopes.includes('robot') || 
                        capabilities.scopes.includes('vip');
      
      if (!hasAccess) {
        return res.status(403).json({
          code: 'ENTITLEMENT_REQUIRED',
          message: 'Terminal access requires Robot or VIP subscription',
        });
      }
      
      // Forward to terminal-service
      logger.info(`[${requestId}] Ending session ${sessionId} for user ${user.sub}`);
      const result = await terminalClient.endSession(token, sessionId);
      
      return res.json(result);
      
    } catch (error: any) {
      logger.error(`[${requestId}] Error ending session: ${error.message}`);
      return res.status(500).json({
        code: 'INTERNAL_ERROR',
        message: 'Failed to end terminal session',
      });
    }
  }
);

/**
 * List active terminal sessions
 */
app.get(
  '/api/terminal/sessions',
  authMiddleware.authenticate.bind(authMiddleware),
  async (req: AuthenticatedRequest, res: Response) => {
    const requestId = (req as any).requestId;
    
    try {
      const token = req.headers.authorization!;
      
      // Check entitlements
      const capabilities = await entitlementsClient.getCapabilities(token);
      const hasAccess = capabilities.scopes.includes('robot') || 
                        capabilities.scopes.includes('vip');
      
      if (!hasAccess) {
        return res.status(403).json({
          code: 'ENTITLEMENT_REQUIRED',
          message: 'Terminal access requires Robot or VIP subscription',
        });
      }
      
      const sessions = await terminalClient.listSessions(token);
      return res.json(sessions);
      
    } catch (error: any) {
      logger.error(`[${requestId}] Error listing sessions: ${error.message}`);
      return res.status(500).json({
        code: 'INTERNAL_ERROR',
        message: 'Failed to list terminal sessions',
      });
    }
  }
);

/**
 * Get handoff token for Guacamole connection
 */
app.post(
  '/api/terminal/session/:sessionId/handoff',
  authMiddleware.authenticate.bind(authMiddleware),
  async (req: AuthenticatedRequest, res: Response) => {
    const requestId = (req as any).requestId;
    const { sessionId } = req.params;
    
    try {
      const token = req.headers.authorization!;
      
      // Check entitlements
      const capabilities = await entitlementsClient.getCapabilities(token);
      const hasAccess = capabilities.scopes.includes('robot') || 
                        capabilities.scopes.includes('vip');
      
      if (!hasAccess) {
        return res.status(403).json({
          code: 'ENTITLEMENT_REQUIRED',
          message: 'Terminal access requires Robot or VIP subscription',
        });
      }
      
      logger.info(`[${requestId}] Getting handoff token for session ${sessionId}`);
      const handoff = await terminalClient.getHandoffToken(token, sessionId);
      
      return res.json(handoff);
      
    } catch (error: any) {
      logger.error(`[${requestId}] Error getting handoff: ${error.message}`);
      return res.status(500).json({
        code: 'INTERNAL_ERROR',
        message: 'Failed to get handoff token',
      });
    }
  }
);

// ============================================================================
// ERROR HANDLING
// ============================================================================

app.use((err: Error, req: Request, res: Response, _next: NextFunction) => {
  const requestId = (req as any).requestId;
  logger.error(`[${requestId}] Unhandled error: ${err.message}`);
  res.status(500).json({
    code: 'INTERNAL_ERROR',
    message: 'An unexpected error occurred',
  });
});

// ============================================================================
// START SERVER
// ============================================================================

app.listen(PORT, '0.0.0.0', () => {
  logger.info(`Terminal Gateway listening on port ${PORT}`);
  logger.info(`- Entitlements URL: ${ENTITLEMENTS_URL}`);
  logger.info(`- Terminal URL: ${TERMINAL_URL}`);
});

export default app;

