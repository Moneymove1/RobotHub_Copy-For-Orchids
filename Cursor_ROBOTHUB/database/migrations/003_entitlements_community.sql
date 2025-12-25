-- Migration: 003_entitlements_community.sql
-- Description: Entitlements, Addons, Community, Robot Config, Terminal, Support tables
-- Created: 2025-12-21

-- Extensions
CREATE EXTENSION IF NOT EXISTS citext;
CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- =========================
-- ENUMS
-- =========================
DO $$ BEGIN
  CREATE TYPE entitlement_scope AS ENUM ('signals','robot','vip','community','terminal','sandbox','admin');
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

DO $$ BEGIN
  CREATE TYPE entitlement_status AS ENUM ('active','inactive','revoked','expired');
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

DO $$ BEGIN
  CREATE TYPE entitlement_source AS ENUM ('subscription','order','admin_grant');
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

DO $$ BEGIN
  CREATE TYPE robot_slot_status AS ENUM ('available','provisioning','active','paused','disabled');
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

DO $$ BEGIN
  CREATE TYPE robot_instance_status AS ENUM ('running','stopped','error','starting','stopping');
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

DO $$ BEGIN
  CREATE TYPE robot_event_type AS ENUM ('heartbeat','trade_open','trade_close','config_applied','warning','error');
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

DO $$ BEGIN
  CREATE TYPE community_visibility AS ENUM ('public','entitled');
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

DO $$ BEGIN
  CREATE TYPE ticket_status AS ENUM ('open','pending','resolved','closed');
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

DO $$ BEGIN
  CREATE TYPE ticket_priority AS ENUM ('low','normal','high','urgent');
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

DO $$ BEGIN
  CREATE TYPE guac_purpose AS ENUM ('terminal','support');
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

DO $$ BEGIN
  CREATE TYPE guac_state AS ENUM ('created','issued','active','ended','revoked');
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

