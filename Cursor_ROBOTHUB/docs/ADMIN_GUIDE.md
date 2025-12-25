# RobotTraderHub Admin Guide

This guide is for administrators managing the RobotTraderHub platform.

## Table of Contents

1. [Admin Access](#admin-access)
2. [Dashboard Overview](#dashboard-overview)
3. [User Management](#user-management)
4. [Subscription Management](#subscription-management)
5. [Payment Management](#payment-management)
6. [Robot Management](#robot-management)
7. [Signal Management](#signal-management)
8. [System Monitoring](#system-monitoring)
9. [Audit Logs](#audit-logs)
10. [Platform Settings](#platform-settings)

## Admin Access

### Login

1. Navigate to the admin panel: `/admin`
2. Use your admin credentials
3. Complete 2FA verification if enabled
4. You'll be redirected to the admin dashboard

### Permissions

Admin users have full access to:
- All user accounts and data
- Platform configuration
- System monitoring
- Audit logs
- Financial reports

## Dashboard Overview

The admin dashboard provides key metrics at a glance:

### Business Metrics

- **Total Users**: Active and inactive users
- **Active Subscriptions**: Current subscription count
- **Monthly Recurring Revenue (MRR)**: Subscription revenue
- **Total Revenue**: All-time revenue
- **Churn Rate**: Subscription cancellation rate

### Platform Health

- Service status (all services)
- Active trading robots
- System resources (CPU, memory, disk)
- Error rates
- Response times

## User Management

Access: **Admin** → **Users**

### User List

View all registered users with:
- Email address
- Registration date
- Account status (active, suspended, deleted)
- Subscription status
- Last login

### Search and Filters

Filter users by:
- Account status
- Subscription status
- Registration date range
- Email search

### User Actions

For each user, you can:

1. **View Details**
   - Profile information
   - Trading activity
   - Subscription history
   - Payment history
   - Login history

2. **Suspend Account**
   - Temporarily disable user access
   - User will be notified via email
   - Trading robots will be stopped

3. **Activate Account**
   - Reactivate suspended account
   - Restore access

4. **Delete Account**
   - Permanently delete user (GDPR compliance)
   - All data will be anonymized
   - This action cannot be undone

### User Statistics

View per-user metrics:
- Total trades
- Total P&L
- Active robots
- Subscription duration
- Payment history

## Subscription Management

Access: **Admin** → **Subscriptions**

### Subscription Overview

Monitor all active subscriptions:
- User information
- Product type (robot license, signals)
- Subscription status (active, canceled, expired)
- Renewal dates
- Payment status

### Subscription Actions

- **View Details**: Full subscription information
- **Cancel Subscription**: Process cancellation
- **Extend Subscription**: Add time to subscription
- **Change Plan**: Upgrade/downgrade subscription

### Churn Analysis

Analyze subscription cancellations:
- Churn rate by period
- Reasons for cancellation
- User cohorts
- Retention metrics

## Payment Management

Access: **Admin** → **Payments**

### Payment Overview

View all transactions:
- Payment ID
- User
- Amount
- Payment method
- Status (succeeded, pending, failed)
- Date

### Payment Actions

- **View Details**: Full payment information
- **Refund**: Process refunds (Stripe/PayPal)
- **Retry Failed Payment**: Retry failed transactions

### Payment Analytics

- Revenue trends
- Payment method distribution
- Failed payment analysis
- Refund rates

## Robot Management

Access: **Admin** → **Robots**

### Robot Inventory

Manage all trading robots:
- Robot name and version
- Status (active, inactive, deprecated)
- Performance metrics
- License count
- Price

### Robot Actions

1. **Create New Robot**
   - Upload robot code
   - Set price
   - Configure parameters
   - Publish to marketplace

2. **Update Robot**
   - Upload new version
   - Version control
   - Release notes

3. **License Management**
   - View all licenses
   - Activate/deactivate licenses
   - Transfer licenses

4. **Performance Monitoring**
   - Real-time metrics
   - Historical performance
   - Error rates

### Robot Metrics

Monitor robot performance:
- Total users
- Active instances
- Average returns
- Win rate
- System resource usage

## Signal Management

Access: **Admin** → **Signals**

### Signal Configuration

Configure signal generation:
- Signal types (RSI, MA crossover, etc.)
- Parameters for each type
- Update frequency
- Distribution settings

### Signal Performance

Monitor signal effectiveness:
- Signal generation rate
- User engagement
- Trade execution rate
- Average profit per signal

### Signal Actions

- **Generate Test Signal**: Create test signals
- **Pause Generation**: Temporarily stop signal generation
- **Adjust Parameters**: Modify signal logic

## System Monitoring

Access: **Admin** → **System Monitor**

### Service Health

Monitor all microservices:
- **Auth Service**: Authentication status
- **User Service**: User data operations
- **Trading Service**: Trade execution
- **Signal Service**: Signal generation
- **Robot Execution Service**: Robot operations
- **Payment Service**: Payment processing
- **MT5 Bridge Service**: MetaTrader connection
- **Notification Service**: Email/SMS delivery
- **Analytics Service**: Metrics aggregation
- **Compliance Service**: KYC/AML processing
- **WebSocket Service**: Real-time updates

Each service shows:
- Status (healthy, degraded, down)
- Response time
- Error rate
- Request count

### Server Metrics

Monitor infrastructure:
- **CPU Usage**: Per service
- **Memory Usage**: Per service
- **Disk Usage**: Storage utilization
- **Network**: Bandwidth usage

### Alerts

Configure alerts for:
- Service downtime
- High error rates
- Resource exhaustion
- Security incidents

## Audit Logs

Access: **Admin** → **Audit Logs**

### Log Overview

View all platform actions:
- User actions
- Admin actions
- System events
- Security events

### Filter Logs

Filter by:
- User
- Action type
- Resource type
- Date range
- IP address

### Log Details

Each log entry contains:
- Timestamp
- User (admin/user)
- Action performed
- Resource affected
- IP address
- Request details
- Result (success/failure)

### Security Events

Monitor security-related events:
- Failed login attempts
- Password changes
- Permission changes
- Suspicious activity
- Data access

## Platform Settings

Access: **Admin** → **Settings**

### General Settings

- Platform name and branding
- Contact information
- Maintenance mode
- Feature flags

### Email Settings

Configure email service (SendGrid):
- API key
- From address
- Email templates
- SMTP settings

### Payment Settings

Configure payment gateways:
- **Stripe**: API keys, webhook URL
- **PayPal**: Client ID, secret, webhook URL
- Currency settings
- Tax configuration

### Security Settings

- Password requirements
- 2FA requirements
- Session timeout
- Rate limiting
- CORS origins
- Security headers

### Trading Settings

- Supported brokers
- Trading hours
- Risk limits
- Commission structure

## Best Practices

### User Management

1. **Always verify identity** before making account changes
2. **Document all actions** in notes/comments
3. **Notify users** of account changes via email
4. **Respect GDPR** when handling user data

### Subscription Management

1. **Monitor churn rates** regularly
2. **Investigate cancellations** to identify issues
3. **Proactively reach out** to at-risk users
4. **Track revenue metrics** daily

### System Monitoring

1. **Set up alerts** for critical metrics
2. **Review logs daily** for anomalies
3. **Monitor resource usage** to prevent overload
4. **Have a response plan** for service outages

### Security

1. **Use strong passwords** and 2FA
2. **Limit admin access** to necessary personnel
3. **Review audit logs** regularly
4. **Keep software updated**
5. **Follow principle of least privilege**

## Troubleshooting

### Service Down

1. Check service health in System Monitor
2. Review error logs
3. Check resource usage (CPU, memory, disk)
4. Verify database connectivity
5. Restart service if needed

### Payment Issues

1. Verify payment gateway connectivity
2. Check webhook configuration
3. Review payment logs
4. Verify API keys are valid
5. Test payment flow manually

### User Issues

1. Check user account status
2. Review user's trading activity
3. Check subscription status
4. Review recent account changes
5. Contact user directly if needed

## API Documentation

Admin API endpoints are documented at:
- `/api/admin/docs` (Swagger UI)
- `/api/admin/redoc` (ReDoc)

All admin endpoints require authentication and admin role.

## Support

For technical support or questions:
- **Email**: admin-support@robottraderhub.com
- **Internal Chat**: Team Slack/Discord
- **Documentation**: Internal wiki

---

Last updated: 2024

