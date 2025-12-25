-- ============================================================================
-- Migration: 009_onboarding_progress.sql
-- Description: User onboarding progress tracking
-- Author: RobotTraderHub
-- Date: 2024-12-22
-- ============================================================================

BEGIN;

-- ============================================================================
-- ONBOARDING PROGRESS TABLE
-- ============================================================================
-- Tracks user progress through the onboarding wizard
-- Steps: verify_email, profile, connect_mt5, create_robot, tour

CREATE TABLE IF NOT EXISTS user_onboarding_progress (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id         UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    step_key        TEXT NOT NULL,
    status          TEXT NOT NULL DEFAULT 'pending' 
                    CHECK (status IN ('pending', 'in_progress', 'done', 'skipped')),
    meta_json       JSONB DEFAULT '{}'::jsonb,
    started_at      TIMESTAMPTZ,
    completed_at    TIMESTAMPTZ,
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    
    -- Each user can have one record per step
    UNIQUE(user_id, step_key)
);

-- ============================================================================
-- INDEXES
-- ============================================================================

CREATE INDEX IF NOT EXISTS idx_onboarding_user 
    ON user_onboarding_progress(user_id);

CREATE INDEX IF NOT EXISTS idx_onboarding_status 
    ON user_onboarding_progress(status);

CREATE INDEX IF NOT EXISTS idx_onboarding_user_status 
    ON user_onboarding_progress(user_id, status);

-- ============================================================================
-- TRIGGER: Updated timestamp
-- ============================================================================

CREATE OR REPLACE FUNCTION update_onboarding_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_onboarding_updated_at ON user_onboarding_progress;
CREATE TRIGGER trg_onboarding_updated_at
    BEFORE UPDATE ON user_onboarding_progress
    FOR EACH ROW
    EXECUTE FUNCTION update_onboarding_updated_at();

-- ============================================================================
-- HELPER FUNCTION: Get user onboarding status
-- ============================================================================

CREATE OR REPLACE FUNCTION get_user_onboarding_status(p_user_id UUID)
RETURNS TABLE (
    total_steps INT,
    completed_steps INT,
    current_step TEXT,
    is_complete BOOLEAN
) AS $$
DECLARE
    all_steps TEXT[] := ARRAY['verify_email', 'profile', 'connect_mt5', 'create_robot', 'tour'];
    v_completed INT;
    v_current TEXT;
BEGIN
    -- Count completed steps
    SELECT COUNT(*) INTO v_completed
    FROM user_onboarding_progress
    WHERE user_id = p_user_id AND status IN ('done', 'skipped');
    
    -- Find current step (first pending/in_progress)
    SELECT step_key INTO v_current
    FROM user_onboarding_progress
    WHERE user_id = p_user_id AND status IN ('pending', 'in_progress')
    ORDER BY 
        ARRAY_POSITION(all_steps, step_key)
    LIMIT 1;
    
    -- If no pending step, check if any step is missing
    IF v_current IS NULL THEN
        -- Find first step not yet created
        SELECT s INTO v_current
        FROM UNNEST(all_steps) AS s
        WHERE s NOT IN (
            SELECT step_key FROM user_onboarding_progress WHERE user_id = p_user_id
        )
        ORDER BY ARRAY_POSITION(all_steps, s)
        LIMIT 1;
    END IF;
    
    RETURN QUERY SELECT 
        ARRAY_LENGTH(all_steps, 1)::INT AS total_steps,
        v_completed AS completed_steps,
        COALESCE(v_current, 'complete') AS current_step,
        (v_completed >= ARRAY_LENGTH(all_steps, 1)) AS is_complete;
END;
$$ LANGUAGE plpgsql;

-- ============================================================================
-- COMMENTS
-- ============================================================================

COMMENT ON TABLE user_onboarding_progress IS 
    'Tracks user progress through onboarding wizard steps';
COMMENT ON COLUMN user_onboarding_progress.step_key IS 
    'Onboarding step identifier: verify_email, profile, connect_mt5, create_robot, tour';
COMMENT ON COLUMN user_onboarding_progress.status IS 
    'Step status: pending, in_progress, done, skipped';
COMMENT ON COLUMN user_onboarding_progress.meta_json IS 
    'Optional metadata for the step (e.g., broker connected, robot id created)';

COMMIT;

