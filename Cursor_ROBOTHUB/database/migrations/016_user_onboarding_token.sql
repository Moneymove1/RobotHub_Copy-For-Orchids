-- Migration: 016_user_onboarding_token.sql
-- Description: Add onboarding token fields to users table
-- Created: 2024-12-21

ALTER TABLE users 
ADD COLUMN IF NOT EXISTS onboarding_token VARCHAR(100) UNIQUE,
ADD COLUMN IF NOT EXISTS onboarding_token_expires TIMESTAMPTZ;

CREATE INDEX IF NOT EXISTS idx_users_onboarding_token ON users(onboarding_token);
