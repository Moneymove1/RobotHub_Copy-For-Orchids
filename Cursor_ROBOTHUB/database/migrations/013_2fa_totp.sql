-- Migration: 013_2fa_totp.sql
-- Two-Factor Authentication (TOTP) support

-- Add 2FA columns to users table
ALTER TABLE users 
ADD COLUMN IF NOT EXISTS totp_secret TEXT DEFAULT NULL,
ADD COLUMN IF NOT EXISTS totp_enabled BOOLEAN DEFAULT FALSE,
ADD COLUMN IF NOT EXISTS totp_backup_codes TEXT[] DEFAULT NULL,
ADD COLUMN IF NOT EXISTS totp_enabled_at TIMESTAMPTZ DEFAULT NULL,
ADD COLUMN IF NOT EXISTS totp_last_used_at TIMESTAMPTZ DEFAULT NULL;

-- Create 2FA recovery codes table
CREATE TABLE IF NOT EXISTS totp_recovery_codes (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    code_hash TEXT NOT NULL,
    used_at TIMESTAMPTZ DEFAULT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(user_id, code_hash)
);

-- Create 2FA audit log
CREATE TABLE IF NOT EXISTS totp_audit_log (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    action VARCHAR(50) NOT NULL, -- 'enabled', 'disabled', 'verified', 'recovery_used', 'failed'
    ip_address INET,
    user_agent TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Index for faster lookups
CREATE INDEX IF NOT EXISTS idx_totp_recovery_user ON totp_recovery_codes(user_id);
CREATE INDEX IF NOT EXISTS idx_totp_audit_user ON totp_audit_log(user_id);
CREATE INDEX IF NOT EXISTS idx_totp_audit_created ON totp_audit_log(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_users_totp_enabled ON users(totp_enabled) WHERE totp_enabled = TRUE;

COMMENT ON COLUMN users.totp_secret IS 'Encrypted TOTP secret (base32)';
COMMENT ON COLUMN users.totp_enabled IS 'Whether 2FA is enabled for this user';
COMMENT ON COLUMN users.totp_backup_codes IS 'Hashed backup recovery codes';

