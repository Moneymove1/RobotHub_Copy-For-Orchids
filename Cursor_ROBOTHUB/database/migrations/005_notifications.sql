-- Migration: 005_notifications.sql
-- Description: Notifications and user onboarding tables
-- Created: 2025-12-21

-- =========================
-- NOTIFICATIONS
-- =========================
CREATE TABLE IF NOT EXISTS notifications (
  id               UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id          UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  title            TEXT NOT NULL,
  message          TEXT NOT NULL,
  is_read          BOOLEAN NOT NULL DEFAULT false,
  read_at          TIMESTAMPTZ,
  action_url       TEXT,
  data_json        JSONB NOT NULL DEFAULT '{}'::jsonb,
  created_at       TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_notifications_user ON notifications(user_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_notifications_unread ON notifications(user_id, is_read) WHERE is_read = false;

-- =========================
-- NOTIFICATION PREFERENCES
-- =========================
CREATE TABLE IF NOT EXISTS notification_preferences (
  id                    UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id               UUID NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
  email_marketing       BOOLEAN NOT NULL DEFAULT true,
  email_transactional   BOOLEAN NOT NULL DEFAULT true,
  email_trade_alerts    BOOLEAN NOT NULL DEFAULT true,
  push_enabled          BOOLEAN NOT NULL DEFAULT true,
  push_trade_alerts     BOOLEAN NOT NULL DEFAULT true,
  push_robot_status     BOOLEAN NOT NULL DEFAULT true,
  created_at            TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at            TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_notification_prefs_user ON notification_preferences(user_id);

-- =========================
-- USER ONBOARDING PROGRESS
-- =========================
CREATE TABLE IF NOT EXISTS user_onboarding_progress (
  id               UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id          UUID NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
  current_step     TEXT NOT NULL DEFAULT 'profile',
  completed_steps  TEXT[] NOT NULL DEFAULT '{}',
  step_data        JSONB NOT NULL DEFAULT '{}'::jsonb,
  is_completed     BOOLEAN NOT NULL DEFAULT false,
  started_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
  completed_at     TIMESTAMPTZ,
  created_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at       TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_onboarding_user ON user_onboarding_progress(user_id);

-- =========================
-- EMAIL LOGS (for tracking)
-- =========================
CREATE TABLE IF NOT EXISTS email_logs (
  id               UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id          UUID REFERENCES users(id) ON DELETE SET NULL,
  to_email         TEXT NOT NULL,
  template         TEXT NOT NULL,
  subject          TEXT NOT NULL,
  status           TEXT NOT NULL DEFAULT 'sent', -- sent, failed, bounced, opened, clicked
  sendgrid_message_id TEXT,
  error_message    TEXT,
  opened_at        TIMESTAMPTZ,
  clicked_at       TIMESTAMPTZ,
  created_at       TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_email_logs_user ON email_logs(user_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_email_logs_status ON email_logs(status);

-- =========================
-- TRIGGERS
-- =========================
CREATE TRIGGER trigger_notification_prefs_updated_at
  BEFORE UPDATE ON notification_preferences
  FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER trigger_onboarding_updated_at
  BEFORE UPDATE ON user_onboarding_progress
  FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

