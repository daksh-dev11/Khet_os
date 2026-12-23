CREATE TABLE IF NOT EXISTS khet_sessions (
    session_id UUID PRIMARY KEY,
    device_id UUID NOT NULL,
    payload JSONB NOT NULL,
    stage_updated_at JSONB NOT NULL DEFAULT '{}'::jsonb,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS copilot_hits (
    device_id UUID NOT NULL,
    session_id UUID NOT NULL,
    called_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS copilot_hits_device_session_called_at_idx
    ON copilot_hits (device_id, session_id, called_at);
