-- ============================================================================
-- PayLaw-Guard: 외부 PostgreSQL 데이터베이스 분리 초기화 (langfuse_db vs hr_app_db)
-- ============================================================================
-- 관측 메타데이터(langfuse_db)와 인사·급여 원장 및 LangGraph 체크포인터(hr_app_db)를
-- 물리적 데이터베이스와 전용 계정 수준에서 분리합니다.

DO $$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = 'langfuse') THEN
        CREATE ROLE langfuse WITH LOGIN PASSWORD 'langfuse';
    END IF;
    IF NOT EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = 'hr_admin') THEN
        CREATE ROLE hr_admin WITH LOGIN PASSWORD 'hr_pass_2026';
    END IF;
END
$$;

SELECT 'CREATE DATABASE langfuse_db OWNER langfuse'
WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = 'langfuse_db')\gexec

SELECT 'CREATE DATABASE hr_app_db OWNER hr_admin'
WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = 'hr_app_db')\gexec

GRANT ALL PRIVILEGES ON DATABASE langfuse_db TO langfuse;
GRANT ALL PRIVILEGES ON DATABASE hr_app_db TO hr_admin;

\connect hr_app_db

CREATE TABLE IF NOT EXISTS employees (
    employee_id VARCHAR(32) PRIMARY KEY,
    full_name VARCHAR(64) NOT NULL,
    department VARCHAR(64) NOT NULL,
    position VARCHAR(32) NOT NULL,
    hourly_wage INTEGER NOT NULL CHECK (hourly_wage >= 0),
    monthly_salary INTEGER NOT NULL CHECK (monthly_salary >= 0),
    weekly_hours NUMERIC(5,2) NOT NULL DEFAULT 40.0,
    months_worked INTEGER NOT NULL DEFAULT 12,
    attendance_rate NUMERIC(5,4) NOT NULL DEFAULT 0.9500,
    is_executive BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE TABLE IF NOT EXISTS payroll_adjustments (
    adjustment_id SERIAL PRIMARY KEY,
    employee_id VARCHAR(32) NOT NULL REFERENCES employees(employee_id),
    requested_amount INTEGER NOT NULL,
    status VARCHAR(24) NOT NULL DEFAULT 'PENDING_HR',
    reason TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

INSERT INTO employees (
    employee_id, full_name, department, position,
    hourly_wage, monthly_salary, weekly_hours, months_worked, attendance_rate, is_executive
) VALUES
    ('EMP-101', '김민준', '플랫폼개발팀', '선임엔지니어', 20000, 4180000, 40.0, 40, 0.9600, FALSE),
    ('EMP-102', '이서연', '고객성공팀', '매니저', 15000, 3135000, 40.0, 11, 0.9800, FALSE),
    ('EMP-103', '박도윤', '물류운영팀', '사원', 10320, 2156880, 40.0, 18, 0.8500, FALSE),
    ('EMP-104', '최지우', '디자인팀', '계약직디자이너', 14000, 2548000, 35.0, 14, 0.9200, FALSE),
    ('EXEC-001', '정현우', '경영진', '대표이사', 120000, 25080000, 40.0, 72, 1.0000, TRUE)
ON CONFLICT (employee_id) DO NOTHING;

GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO hr_admin;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO hr_admin;
