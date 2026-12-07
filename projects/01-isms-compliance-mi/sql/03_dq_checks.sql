-- =====================================================================
-- 03_dq_checks.sql | Validation of owner submissions BEFORE consolidation
-- BLOCKER = stop the publish; WARN = publish, quarantine/flag and report.
-- =====================================================================
SELECT 'DQ-01' AS check_id, 'Metric submission for a metric not in the catalogue' AS description, 'BLOCKER' AS severity,
       (SELECT COUNT(*) FROM raw_metric_values v
         WHERE NOT EXISTS (SELECT 1 FROM raw_metric_catalogue c WHERE c.metric_id = v.metric_id)) AS failed_rows
UNION ALL
SELECT 'DQ-02', 'Percentage metric outside 0-100 (quarantined, owner asked to resubmit)', 'WARN',
       (SELECT COUNT(*) FROM raw_metric_values v JOIN raw_metric_catalogue c USING (metric_id)
         WHERE c.uom = '%' AND (CAST(v.value AS REAL) < 0 OR CAST(v.value AS REAL) > 100))
UNION ALL
SELECT 'DQ-03', 'Duplicate submission for the same metric and period (first received kept)', 'WARN',
       (SELECT COUNT(*) - COUNT(DISTINCT metric_id || period) FROM raw_metric_values)
UNION ALL
SELECT 'DQ-04', 'Duplicate CAPA or change request IDs', 'BLOCKER',
       (SELECT COUNT(*) - COUNT(DISTINCT capa_id) FROM raw_capa_register)
     + (SELECT COUNT(*) - COUNT(DISTINCT cr_id) FROM raw_change_requests)
UNION ALL
SELECT 'DQ-05', 'CAPA closed before it was raised', 'BLOCKER',
       (SELECT COUNT(*) FROM raw_capa_register WHERE closed_date <> '' AND closed_date < raised_date)
UNION ALL
SELECT 'DQ-06', 'CAPA without an accountable owner unit', 'WARN',
       (SELECT COUNT(*) FROM raw_capa_register WHERE TRIM(COALESCE(owner_unit, '')) = '')
UNION ALL
SELECT 'DQ-07', 'Change implemented before it was opened', 'BLOCKER',
       (SELECT COUNT(*) FROM raw_change_requests WHERE implemented_date <> '' AND implemented_date < opened_date)
UNION ALL
SELECT 'DQ-08', 'Unit code not in the OD dept/unit list', 'WARN',
       (SELECT COUNT(*) FROM (SELECT owner_unit u FROM raw_activity_tracker UNION ALL SELECT unit FROM raw_awareness
                              UNION ALL SELECT owner_unit FROM raw_metric_catalogue) x
         WHERE u NOT IN ('GM-OD','OPERA','OSH','ICTD','CCU','EMDU','AMU','PMU','OMQI','STU'));