-- =========================
-- ENTITLEMENTS
-- =========================
CREATE TABLE IF NOT EXISTS entitlements (
  id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id         UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  scope           entitlement_scope NOT NULL,
  status          entitlement_status NOT NULL DEFAULT 'active',
  source          entitlement_source NOT NULL,
  source_ref_id   UUID,
  starts_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
  ends_at         TIMESTAMPTZ,
  limits_json     JSONB NOT NULL DEFAULT '{}'::jsonb,
  created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_entitlements_user ON entitlements(user_id);
CREATE INDEX IF NOT EXISTS idx_entitlements_scope ON entitlements(scope);
CREATE INDEX IF NOT EXISTS idx_entitlements_active ON entitlements(user_id, scope, status);

-- =========================
-- USER ADDONS (indicators, extras)
-- =========================
CREATE TABLE IF NOT EXISTS user_addons (
  id               UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id          UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  addon_product_id UUID REFERENCES products(id),
  type             TEXT NOT NULL CHECK (type IN ('indicator','feature','extra')),
  name             TEXT NOT NULL,
  status           TEXT NOT NULL CHECK (status IN ('active','revoked','expired')),
  meta_json        JSONB NOT NULL DEFAULT '{}'::jsonb,
  created_at       TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_user_addons_user ON user_addons(user_id);
CREATE INDEX IF NOT EXISTS idx_user_addons_type ON user_addons(user_id, type);

-- =========================
-- USER ONBOARDING PROGRESS
-- =========================
CREATE TABLE IF NOT EXISTS user_onboarding_progress (
  id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id         UUID NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
  current_step    TEXT NOT NULL DEFAULT 'profile',
  completed_steps TEXT[] NOT NULL DEFAULT '{}',
  step_data       JSONB NOT NULL DEFAULT '{}'::jsonb,
  is_completed    BOOLEAN NOT NULL DEFAULT false,
  started_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
  completed_at    TIMESTAMPTZ,
  updated_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_onboarding_user ON user_onboarding_progress(user_id);

-- =========================
-- ROBOT DEFINITIONS (official robots)
-- =========================
CREATE TABLE IF NOT EXISTS robot_definitions (
  id                 UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  code               TEXT UNIQUE NOT NULL,
  name               TEXT NOT NULL,
  version            TEXT NOT NULL,
  base_strategy      TEXT NOT NULL DEFAULT 'RSI',
  active             BOOLEAN NOT NULL DEFAULT true,
  default_config_json JSONB NOT NULL DEFAULT '{}'::jsonb,
  allowed_params_json JSONB NOT NULL DEFAULT '{}'::jsonb,
  created_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at         TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Insert default robot definition
INSERT INTO robot_definitions (code, name, version, base_strategy, default_config_json, allowed_params_json) VALUES
('RSI_BOT_V1', 'RSI Trading Robot v1', '1.0.0', 'RSI', 
'{
  "timeframe": "H1",
  "riskPerTrade": 2.0,
  "maxSpread": 3.0,
  "rsiPeriod": 14,
  "rsiOverbought": 70,
  "rsiOversold": 30,
  "indicators": ["RSI"],
  "tradingHours": {"start": "08:00", "end": "20:00"},
  "maxDailyLoss": 5.0,
  "maxDrawdown": 10.0
}'::jsonb,
'{
  "editable": {
    "timeframe": {"type": "enum", "values": ["M5","M15","M30","H1","H4","D1"]},
    "riskPerTrade": {"type": "number", "min": 0.1, "max": 5.0},
    "maxSpread": {"type": "number", "min": 0.0, "max": 10.0},
    "rsiPeriod": {"type": "int", "min": 5, "max": 50},
    "rsiOverbought": {"type": "int", "min": 60, "max": 90},
    "rsiOversold": {"type": "int", "min": 10, "max": 40},
    "maxDailyLoss": {"type": "number", "min": 1.0, "max": 20.0},
    "maxDrawdown": {"type": "number", "min": 5.0, "max": 30.0}
  },
  "locked": ["strategyCore", "licenseKey", "magicNumber", "codeVersion"],
  "indicators": {
    "baseIncluded": ["RSI"],
    "optional": ["EMA","VOL","ADX","MACD","BB"],
    "pricePerIndicatorCents": 5000
  }
}'::jsonb)
ON CONFLICT (code) DO NOTHING;

-- =========================
-- USER ROBOTS (robot slots owned by user)
-- =========================
CREATE TABLE IF NOT EXISTS user_robots (
  id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id             UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  robot_definition_id UUID NOT NULL REFERENCES robot_definitions(id),
  status              robot_slot_status NOT NULL DEFAULT 'available',
  label               TEXT,
  created_at          TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at          TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_user_robots_user ON user_robots(user_id);

-- =========================
-- VMs (cloud infrastructure)
-- =========================
CREATE TABLE IF NOT EXISTS vms (
  id           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  provider     TEXT NOT NULL,
  region       TEXT,
  instance_id  TEXT,
  private_ip   INET,
  public_ip    INET,
  status       TEXT NOT NULL DEFAULT 'provisioning',
  owner_user_id UUID REFERENCES users(id) ON DELETE SET NULL,
  guac_connection_id TEXT,
  created_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at   TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_vms_owner ON vms(owner_user_id);
CREATE INDEX IF NOT EXISTS idx_vms_status ON vms(status);

-- =========================
-- MT5 TERMINALS
-- =========================
CREATE TABLE IF NOT EXISTS mt5_terminals (
  id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  vm_id           UUID NOT NULL REFERENCES vms(id) ON DELETE CASCADE,
  mt5_path        TEXT,
  windows_username TEXT,
  status          TEXT NOT NULL DEFAULT 'unknown',
  last_seen_at    TIMESTAMPTZ,
  created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_mt5_vm ON mt5_terminals(vm_id);

-- =========================
-- ROBOT INSTANCES (runtime)
-- =========================
CREATE TABLE IF NOT EXISTS robot_instances (
  id               UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_robot_id    UUID NOT NULL REFERENCES user_robots(id) ON DELETE CASCADE,
  vm_id            UUID REFERENCES vms(id),
  mt5_terminal_id  UUID REFERENCES mt5_terminals(id),
  status           robot_instance_status NOT NULL DEFAULT 'stopped',
  last_heartbeat_at TIMESTAMPTZ,
  last_error       TEXT,
  magic_number     BIGINT,
  created_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at       TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_instances_robot ON robot_instances(user_robot_id);
CREATE INDEX IF NOT EXISTS idx_instances_status ON robot_instances(status);

-- =========================
-- ROBOT CONFIG VERSIONS
-- =========================
CREATE TABLE IF NOT EXISTS robot_config_versions (
  id               UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_robot_id    UUID NOT NULL REFERENCES user_robots(id) ON DELETE CASCADE,
  version          INT NOT NULL,
  config_json      JSONB NOT NULL DEFAULT '{}'::jsonb,
  config_hash      TEXT NOT NULL,
  signed_payload   TEXT NOT NULL,
  created_by_user_id UUID REFERENCES users(id),
  created_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
  active           BOOLEAN NOT NULL DEFAULT false,
  UNIQUE(user_robot_id, version)
);
CREATE INDEX IF NOT EXISTS idx_cfg_active ON robot_config_versions(user_robot_id, active);

-- =========================
-- ROBOT EVENTS (logs)
-- =========================
CREATE TABLE IF NOT EXISTS robot_events (
  id               BIGSERIAL PRIMARY KEY,
  robot_instance_id UUID NOT NULL REFERENCES robot_instances(id) ON DELETE CASCADE,
  type             robot_event_type NOT NULL,
  payload_json     JSONB NOT NULL DEFAULT '{}'::jsonb,
  created_at       TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_robot_events_instance ON robot_events(robot_instance_id, created_at DESC);

-- =========================
-- GUACAMOLE SESSIONS
-- =========================
CREATE TABLE IF NOT EXISTS guac_sessions (
  id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id       UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  vm_id         UUID NOT NULL REFERENCES vms(id) ON DELETE CASCADE,
  purpose       guac_purpose NOT NULL DEFAULT 'terminal',
  state         guac_state NOT NULL DEFAULT 'created',
  client_ip     INET,
  user_agent    TEXT,
  expires_at    TIMESTAMPTZ NOT NULL,
  guac_token_hash TEXT,
  created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
  ended_at      TIMESTAMPTZ
);
CREATE INDEX IF NOT EXISTS idx_guac_user ON guac_sessions(user_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_guac_expires ON guac_sessions(expires_at);

-- =========================
-- COMMUNITY GROUPS
-- =========================
CREATE TABLE IF NOT EXISTS community_groups (
  id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  code          TEXT UNIQUE NOT NULL,
  name          TEXT NOT NULL,
  description   TEXT,
  visibility    community_visibility NOT NULL DEFAULT 'public',
  required_scope entitlement_scope,
  icon          TEXT,
  color         TEXT,
  created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Insert default groups
INSERT INTO community_groups (code, name, description, visibility, required_scope) VALUES
('GENERAL', 'General Discussion', 'Open discussion for all members', 'public', NULL),
('SIGNALS', 'Signals Group', 'Exclusive group for signals subscribers', 'entitled', 'signals'),
('ROBOT', 'Robot Owners', 'Discussion for robot owners', 'entitled', 'robot'),
('VIP', 'VIP Lounge', 'Exclusive VIP members only', 'entitled', 'vip')
ON CONFLICT (code) DO NOTHING;

-- =========================
-- COMMUNITY POSTS
-- =========================
CREATE TABLE IF NOT EXISTS community_posts (
  id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  group_id      UUID NOT NULL REFERENCES community_groups(id) ON DELETE CASCADE,
  author_user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  content       TEXT NOT NULL,
  media_json    JSONB NOT NULL DEFAULT '[]'::jsonb,
  tags          TEXT[] NOT NULL DEFAULT '{}',
  is_pinned     BOOLEAN NOT NULL DEFAULT false,
  is_deleted    BOOLEAN NOT NULL DEFAULT false,
  likes_count   INT NOT NULL DEFAULT 0,
  comments_count INT NOT NULL DEFAULT 0,
  created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_posts_group_time ON community_posts(group_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_posts_author ON community_posts(author_user_id);

-- =========================
-- COMMUNITY COMMENTS
-- =========================
CREATE TABLE IF NOT EXISTS community_comments (
  id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  post_id       UUID NOT NULL REFERENCES community_posts(id) ON DELETE CASCADE,
  author_user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  parent_comment_id UUID REFERENCES community_comments(id) ON DELETE CASCADE,
  content       TEXT NOT NULL,
  is_deleted    BOOLEAN NOT NULL DEFAULT false,
  created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_comments_post_time ON community_comments(post_id, created_at DESC);

-- =========================
-- REACTIONS (likes, etc.)
-- =========================
CREATE TABLE IF NOT EXISTS reactions (
  id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  target_type   TEXT NOT NULL CHECK (target_type IN ('post','comment')),
  target_id     UUID NOT NULL,
  user_id       UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  type          TEXT NOT NULL DEFAULT 'like',
  created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
  UNIQUE(target_type, target_id, user_id)
);
CREATE INDEX IF NOT EXISTS idx_reactions_target ON reactions(target_type, target_id);

-- =========================
-- SUPPORT TICKETS
-- =========================
CREATE TABLE IF NOT EXISTS tickets (
  id           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id      UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  assigned_to  UUID REFERENCES users(id),
  status       ticket_status NOT NULL DEFAULT 'open',
  priority     ticket_priority NOT NULL DEFAULT 'normal',
  category     TEXT,
  subject      TEXT NOT NULL,
  created_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
  resolved_at  TIMESTAMPTZ,
  closed_at    TIMESTAMPTZ
);
CREATE INDEX IF NOT EXISTS idx_tickets_user ON tickets(user_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_tickets_status ON tickets(status);
CREATE INDEX IF NOT EXISTS idx_tickets_assigned ON tickets(assigned_to);

-- =========================
-- TICKET MESSAGES
-- =========================
CREATE TABLE IF NOT EXISTS ticket_messages (
  id           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  ticket_id    UUID NOT NULL REFERENCES tickets(id) ON DELETE CASCADE,
  author_user_id UUID REFERENCES users(id),
  is_internal  BOOLEAN NOT NULL DEFAULT false,
  body         TEXT NOT NULL,
  attachments  JSONB NOT NULL DEFAULT '[]'::jsonb,
  created_at   TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_ticket_msgs_ticket ON ticket_messages(ticket_id, created_at);

-- =========================
-- UPDATED_AT TRIGGERS
-- =========================
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
  NEW.updated_at = now();
  RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DO $$
DECLARE
  t text;
BEGIN
  FOREACH t IN ARRAY ARRAY['entitlements','user_robots','vms','robot_instances','robot_definitions','community_posts','tickets']
  LOOP
    EXECUTE format('
      DROP TRIGGER IF EXISTS trigger_updated_at ON %I;
      CREATE TRIGGER trigger_updated_at
        BEFORE UPDATE ON %I
        FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
    ', t, t);
  END LOOP;
END $$;

-- =========================
-- HELPER FUNCTIONS
-- =========================

-- Function to check if user has entitlement
CREATE OR REPLACE FUNCTION user_has_entitlement(p_user_id UUID, p_scope entitlement_scope)
RETURNS BOOLEAN AS $$
BEGIN
  RETURN EXISTS (
    SELECT 1 FROM entitlements
    WHERE user_id = p_user_id
      AND scope = p_scope
      AND status = 'active'
      AND starts_at <= now()
      AND (ends_at IS NULL OR ends_at > now())
  );
END;
$$ LANGUAGE plpgsql;

-- Function to get user's effective limits
CREATE OR REPLACE FUNCTION get_user_limits(p_user_id UUID)
RETURNS JSONB AS $$
DECLARE
  result JSONB := '{}'::jsonb;
  ent RECORD;
BEGIN
  FOR ent IN 
    SELECT limits_json FROM entitlements
    WHERE user_id = p_user_id
      AND status = 'active'
      AND starts_at <= now()
      AND (ends_at IS NULL OR ends_at > now())
  LOOP
    result := result || ent.limits_json;
  END LOOP;
  RETURN result;
END;
$$ LANGUAGE plpgsql;

-- Function to get user's purchased indicators
CREATE OR REPLACE FUNCTION get_user_indicators(p_user_id UUID)
RETURNS TEXT[] AS $$
BEGIN
  RETURN ARRAY(
    SELECT name FROM user_addons
    WHERE user_id = p_user_id
      AND type = 'indicator'
      AND status = 'active'
  );
END;
$$ LANGUAGE plpgsql;

