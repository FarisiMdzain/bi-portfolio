-- =====================================================================
-- budget_model.sql | Procurement export + initiative map + budget -> MI
-- Design rule (taken from real-world practice): the procurement export is
-- NEVER edited by hand. Initiative mapping lives in its own governed table,
-- so a fresh export can be dropped in and the whole model refreshes.
-- =====================================================================

-- PO header value (sum of lines) drives the procurement-threshold filter
DROP VIEW IF EXISTS v_po;
CREATE VIEW v_po AS
SELECT
    l.po_number,
    m.initiative_id,
    SUM(CAST(l.line_value_rm AS REAL))                    AS po_value_rm,
    SUM(CAST(l.gr_value_rm   AS REAL))                    AS gr_value_rm,
    SUM(CAST(l.paid_value_rm AS REAL))                    AS paid_value_rm,
    MIN(l.po_date)                                         AS po_date,
    CASE WHEN SUM(CAST(l.line_value_rm AS REAL)) > 300000
         THEN 'Above RM300K' ELSE 'RM300K and below' END  AS po_value_band
FROM raw_po_lines l
LEFT JOIN raw_initiative_po_map m ON m.po_number = l.po_number
GROUP BY l.po_number, m.initiative_id;

DROP VIEW IF EXISTS v_initiative_status;
CREATE VIEW v_initiative_status AS
SELECT
    i.initiative_id,
    i.initiative_name,
    i.unit,
    i.spend_type,                                           -- OPEX / CAPEX
    i.category,                                             -- Project / Routine
    CAST(i.approved_budget_rm AS REAL)                       AS budget_rm,
    COALESCE(SUM(p.po_value_rm), 0)                          AS committed_rm,
    COALESCE(SUM(p.gr_value_rm), 0)                          AS received_rm,
    COALESCE(SUM(p.paid_value_rm), 0)                        AS paid_rm,
    CAST(i.planned_progress_pct AS REAL)                     AS planned_pct,
    ROUND(100.0 * COALESCE(SUM(p.paid_value_rm), 0) / CAST(i.approved_budget_rm AS REAL), 1) AS utilisation_pct,
    ROUND(100.0 * COALESCE(SUM(p.paid_value_rm), 0) / CAST(i.approved_budget_rm AS REAL)
          - CAST(i.planned_progress_pct AS REAL), 1)        AS variance_pp,
    CASE
      WHEN COALESCE(SUM(p.po_value_rm), 0) > CAST(i.approved_budget_rm AS REAL) THEN 'Red'      -- over-committed
      WHEN ABS(100.0 * COALESCE(SUM(p.paid_value_rm), 0) / CAST(i.approved_budget_rm AS REAL)
               - CAST(i.planned_progress_pct AS REAL)) > 20                    THEN 'Red'
      WHEN ABS(100.0 * COALESCE(SUM(p.paid_value_rm), 0) / CAST(i.approved_budget_rm AS REAL)
               - CAST(i.planned_progress_pct AS REAL)) > 10                    THEN 'Amber'
      ELSE 'Green'
    END                                                      AS rag
FROM raw_initiatives i
LEFT JOIN v_po p ON p.initiative_id = i.initiative_id
GROUP BY i.initiative_id;

-- Reconciliation: every PO must map to exactly one initiative
DROP VIEW IF EXISTS v_unmapped_po;
CREATE VIEW v_unmapped_po AS
SELECT po_number, po_value_rm, po_date FROM v_po WHERE initiative_id IS NULL;
