# MicroStrategy implementation design: IAM Access Controls MI and ISMS Compliance MI

This document shows how the SQL model in `../sql/` would be put into **MicroStrategy**:
schema objects, metrics, Intelligent Cubes, refresh scheduling, security and the
dashboard (dossier). It is written the way I would hand it to a MSTR developer or
architect for review.

> The SQLite build in this repo is a stand-in for the organisation's reporting database.
> It lets the logic run and be tested anywhere. Every view in `02_kpi_views.sql`
> maps to one MSTR object, listed below.

---

## 1. Warehouse Catalog: logical tables

| Logical table | Source | Grain | Load pattern |
|---|---|---|---|
| `DIM_IDENTITY` | HR feed | 1 row per employee | Full refresh daily |
| `DIM_APPLICATION` | CMDB | 1 row per application | Full refresh daily |
| `DIM_DATE` | Generated | 1 row per day | Static |
| `FACT_ACCESS_GRANT` | Provisioning / entitlement store | 1 row per grant | Full snapshot daily |
| `FACT_ACCESS_REQUEST` | ServiceNow (RITM) | 1 row per request item | Incremental (opened ≥ D-7, upsert) |
| `FACT_RECERT_ITEM` | OneCert | 1 row per review item | Full refresh per campaign |
| `REF_SOD_RULE` | Control team (manual upload) | 1 row per rule | On change, via the upload validator |

## 2. Attributes and hierarchies

| Attribute | ID form | DESC form | Lookup | Parent |
|---|---|---|---|---|
| Dept/Unit | `business_unit` (GM-OD, OPERA, OSH, ICTD, CCU, EMDU, AMU, PMU, OMQI, STU) | same | `DIM_IDENTITY` | Division |
| Employee | `employee_id` | `employee_id` only (name not exposed, see §6) | `DIM_IDENTITY` | Dept/Unit |
| Employment Status | `employment_status` | same | `DIM_IDENTITY` | — |
| Application | `app_id` | `app_name` | `DIM_APPLICATION` | Criticality Tier |
| Criticality Tier | `criticality_tier` | "Tier " + id | `DIM_APPLICATION` | — |
| Role | `role_name` | same | `FACT_ACCESS_GRANT` | Application |
| Campaign | `campaign_id` | same | `FACT_RECERT_ITEM` | Quarter |
| Day → Month → Quarter → Year | `date_key` … | | `DIM_DATE` | Time hierarchy |
| Revocation Bucket | derived (CASE) | same | `V_LEAVER_REVOCATION` | — |

**User hierarchy for drilling:** `Division → Dept/Unit → Employee → Application → Role`.

## 3. Facts

| Fact | Expression | Source table |
|---|---|---|
| Grant Count | `1` | FACT_ACCESS_GRANT |
| Is Privileged | `is_privileged` | FACT_ACCESS_GRANT |
| Is Active | `is_active` | FACT_ACCESS_GRANT |
| Fulfilment Hours | `fulfilment_hours` | FACT_ACCESS_REQUEST |
| Within SLA | `sla_met` | FACT_ACCESS_REQUEST |
| Review Item Count | `1` | FACT_RECERT_ITEM |
| Completed On Time | `is_on_time` | FACT_RECERT_ITEM |
| Is Overdue | `is_overdue` | FACT_RECERT_ITEM |
| Days After Exit | `days_after_exit` | V_LEAVER_REVOCATION |

## 4. Metrics (MSTR syntax)

```text
-- Base metrics
[Requests Fulfilled]        = Count<Distinct=True>([Request]) {~+} <[F_Fulfilled Requests]>
[Requests Within SLA]       = Sum([Within SLA]) {~+}
[Review Items]              = Sum([Review Item Count]) {~+}
[Review Items On Time]      = Sum([Completed On Time]) {~+}
[Leaver Grants]             = Sum([Grant Count]) {~+} <[F_Leaver Grants]>

-- Conditional metrics (filter embedded in the metric)
[Leaver Grants Revoked <=1d] = Sum([Grant Count]) {~+} <[F_Revocation Bucket = Within 1 day]>
[Orphaned Accounts]          = Sum([Grant Count]) {~+} <[F_Revocation Bucket = Not revoked]>
[Privileged Grants Active]   = Sum([Grant Count]) {~+} <[F_Is Privileged] AND [F_Is Active]>

-- Compound metrics = the governed KPIs
[KPI-01 Leaver Revoked <=1d %]   = [Leaver Grants Revoked <=1d] / [Leaver Grants]
[KPI-03 Request SLA Attainment %]= [Requests Within SLA] / [Requests Fulfilled]
[KPI-04 Recert On-Time %]        = [Review Items On Time] / [Review Items]

-- Level (dimensionality) metric: division-wide denominator for "share of total"
[Review Items (OD)]            = Sum([Review Item Count]) {^}      -- report level ignored

-- Transformation metric: month-on-month movement
[Request SLA Attainment % (LM)]  = [KPI-03 Request SLA Attainment %] | [Last Month] |
[SLA Attainment MoM Δ]           = [KPI-03 Request SLA Attainment %] - [Request SLA Attainment % (LM)]

-- RAG thresholds are applied in the dossier as formatting on these metrics
--   Green ≥ 95, Amber ≥ 90, Red < 90  (KPI-01). See docs/metric_dictionary.md
```

