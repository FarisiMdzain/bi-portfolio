-- =====================================================================
-- 01_model.sql | ISMS_Reporting single-source extracts -> conformed model
-- Dialect: SQLite. Inputs: raw_* tables (TEXT, loaded 1:1 from CSV) and
-- ctl_params(as_of_date). Quarantine rules here match 03_dq_checks.sql.
-- =====================================================================

DROP TABLE IF EXISTS dim_unit;
CREATE TABLE dim_unit (unit TEXT PRIMARY KEY, unit_order INTEGER);
INSERT INTO dim_unit VALUES ('GM-OD',1),('OPERA',2),('OSH',3),('ICTD',4),('CCU',5),
                            ('EMDU',6),('AMU',7),('PMU',8),('OMQI',9),('STU',10);

DROP TABLE IF EXISTS dim_metric;
CREATE TABLE dim_metric AS
SELECT metric_id, metric_name, iso_ref, owner_unit, uom,
       CAST(target AS REAL)          AS target,
       CAST(amber_threshold AS REAL) AS amber_threshold,
       CAST(higher_is_better AS INTEGER) AS higher_is_better,
       data_source, effective_from, NULLIF(effective_to, '') AS effective_to
FROM raw_metric_catalogue;

-- One submission per metric+period (first received wins). % values outside 0-100 are quarantined.
DROP TABLE IF EXISTS fact_metric_value;
CREATE TABLE fact_metric_value AS
WITH ranked AS (
    SELECT v.*, ROW_NUMBER() OVER (PARTITION BY metric_id, period ORDER BY submitted_date, rowid) AS rn
    FROM raw_metric_values v
)
SELECT
    r.metric_id,
    r.period,
    CAST(r.value AS REAL)                                         AS value,
    DATE(r.period || '-01', '+1 month', '+14 day')                AS due_date,      -- 15th of following month
    DATE(r.submitted_date)                                        AS submitted_date,
    (DATE(r.submitted_date) <= DATE(r.period || '-01', '+1 month', '+14 day')) AS submitted_on_time,
    CASE
      WHEN m.higher_is_better = 1 AND CAST(r.value AS REAL) >= m.target          THEN 'Green'
      WHEN m.higher_is_better = 1 AND CAST(r.value AS REAL) >= m.amber_threshold THEN 'Amber'
      WHEN m.higher_is_better = 0 AND CAST(r.value AS REAL) <= m.target          THEN 'Green'
      WHEN m.higher_is_better = 0 AND CAST(r.value AS REAL) <= m.amber_threshold THEN 'Amber'
      ELSE 'Red'
    END                                                           AS rag,
    r.evidence_ref
FROM ranked r
JOIN dim_metric m ON m.metric_id = r.metric_id
WHERE r.rn = 1
  AND NOT (m.uom = '%' AND (CAST(r.value AS REAL) < 0 OR CAST(r.value AS REAL) > 100));

DROP TABLE IF EXISTS fact_capa;
CREATE TABLE fact_capa AS
SELECT
    c.capa_id, c.source, c.finding_type, c.iso_ref,
    COALESCE(NULLIF(c.owner_unit, ''), 'Unassigned')              AS owner_unit,
    DATE(c.raised_date)                                           AS raised_date,
    DATE(c.target_date)                                           AS target_date,
    DATE(NULLIF(c.closed_date, ''))                               AS closed_date,
    c.root_cause,
    CASE
      WHEN NULLIF(c.closed_date, '') IS NOT NULL AND c.closed_date <= c.target_date THEN 'Closed on time'
      WHEN NULLIF(c.closed_date, '') IS NOT NULL                                     THEN 'Closed late'
      WHEN c.target_date < p.as_of_date                                              THEN 'Overdue'
      ELSE 'Open (within target)'
    END                                                           AS status,
    CASE WHEN NULLIF(c.closed_date, '') IS NULL AND c.target_date < p.as_of_date
         THEN CAST(JULIANDAY(p.as_of_date) - JULIANDAY(c.target_date) AS INTEGER) END AS days_overdue
FROM raw_capa_register c CROSS JOIN ctl_params p;

DROP TABLE IF EXISTS fact_change;
CREATE TABLE fact_change AS
SELECT
    cr_id, change_type, system, requested_by_unit, risk,
    DATE(opened_date)                                             AS opened_date,
    STRFTIME('%Y-%m', opened_date)                                AS opened_month,
    DATE(NULLIF(cab_approved_date, ''))                           AS cab_approved_date,
    DATE(NULLIF(implemented_date, ''))                            AS implemented_date,
    outcome,
    -- unauthorised = non-standard change implemented without prior CAB approval
    (change_type <> 'Standard' AND NULLIF(implemented_date, '') IS NOT NULL
        AND (NULLIF(cab_approved_date, '') IS NULL OR cab_approved_date > implemented_date)) AS is_unauthorised,
    (outcome = 'Successful')                                      AS is_successful,
    (outcome IN ('Failed', 'Rolled back') OR change_type = 'Emergency') AS pir_required,
    (pir_done = 'Y')                                              AS pir_done
FROM raw_change_requests
WHERE outcome <> 'Scheduled';

DROP TABLE IF EXISTS fact_activity;
CREATE TABLE fact_activity AS
SELECT
    a.activity_id, a.activity, a.frequency, a.owner_unit, a.period,
    DATE(a.due_date) AS due_date, DATE(NULLIF(a.completed_date, '')) AS completed_date,
    (NULLIF(a.completed_date, '') IS NOT NULL AND a.completed_date <= a.due_date) AS on_time,
    CASE WHEN NULLIF(a.completed_date, '') IS NULL THEN 'Not done'
         WHEN a.completed_date <= a.due_date        THEN 'On time'
         ELSE 'Late' END AS status
FROM raw_activity_tracker a;

DROP TABLE IF EXISTS fact_awareness;
CREATE TABLE fact_awareness AS
SELECT unit, CAST(headcount AS INTEGER) AS headcount,
       CAST(completed_awareness AS INTEGER) AS completed,
       bulletin_issue, CAST(bulletin_acknowledged AS INTEGER) AS bulletin_ack
FROM raw_awareness;
