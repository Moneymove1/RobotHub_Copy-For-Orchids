/**
 * JWT Authentication Middleware
 */
import { Request, Response, NextFunction } from 'express';
import jwt from 'jsonwebtoken';
import { logger } from './logger';

export interface JwtPayload {
  sub: string;
  email: string;
  role: string;
  iat: number;
  exp: number;
}

export interface AuthenticatedRequest extends Request {
  user?: JwtPayload;
}

export class AuthMiddleware {
  private secret: string;

  constructor(secret: string) {
    this.secret = secret;
  }

  /**
   * Authenticate request using JWT Bearer token
   */
  authenticate(
    req: AuthenticatedRequest,
    res: Response,
    next: NextFunction
  ): void | Response {
    const authHeader = req.headers.authorization;

    if (!authHeader) {
      return res.status(401).json({
        code: 'UNAUTHORIZED',
        message: 'Missing authorization header',
      });
    }

    if (!authHeader.toLowerCase().startsWith('bearer ')) {
      return res.status(401).json({
        code: 'UNAUTHORIZED',
        message: 'Invalid authorization format. Expected: Bearer <token>',
      });
    }

    const token = authHeader.slice(7);

    try {
      const decoded = jwt.verify(token, this.secret, {
        algorithms: ['HS256'],
      }) as JwtPayload;

      // Check expiration
      if (decoded.exp && decoded.exp < Date.now() / 1000) {
        return res.status(401).json({
          code: 'TOKEN_EXPIRED',
          message: 'Token has expired',
        });
      }

      // Attach user to request
      req.user = decoded;
      next();
    } catch (error: any) {
      logger.warn(`JWT verification failed: ${error.message}`);

      if (error.name === 'TokenExpiredError') {
        return res.status(401).json({
          code: 'TOKEN_EXPIRED',
          message: 'Token has expired',
        });
      }

      if (error.name === 'JsonWebTokenError') {
        return res.status(401).json({
          code: 'INVALID_TOKEN',
          message: 'Invalid token',
        });
      }

      return res.status(401).json({
        code: 'UNAUTHORIZED',
        message: 'Authentication failed',
      });
    }
  }

  /**
   * Optional authentication - doesn't fail if no token
   */
  optionalAuth(
    req: AuthenticatedRequest,
    res: Response,
    next: NextFunction
  ): void {
    const authHeader = req.headers.authorization;

    if (!authHeader || !authHeader.toLowerCase().startsWith('bearer ')) {
      return next();
    }

    const token = authHeader.slice(7);

    try {
      const decoded = jwt.verify(token, this.secret, {
        algorithms: ['HS256'],
      }) as JwtPayload;

      req.user = decoded;
    } catch {
      // Ignore errors for optional auth
    }

    next();
  }

  /**
   * Require specific role
   */
  requireRole(...roles: string[]) {
    return (
      req: AuthenticatedRequest,
      res: Response,
      next: NextFunction
    ): void | Response => {
      if (!req.user) {
        return res.status(401).json({
          code: 'UNAUTHORIZED',
          message: 'Authentication required',
        });
      }

      if (!roles.includes(req.user.role)) {
        return res.status(403).json({
          code: 'FORBIDDEN',
          message: `Required role: ${roles.join(' or ')}`,
        });
      }

      next();
    };
  }
}

