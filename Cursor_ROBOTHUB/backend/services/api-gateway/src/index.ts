/**
 * API Gateway - Main Entry Point
 * Routes requests to appropriate microservices
 */
import express from 'express';
import cors from 'cors';
import helmet from 'helmet';
import rateLimit from 'express-rate-limit';
import { createProxyMiddleware } from 'http-proxy-middleware';
import dotenv from 'dotenv';

dotenv.config();

const app = express();
const PORT = process.env.PORT || 3000;

// Middleware
app.use(helmet({
  contentSecurityPolicy: {
    directives: {
      defaultSrc: ["'self'"],
      styleSrc: ["'self'", "'unsafe-inline'"],
      scriptSrc: ["'self'"],
      imgSrc: ["'self'", "data:", "https:"],
    },
  },
  crossOriginEmbedderPolicy: false,
  crossOriginResourcePolicy: { policy: "cross-origin" },
}));

// CORS configuration
const allowedOrigins = process.env.ALLOWED_ORIGINS?.split(',').filter(Boolean) || [];
app.use(cors({
  origin: (origin, callback) => {
    // Allow requests with no origin (mobile apps, Postman, etc.)
    if (!origin) return callback(null, true);
    
    if (allowedOrigins.length === 0 || allowedOrigins.includes(origin)) {
      callback(null, true);
    } else {
      callback(new Error('Not allowed by CORS'));
    }
  },
  credentials: true,
  methods: ['GET', 'POST', 'PUT', 'DELETE', 'OPTIONS', 'PATCH'],
  allowedHeaders: ['Content-Type', 'Authorization', 'X-Requested-With'],
  exposedHeaders: ['X-Request-ID', 'X-RateLimit-Remaining'],
  maxAge: 86400, // 24 hours
}));

app.use(express.json());
app.use(express.urlencoded({ extended: true }));

// Rate limiting
const limiter = rateLimit({
  windowMs: 15 * 60 * 1000, // 15 minutes
  max: 100, // limit each IP to 100 requests per windowMs
  message: 'Too many requests from this IP, please try again later.'
});

app.use('/api/', limiter);

// Health check
app.get('/health', (req, res) => {
  res.json({ status: 'healthy', service: 'api-gateway' });
});

// Service proxies
const services = {
  auth: process.env.AUTH_SERVICE_URL || 'http://auth-service:3001',
  user: process.env.USER_SERVICE_URL || 'http://user-service:3002',
  trading: process.env.TRADING_SERVICE_URL || 'http://trading-service:3003',
  robot: process.env.ROBOT_SERVICE_URL || 'http://robot-execution-service:3004',
  signal: process.env.SIGNAL_SERVICE_URL || 'http://signal-service:3005',
  payment: process.env.PAYMENT_SERVICE_URL || 'http://payment-service:3006',
  mt5: process.env.MT5_SERVICE_URL || 'http://mt5-bridge-service:3007',
  notification: process.env.NOTIFICATION_SERVICE_URL || 'http://notification-service:3008',
  analytics: process.env.ANALYTICS_SERVICE_URL || 'http://analytics-service:3009',
  compliance: process.env.COMPLIANCE_SERVICE_URL || 'http://compliance-service:3010',
};

// Auth service routes
app.use('/api/auth', createProxyMiddleware({
  target: services.auth,
  changeOrigin: true,
  pathRewrite: { '^/api/auth': '' },
  onError: (err, req, res) => {
    console.error('Auth service error:', err);
    res.status(503).json({ error: 'Auth service unavailable' });
  }
}));

// User service routes
app.use('/api/users', createProxyMiddleware({
  target: services.user,
  changeOrigin: true,
  pathRewrite: { '^/api/users': '' },
  onError: (err, req, res) => {
    console.error('User service error:', err);
    res.status(503).json({ error: 'User service unavailable' });
  }
}));

// Trading service routes
app.use('/api/trades', createProxyMiddleware({
  target: services.trading,
  changeOrigin: true,
  pathRewrite: { '^/api/trades': '' },
  onError: (err, req, res) => {
    console.error('Trading service error:', err);
    res.status(503).json({ error: 'Trading service unavailable' });
  }
}));

