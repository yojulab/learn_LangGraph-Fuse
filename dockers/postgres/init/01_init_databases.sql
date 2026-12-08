-- Create dedicated Langfuse v4 metadata DB alongside db_paylaw_hr
SELECT 'CREATE DATABASE db_langfuse_v4'
WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = 'db_langfuse_v4')\gexec

CREATE TABLE IF NOT EXISTS hr_policy_audit_log (
    id SERIAL PRIMARY KEY,
    session_id VARCHAR(128) NOT NULL,
    query_masked TEXT NOT NULL,
    applied_rule VARCHAR(256) NOT NULL,
    requires_hitl BOOLEAN DEFAULT FALSE,
    approved_by VARCHAR(128),
    created_at TIMESTAMPTZ DEFAULT NOW()
);
