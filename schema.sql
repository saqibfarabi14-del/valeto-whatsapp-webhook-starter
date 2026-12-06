-- Valeto WhatsApp Webhook Starter — Production Postgres Schema
-- 1. Inbound Meta wamid deduplication (retain 72h-7d to cover full Meta retry tail)
CREATE TABLE IF NOT EXISTS inbound_messages (
    wamid TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL,
    wa_id TEXT NOT NULL,
    received_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    status TEXT NOT NULL DEFAULT 'received'
);
CREATE INDEX IF NOT EXISTS idx_inbound_received_at ON inbound_messages (received_at);

-- 2. Atomic Calendar slot lock (prevents concurrent double-bookings)
CREATE TABLE IF NOT EXISTS slot_locks (
    tenant_id TEXT NOT NULL,
    slot_ts TEXT NOT NULL,
    booking_ref TEXT NOT NULL,
    wa_id TEXT NOT NULL,
    locked_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    expires_at TIMESTAMPTZ NOT NULL,
    status TEXT NOT NULL DEFAULT 'locked', -- locked | confirmed | released
    PRIMARY KEY (tenant_id, slot_ts)
);

-- 3. Dead-letter & expired-lock reconciliation audit table
CREATE TABLE IF NOT EXISTS reconciliation_audit (
    id BIGSERIAL PRIMARY KEY,
    tenant_id TEXT NOT NULL,
    booking_ref TEXT NOT NULL,
    slot_ts TEXT NOT NULL,
    reason TEXT NOT NULL, -- expired_lock | calendar_write_failed
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_audit_ref ON reconciliation_audit (booking_ref, created_at);