// Robot service routes
app.use('/api/robots', createProxyMiddleware({
  target: services.robot,
  changeOrigin: true,
  pathRewrite: { '^/api/robots': '' },
  onError: (err, req, res) => {
    console.error('Robot service error:', err);
    res.status(503).json({ error: 'Robot service unavailable' });
  }
}));

// Signal service routes
app.use('/api/signals', createProxyMiddleware({
  target: services.signal,
  changeOrigin: true,
  pathRewrite: { '^/api/signals': '' },
  onError: (err, req, res) => {
    console.error('Signal service error:', err);
    res.status(503).json({ error: 'Signal service unavailable' });
  }
}));

// Payment service routes
app.use('/api/payments', createProxyMiddleware({
  target: services.payment,
  changeOrigin: true,
  pathRewrite: { '^/api/payments': '' },
  onError: (err, req, res) => {
    console.error('Payment service error:', err);
    res.status(503).json({ error: 'Payment service unavailable' });
  }
}));

// MT5 service routes
app.use('/api/mt5', createProxyMiddleware({
  target: services.mt5,
  changeOrigin: true,
  pathRewrite: { '^/api/mt5': '' },
  onError: (err, req, res) => {
    console.error('MT5 service error:', err);
    res.status(503).json({ error: 'MT5 service unavailable' });
  }
}));

// Notification service routes
app.use('/api/notifications', createProxyMiddleware({
  target: services.notification,
  changeOrigin: true,
  pathRewrite: { '^/api/notifications': '' },
  onError: (err, req, res) => {
    console.error('Notification service error:', err);
    res.status(503).json({ error: 'Notification service unavailable' });
  }
}));

// Analytics service routes
app.use('/api/analytics', createProxyMiddleware({
  target: services.analytics,
  changeOrigin: true,
  pathRewrite: { '^/api/analytics': '' },
  onError: (err, req, res) => {
    console.error('Analytics service error:', err);
    res.status(503).json({ error: 'Analytics service unavailable' });
  }
}));

// Compliance service routes
app.use('/api/compliance', createProxyMiddleware({
  target: services.compliance,
  changeOrigin: true,
  pathRewrite: { '^/api/compliance': '' },
  onError: (err, req, res) => {
    console.error('Compliance service error:', err);
    res.status(503).json({ error: 'Compliance service unavailable' });
  }
}));

// Admin routes - proxy to respective services
app.use('/api/admin/users', createProxyMiddleware({
  target: services.user,
  changeOrigin: true,
  pathRewrite: { '^/api/admin/users': '/admin/users' },
  onError: (err, req, res) => {
    console.error('Admin users service error:', err);
    res.status(503).json({ error: 'Service unavailable' });
  }
}));

app.use('/api/admin/payments', createProxyMiddleware({
  target: services.payment,
  changeOrigin: true,
  pathRewrite: { '^/api/admin/payments': '/admin/payments' },
  onError: (err, req, res) => {
    console.error('Admin payments service error:', err);
    res.status(503).json({ error: 'Service unavailable' });
  }
}));

app.use('/api/admin/robots', createProxyMiddleware({
  target: services.robot,
  changeOrigin: true,
  pathRewrite: { '^/api/admin/robots': '/admin/robots' },
  onError: (err, req, res) => {
    console.error('Admin robots service error:', err);
    res.status(503).json({ error: 'Service unavailable' });
  }
}));

app.use('/api/admin/analytics', createProxyMiddleware({
  target: services.analytics,
  changeOrigin: true,
  pathRewrite: { '^/api/admin/analytics': '/admin/analytics' },
  onError: (err, req, res) => {
    console.error('Admin analytics service error:', err);
    res.status(503).json({ error: 'Service unavailable' });
  }
}));

// 404 handler
app.use((req, res) => {
  res.status(404).json({ error: 'Route not found' });
});

// Error handler
app.use((err: Error, req: express.Request, res: express.Response, next: express.NextFunction) => {
  console.error('Error:', err);
  res.status(500).json({ error: 'Internal server error' });
});

app.listen(PORT, () => {
  console.log(`API Gateway running on port ${PORT}`);
});
