-- =====================================================================
-- 02_kpi_views.sql  |  Governed KPI layer
-- Every view below implements one metric in docs/metric_dictionary.md.
-- These are the logical equivalents of MicroStrategy metrics/cubes
-- (see microstrategy/semantic_layer.md for the MSTR object mapping).
-- =====================================================================

-- KPI-01  Leaver access revocation timeliness (Joiner-Mover-Leaver control)
DROP VIEW IF EXISTS v_leaver_revocation;
CREATE VIEW v_leaver_revocation AS
SELECT
    g.grant_id,
    i.employee_id,
    i.full_name,
    i.business_unit,
    a.app_name,
    a.criticality_tier,
    g.is_privileged,
    i.termination_date,
    g.revoked_date,
    CAST(JULIANDAY(COALESCE(g.revoked_date, p.as_of_date)) - JULIANDAY(i.termination_date) AS INTEGER) AS days_after_exit,
    CASE
        WHEN g.revoked_date IS NULL                                                  THEN '4. Not revoked'
        WHEN JULIANDAY(g.revoked_date) - JULIANDAY(i.termination_date) <= 1          THEN '1. Within 1 day'
        WHEN JULIANDAY(g.revoked_date) - JULIANDAY(i.termination_date) <= 7          THEN '2. 2-7 days'
        ELSE                                                                              '3. Over 7 days'
    END AS revocation_bucket
FROM fact_access_grant g
JOIN dim_identity     i ON i.employee_id = g.employee_id AND i.employment_status = 'Leaver'
JOIN dim_application  a ON a.app_id = g.app_id
CROSS JOIN ctl_params p
WHERE g.granted_date <= i.termination_date;

-- KPI-02  Orphaned accounts: leavers whose access is still active (exception list)
DROP VIEW IF EXISTS v_orphaned_accounts;
CREATE VIEW v_orphaned_accounts AS
SELECT * FROM v_leaver_revocation WHERE revocation_bucket = '4. Not revoked';

-- KPI-03  Access request SLA attainment (ServiceNow), monthly by BU
DROP VIEW IF EXISTS v_request_sla_monthly;
CREATE VIEW v_request_sla_monthly AS
SELECT
    r.opened_month,
    COALESCE(i.business_unit, 'Unknown identity') AS business_unit,
    COUNT(*)                                     AS fulfilled_requests,
    SUM(r.sla_met)                               AS within_sla,
    ROUND(100.0 * SUM(r.sla_met) / COUNT(*), 1)  AS sla_attainment_pct,
    ROUND(AVG(r.fulfilment_hours), 1)            AS avg_fulfilment_hours
FROM fact_access_request r
LEFT JOIN dim_identity i ON i.employee_id = r.employee_id
WHERE r.request_type = 'New Access' AND r.fulfilled_at IS NOT NULL
GROUP BY 1, 2;

-- KPI-04  Recertification completion by campaign and BU (OneCert)
DROP VIEW IF EXISTS v_recert_campaign;
CREATE VIEW v_recert_campaign AS
SELECT
    f.campaign_id,
    i.business_unit,
    COUNT(*)                                          AS review_items,
    SUM(f.is_completed)                               AS completed,
    SUM(f.is_on_time)                                 AS completed_on_time,
    SUM(f.is_overdue)                                 AS overdue,
    SUM(f.decision = 'Revoke')                        AS revoked,
    SUM(f.is_privileged)                              AS privileged_items,
    ROUND(100.0 * SUM(f.is_completed) / COUNT(*), 1)  AS completion_pct,
    ROUND(100.0 * SUM(f.is_on_time)  / COUNT(*), 1)   AS on_time_pct,
    ROUND(100.0 * SUM(f.decision = 'Revoke') / NULLIF(SUM(f.is_completed), 0), 1) AS revoke_rate_pct
FROM fact_recert_item f
JOIN dim_identity i ON i.employee_id = f.employee_id
GROUP BY 1, 2;

-- KPI-05  Privileged access inventory & certification coverage
DROP VIEW IF EXISTS v_privileged_access;
CREATE VIEW v_privileged_access AS
SELECT
    g.grant_id,
    i.business_unit,
    a.app_name,
    g.role_name,
    i.employment_status,
    a.is_onecert_onboarded,
    EXISTS (SELECT 1 FROM fact_recert_item f
            WHERE f.grant_id = g.grant_id AND f.decision = 'Certify'
              AND f.completed_date >= DATE(p.as_of_date, '-120 day')) AS certified_last_120d
FROM fact_access_grant g
JOIN dim_identity    i ON i.employee_id = g.employee_id
JOIN dim_application a ON a.app_id = g.app_id
CROSS JOIN ctl_params p
WHERE g.is_privileged = 1 AND g.is_active = 1;

-- KPI-06  Segregation-of-Duties conflicts (toxic role combinations)
DROP VIEW IF EXISTS v_sod_conflicts;
CREATE VIEW v_sod_conflicts AS
SELECT
    s.rule_id,
    s.risk,
    i.employee_id,
    i.full_name,
    i.business_unit,
    a.app_name,
    ga.role_name AS role_a,
    gb.role_name AS role_b
FROM ref_sod_rule s
JOIN dim_application   a  ON a.app_name = s.app_name
JOIN fact_access_grant ga ON ga.app_id = a.app_id AND ga.role_name = s.role_a AND ga.is_active = 1
JOIN fact_access_grant gb ON gb.app_id = a.app_id AND gb.role_name = s.role_b AND gb.is_active = 1
                         AND gb.employee_id = ga.employee_id
JOIN dim_identity      i  ON i.employee_id = ga.employee_id;

-- KPI-07  Application governance coverage (CMDB vs OneCert)
DROP VIEW IF EXISTS v_app_coverage;
CREATE VIEW v_app_coverage AS
SELECT
    a.app_id,
    a.app_name,
    a.criticality_tier,
    a.owning_business_unit,
    a.is_regulated,
    a.is_onecert_onboarded,
    (a.app_owner_id IS NOT NULL)                                   AS has_owner,
    (SELECT COUNT(*) FROM fact_access_grant g WHERE g.app_id = a.app_id AND g.is_active = 1) AS active_grants
FROM dim_application a;
