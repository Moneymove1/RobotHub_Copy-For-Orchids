-- ============================================================================
-- Migration: 010_announcements.sql
-- Description: System-wide announcements and banners
-- Author: RobotTraderHub
-- Date: 2024-12-22
-- ============================================================================

BEGIN;

-- ============================================================================
-- ANNOUNCEMENTS TABLE
-- ============================================================================
-- Admin-created announcements displayed as banners to users

CREATE TABLE IF NOT EXISTS announcements (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    title           TEXT NOT NULL,
    body            TEXT NOT NULL,
    level           TEXT NOT NULL DEFAULT 'info' 
                    CHECK (level IN ('info', 'warning', 'critical', 'success')),
    
    -- Targeting
    target_roles    TEXT[] DEFAULT '{}',  -- Empty = all users
    target_scopes   TEXT[] DEFAULT '{}',  -- Empty = all scopes
    
    -- Scheduling
    is_published    BOOLEAN NOT NULL DEFAULT FALSE,
    starts_at       TIMESTAMPTZ,
    ends_at         TIMESTAMPTZ,
    
    -- Display options
    is_dismissible  BOOLEAN NOT NULL DEFAULT TRUE,
    show_on_pages   TEXT[] DEFAULT '{}',  -- Empty = all pages
    cta_text        TEXT,                 -- Optional call-to-action button
    cta_url         TEXT,
    
    -- Metadata
    priority        INT NOT NULL DEFAULT 0,  -- Higher = shown first
    created_by      UUID REFERENCES users(id) ON DELETE SET NULL,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ============================================================================
-- ANNOUNCEMENT DISMISSALS TABLE
-- ============================================================================
-- Track which users have dismissed which announcements

CREATE TABLE IF NOT EXISTS announcement_dismissals (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    announcement_id UUID NOT NULL REFERENCES announcements(id) ON DELETE CASCADE,
    user_id         UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    dismissed_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    
    UNIQUE(announcement_id, user_id)
);

-- ============================================================================
-- INDEXES
-- ============================================================================

CREATE INDEX IF NOT EXISTS idx_announcements_published 
    ON announcements(is_published, starts_at, ends_at);

CREATE INDEX IF NOT EXISTS idx_announcements_priority 
    ON announcements(priority DESC, created_at DESC);

CREATE INDEX IF NOT EXISTS idx_announcements_level 
    ON announcements(level);

CREATE INDEX IF NOT EXISTS idx_dismissals_user 
    ON announcement_dismissals(user_id);

CREATE INDEX IF NOT EXISTS idx_dismissals_announcement 
    ON announcement_dismissals(announcement_id);

-- ============================================================================
-- TRIGGER: Updated timestamp
-- ============================================================================

CREATE OR REPLACE FUNCTION update_announcements_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_announcements_updated_at ON announcements;
CREATE TRIGGER trg_announcements_updated_at
    BEFORE UPDATE ON announcements
    FOR EACH ROW
    EXECUTE FUNCTION update_announcements_updated_at();

-- ============================================================================
-- VIEW: Active announcements
-- ============================================================================

CREATE OR REPLACE VIEW active_announcements AS
SELECT 
    a.*,
    CASE 
        WHEN a.ends_at IS NOT NULL AND a.ends_at < NOW() THEN TRUE
        ELSE FALSE
    END AS is_expired
FROM announcements a
WHERE 
    a.is_published = TRUE
    AND (a.starts_at IS NULL OR a.starts_at <= NOW())
    AND (a.ends_at IS NULL OR a.ends_at > NOW())
ORDER BY a.priority DESC, a.created_at DESC;

-- ============================================================================
-- FUNCTION: Get active announcements for user
-- ============================================================================

CREATE OR REPLACE FUNCTION get_user_announcements(
    p_user_id UUID,
    p_user_role TEXT DEFAULT NULL,
    p_user_scopes TEXT[] DEFAULT '{}'
)
RETURNS SETOF announcements AS $$
BEGIN
    RETURN QUERY
    SELECT a.*
    FROM active_announcements a
    LEFT JOIN announcement_dismissals d 
        ON d.announcement_id = a.id AND d.user_id = p_user_id
    WHERE 
        d.id IS NULL  -- Not dismissed
        AND (
            ARRAY_LENGTH(a.target_roles, 1) IS NULL 
            OR ARRAY_LENGTH(a.target_roles, 1) = 0 
            OR p_user_role = ANY(a.target_roles)
        )
        AND (
            ARRAY_LENGTH(a.target_scopes, 1) IS NULL 
            OR ARRAY_LENGTH(a.target_scopes, 1) = 0 
            OR a.target_scopes && p_user_scopes  -- Overlap check
        )
    ORDER BY a.priority DESC, a.created_at DESC;
END;
$$ LANGUAGE plpgsql;

-- ============================================================================
-- COMMENTS
-- ============================================================================

COMMENT ON TABLE announcements IS 
    'System-wide announcements displayed as banners to users';
COMMENT ON COLUMN announcements.level IS 
    'Visual level: info (blue), warning (yellow), critical (red), success (green)';
COMMENT ON COLUMN announcements.target_roles IS 
    'Roles to target (empty = all). E.g., [''member'', ''admin'']';
COMMENT ON COLUMN announcements.target_scopes IS 
    'Scopes to target (empty = all). E.g., [''robot'', ''vip'']';
COMMENT ON COLUMN announcements.show_on_pages IS 
    'Pages to show on (empty = all). E.g., [''/dashboard'', ''/robots'']';

COMMIT;

