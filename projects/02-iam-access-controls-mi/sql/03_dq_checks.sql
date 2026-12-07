-- =====================================================================
-- 03_dq_checks.sql  |  Data-quality gate run BEFORE any dashboard publish
-- Each check returns one row: check_id, description, severity, failed_rows.
-- severity = BLOCKER -> publish is stopped; WARN -> publish, flag in MI pack.
-- =====================================================================
SELECT 'DQ-01' AS check_id, 'Grants referencing an employee not in HR feed' AS description,
       'BLOCKER' AS severity,
       (SELECT COUNT(*) FROM raw_access_grants g
         WHERE NOT EXISTS (SELECT 1 FROM raw_hr_identities h WHERE h.employee_id = g.employee_id)) AS failed_rows
UNION ALL
SELECT 'DQ-02', 'Grants referencing an application not in CMDB', 'BLOCKER',
       (SELECT COUNT(*) FROM raw_access_grants g
         WHERE NOT EXISTS (SELECT 1 FROM raw_cmdb_applications a WHERE a.app_id = g.app_id))
UNION ALL
SELECT 'DQ-03', 'Duplicate grant_id in entitlement extract', 'BLOCKER',
       (SELECT COUNT(*) - COUNT(DISTINCT grant_id) FROM raw_access_grants)
UNION ALL
SELECT 'DQ-04', 'ServiceNow requests for unknown employee_id', 'WARN',
       (SELECT COUNT(*) FROM raw_servicenow_requests r
         WHERE NOT EXISTS (SELECT 1 FROM raw_hr_identities h WHERE h.employee_id = r.employee_id))
UNION ALL
SELECT 'DQ-05', 'HR identities with blank business unit', 'WARN',
       (SELECT COUNT(*) FROM raw_hr_identities WHERE TRIM(COALESCE(business_unit, '')) = '')
UNION ALL
SELECT 'DQ-06', 'CMDB applications without an accountable owner', 'WARN',
       (SELECT COUNT(*) FROM raw_cmdb_applications WHERE TRIM(COALESCE(app_owner_id, '')) = '')
UNION ALL
SELECT 'DQ-07', 'Requests fulfilled before they were opened', 'BLOCKER',
       (SELECT COUNT(*) FROM raw_servicenow_requests
         WHERE fulfilled_at <> '' AND fulfilled_at < opened_at)
UNION ALL
SELECT 'DQ-08', 'Review items whose grant is missing from entitlement extract', 'BLOCKER',
       (SELECT COUNT(*) FROM raw_onecert_reviews v
         WHERE NOT EXISTS (SELECT 1 FROM raw_access_grants g WHERE g.grant_id = v.grant_id))
UNION ALL
SELECT 'DQ-09', 'Grants revoked before they were granted', 'BLOCKER',
       (SELECT COUNT(*) FROM raw_access_grants
         WHERE revoked_date <> '' AND revoked_date < granted_date);