## 5. Intelligent Cubes and refresh design

| Cube | Contents | Refresh trigger | SLA (published by) | Size |
|---|---|---|---|---|
| `IC_IAM_Entitlements` | Grants × Identity × Application, KPI-01/02/05/06 | **Event** `EVT_IAM_ETL_DONE` | 07:30 MYT | ~5k rows/day (demo) |
| `IC_IAM_Requests` | ServiceNow requests, KPI-03 | Event `EVT_SNOW_LOAD_DONE` | 07:30 MYT | incremental |
| `IC_IAM_Recertification` | OneCert items, KPI-04 | Time schedule 06:00 + on campaign close | 07:30 MYT | per campaign |
| `IC_CMDB_Coverage` | Application governance, KPI-07 | Time schedule Mon 06:00 | 08:00 Mon | small |

**Why event-triggered and not time-triggered:** an upstream delay then holds the
cube back instead of publishing stale or half-loaded data. The ETL fires the
event only after the data-quality gate (`03_dq_checks.sql`) passes with no BLOCKER.
That gate is the same "stop the publish" rule that `build_warehouse.py` applies.

Every refresh is watched by **Project 03: BI Refresh Operations Monitor**
(cube status, duration, row-count drift, SLA breach and failure triage).

## 6. Security

* **Security filter per user group:** `Dept/Unit In {?UserUnit}` gives each Dept/Unit head their own slice.
  The ISMS team (OPERA) and the CISO office have no filter.
* **Data minimisation:** employee **names are not exposed** in the dossier. Exceptions
  show `employee_id`. Resolving an ID to a name happens in the source system under
  its own access control. This follows ISO/IEC 27001:2022 A.5.34 (privacy and protection of PII).
* **ACLs:** only the BI admin group can publish cubes and edit schema objects. Consumers get "View"/"Execute" rights only.

## 7. Dossier layout (what the GitHub Pages dashboard mirrors)

1. **Chapter: Control Scorecard.** KPI tiles with RAG and a BU selector (panel stack).
2. **Chapter: Joiner-Mover-Leaver.** Revocation-timeliness distribution and the orphaned-account exception grid.
3. **Chapter: Request Fulfilment.** 12-month SLA trend and median fulfilment hours.
4. **Chapter: Recertification.** Campaign on-time % and in-flight campaign progress.
5. **Chapter: Privileged Access & SoD.** Uncertified privileged access by application and the SoD conflict list.
6. **Chapter: Data Quality & Coverage.** DQ gate results and CMDB-vs-OneCert onboarding.

**Distribution:** monthly **subscription** (PDF export of chapters 1–5) to the IAM
Governance Forum on business day 3. Exception grids are also sent daily as CSV to
control owners via email subscription.

## 8. Automation hooks (mstrio-py)

`projects/03-bi-refresh-ops-monitor/src/mstr_adapter.py` shows how cube status
would be read and a failed cube re-published through the MicroStrategy REST API
(`mstrio-py`). The demo runs in **offline mode** against simulated refresh logs.

---

## 9. ISMS Compliance MI (Project 01): cube design

| Cube | Grain | Key metrics | Refresh |
|---|---|---|---|
| `IC_ISMS_Security_Metrics` | metric × period | Value, RAG, Submitted by 15th | Event after the monthly ISMS_Reporting validation passes (by the 15th) |
| `IC_ISMS_CAPA_Register` | CAPA item | Open, Overdue, Closed on time, Days overdue | Daily 06:05 |
| `IC_ISMS_Change_Requests` | change request | Volume by type, Success %, Unauthorised | Daily 06:15 (ServiceNow CHG) |

```text
[Metrics On Target %]   = Sum([Is Green]) {~+} / Count([Metric Value]) {~+}
[Submissions On Time %] = Sum([Submitted On Time]) {~+} / Count([Metric Value]) {~+}
[Overdue CAPA]          = Count([CAPA]) {~+} <[F_Status = Overdue]>
[Unauthorised Changes]  = Sum([Is Unauthorised]) {~+} <[F_Last 90 Days]>
```

**Metric versioning:** `DIM_METRIC` carries `effective_from` / `effective_to`, so replacing
SM-03 with SM-03R from Dec 2026 keeps history intact. Old months still show SM-03 and new
months show SM-03R, with no rewrite of past reports.
