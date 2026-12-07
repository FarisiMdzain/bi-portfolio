-- =====================================================================
-- 02_kpi_views.sql | Governed ISMS KPIs (ISO/IEC 27001:2022 clause 9.1)
-- One view per KPI in docs/metric_dictionary.md
-- =====================================================================

-- ISMS-K1  Security metrics on target, per metric per period (heat-table source)
DROP VIEW IF EXISTS v_metric_status;
CREATE VIEW v_metric_status AS
SELECT m.metric_id, m.metric_name, m.iso_ref, m.owner_unit, m.target, m.amber_threshold, m.higher_is_better,
       v.period, v.value, v.rag, v.submitted_on_time, v.due_date, v.submitted_date
FROM fact_metric_value v JOIN dim_metric m USING (metric_id);

-- ISMS-K2  Reporting timeliness: submissions received by the 15th, by period
DROP VIEW IF EXISTS v_submission_timeliness;
CREATE VIEW v_submission_timeliness AS
SELECT period, COUNT(*) AS submissions, SUM(submitted_on_time) AS on_time,
       ROUND(100.0 * SUM(submitted_on_time) / COUNT(*), 1) AS on_time_pct
FROM fact_metric_value GROUP BY period;

-- ISMS-K3/K4  CAPA status by unit and finding type
DROP VIEW IF EXISTS v_capa_unit;
CREATE VIEW v_capa_unit AS
SELECT owner_unit, finding_type,
       COUNT(*)                                        AS raised,
       SUM(status IN ('Open (within target)','Overdue')) AS open_items,
       SUM(status = 'Overdue')                         AS overdue,
       SUM(status = 'Closed on time')                  AS closed_on_time,
       SUM(status LIKE 'Closed%')                      AS closed
FROM fact_capa GROUP BY owner_unit, finding_type;

-- ISMS-K5  Change management (ServiceNow CHG), monthly
DROP VIEW IF EXISTS v_change_monthly;
CREATE VIEW v_change_monthly AS
SELECT opened_month,
       SUM(change_type = 'Standard')  AS standard,
       SUM(change_type = 'Normal')    AS normal,
       SUM(change_type = 'Emergency') AS emergency,
       COUNT(*)                       AS total,
       SUM(is_successful)             AS successful,
       SUM(is_unauthorised)           AS unauthorised,
       ROUND(100.0 * SUM(is_successful) / COUNT(*), 1) AS success_pct
FROM fact_change GROUP BY opened_month;

-- ISMS-K7  Routine ISMS activities completed on schedule, by month
DROP VIEW IF EXISTS v_activity_monthly;
CREATE VIEW v_activity_monthly AS
SELECT period, COUNT(*) AS due, SUM(on_time) AS on_time, SUM(status = 'Late') AS late,
       SUM(status = 'Not done') AS not_done, ROUND(100.0 * SUM(on_time) / COUNT(*), 1) AS on_time_pct
FROM fact_activity GROUP BY period;
