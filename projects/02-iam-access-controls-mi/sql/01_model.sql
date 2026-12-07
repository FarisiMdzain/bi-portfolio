-- =====================================================================
-- 01_model.sql  |  Raw extracts  ->  conformed star schema
-- Dialect: SQLite (portable to SQL Server / Oracle with minor date tweaks)
-- Inputs : raw_hr_identities, raw_cmdb_applications, raw_access_grants,
--          raw_servicenow_requests, raw_onecert_reviews  (all TEXT columns,
--          loaded 1:1 from the source CSV files by build_warehouse.py)
--          ctl_params(as_of_date)  -- the reporting business date
-- =====================================================================

-- ---------- Dimensions -----------------------------------------------
DROP TABLE IF EXISTS dim_identity;
CREATE TABLE dim_identity AS
SELECT
    TRIM(employee_id)                                        AS employee_id,
    TRIM(full_name)                                          AS full_name,
    COALESCE(NULLIF(TRIM(business_unit), ''), 'Unassigned') AS business_unit,  -- DQ: blank BU
    country,
    job_grade,
    employment_status,
    DATE(hire_date)                                          AS hire_date,
    DATE(NULLIF(termination_date, ''))                       AS termination_date,
    NULLIF(manager_id, '')                                   AS manager_id
FROM raw_hr_identities;

DROP TABLE IF EXISTS dim_application;
CREATE TABLE dim_application AS
SELECT
    app_id,
    app_name,
    CAST(criticality_tier AS INTEGER)       AS criticality_tier,
    owning_business_unit,
    NULLIF(app_owner_id, '')                AS app_owner_id,
    (regulated = 'Y')                       AS is_regulated,
    (onecert_onboarded = 'Y')               AS is_onecert_onboarded,
    hosting
FROM raw_cmdb_applications;

-- Calendar dimension (what a MicroStrategy Day/Month/Quarter hierarchy maps to)
DROP TABLE IF EXISTS dim_date;
CREATE TABLE dim_date AS
WITH RECURSIVE d(day) AS (
    SELECT DATE('2025-01-01')
    UNION ALL
    SELECT DATE(day, '+1 day') FROM d WHERE day < DATE('2026-12-31')
)
SELECT
    day                                         AS date_key,
    CAST(STRFTIME('%Y', day) AS INTEGER)        AS year,
    'Q' || ((CAST(STRFTIME('%m', day) AS INTEGER) + 2) / 3) AS quarter,
    STRFTIME('%Y-%m', day)                      AS year_month,
    CAST(STRFTIME('%w', day) AS INTEGER) IN (0, 6) AS is_weekend
FROM d;

-- Segregation-of-Duties rule book (owned by the control team, not the source)
DROP TABLE IF EXISTS ref_sod_rule;
CREATE TABLE ref_sod_rule (rule_id TEXT, app_name TEXT, role_a TEXT, role_b TEXT, risk TEXT);
INSERT INTO ref_sod_rule VALUES
 ('SOD-01', 'ADAM Procurement',              'Requisitioner', 'PO Approver',         'Self-approved purchase order'),
 ('SOD-02', 'Finance & General Ledger',      'Journal Maker', 'Journal Approver',    'Fraudulent journal posting'),
 ('SOD-03', 'Asset & Facilities Management', 'Asset Officer', 'Work Order Approver', 'Self-approved maintenance spend');

-- ---------- Facts ------------------------------------------------------
DROP TABLE IF EXISTS fact_access_grant;
CREATE TABLE fact_access_grant AS
SELECT
    g.grant_id,
    g.employee_id,
    g.app_id,
    g.role_name,
    (g.privileged = 'Y')                         AS is_privileged,
    DATE(g.granted_date)                         AS granted_date,
    DATE(NULLIF(g.revoked_date, ''))             AS revoked_date,
    (NULLIF(g.revoked_date, '') IS NULL
       OR DATE(g.revoked_date) > p.as_of_date)   AS is_active,
    NULLIF(g.source_request_id, '')              AS source_request_id
FROM raw_access_grants g
CROSS JOIN ctl_params p;

DROP TABLE IF EXISTS fact_access_request;
CREATE TABLE fact_access_request AS
SELECT
    r.request_id,
    r.employee_id,
    r.app_id,
    r.request_type,
    DATETIME(r.opened_at)                                  AS opened_at,
    DATETIME(NULLIF(r.fulfilled_at, ''))                   AS fulfilled_at,
    r.state,
    CAST(r.sla_target_hours AS INTEGER)                    AS sla_target_hours,
    ROUND((JULIANDAY(NULLIF(r.fulfilled_at, '')) - JULIANDAY(r.opened_at)) * 24, 2) AS fulfilment_hours,
    CASE WHEN NULLIF(r.fulfilled_at, '') IS NULL THEN NULL
         WHEN (JULIANDAY(r.fulfilled_at) - JULIANDAY(r.opened_at)) * 24 <= CAST(r.sla_target_hours AS INTEGER)
         THEN 1 ELSE 0 END                                 AS sla_met,
    STRFTIME('%Y-%m', r.opened_at)                         AS opened_month,
    r.assignment_group
FROM raw_servicenow_requests r;

DROP TABLE IF EXISTS fact_recert_item;
CREATE TABLE fact_recert_item AS
SELECT
    v.review_item_id,
    v.campaign_id,
    v.grant_id,
    g.employee_id,
    g.app_id,
    g.is_privileged,
    NULLIF(v.reviewer_id, '')                           AS reviewer_id,
    DATE(v.launch_date)                                 AS launch_date,
    DATE(v.due_date)                                    AS due_date,
    DATE(NULLIF(v.completed_date, ''))                  AS completed_date,
    v.decision,
    (NULLIF(v.completed_date, '') IS NOT NULL)          AS is_completed,
    (NULLIF(v.completed_date, '') IS NOT NULL
        AND DATE(v.completed_date) <= DATE(v.due_date)) AS is_on_time,
    (NULLIF(v.completed_date, '') IS NULL
        AND DATE(v.due_date) < p.as_of_date)            AS is_overdue
FROM raw_onecert_reviews v
JOIN fact_access_grant g ON g.grant_id = v.grant_id
CROSS JOIN ctl_params p;

CREATE INDEX IF NOT EXISTS ix_grant_emp ON fact_access_grant(employee_id);
CREATE INDEX IF NOT EXISTS ix_req_month ON fact_access_request(opened_month);
CREATE INDEX IF NOT EXISTS ix_recert_camp ON fact_recert_item(campaign_id);
