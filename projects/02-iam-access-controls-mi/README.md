# 02 · IAM Access Controls MI

**Business question:** *Are access controls (ISO/IEC 27001:2022 A.5.15–A.5.18, A.8.2) working, and which accounts need action?*

[Live dashboard](https://FarisiMdzain.github.io/bi-portfolio/iam.html) · [Sample MI pack](reports/IAM_MI_Pack_2026-11.md) · [Metric dictionary](docs/metric_dictionary.md) · [MicroStrategy design](microstrategy/semantic_layer.md)

![dashboard](../../docs/screenshots/iam.png)

## Data flow

```mermaid
flowchart LR
  HR[HR identity feed] --> RAW
  CMDB[CMDB applications] --> RAW
  ENT[Entitlement store<br/>access grants] --> RAW
  SN[ServiceNow<br/>access requests] --> RAW
  OC[OneCert-style<br/>access recertification] --> RAW
  RAW[(raw_* tables<br/>loaded as-is)] --> DQ{DQ gate<br/>03_dq_checks.sql}
  DQ -- BLOCKER --> STOP[Publish stopped]
  DQ -- pass / WARN --> STAR[(Star schema<br/>01_model.sql)]
  STAR --> KPI[KPI views<br/>02_kpi_views.sql]
  KPI --> DASH[Dashboard / MSTR cubes]
  KPI --> PACK[Monthly MI pack]
  KPI --> EXC[Exception lists<br/>to Dept/Unit heads]
```

The dimension is **OD Dept/Unit** (GM-OD, OPERA, OSH, ICTD, CCU, EMDU, AMU, PMU, OMQI, STU). Applications are
PUNB-style systems: e-ORI, ADAM Procurement, Finance & GL, Financing & Collection System, M365, SIEM and others.
All people, accounts and figures are synthetic.

## Governed KPIs (synthetic results, as at 30 Nov 2026)

| ID | KPI | Result | RAG |
|---|---|---|---|
| KPI-01 | Leaver access revoked ≤ 1 day | 80.7% (target ≥ 95%) | 🔴 |
| KPI-02 | Orphaned accounts | 14, of which 7 on Tier-1 systems (target 0) | 🔴 |
| KPI-03 | Access request SLA attainment, 12 months | 91.0% | 🟢 |
| KPI-04 | Recertification on-time (last closed campaign) | 94.2% | 🟠 |
| KPI-05 | Privileged access certified in 120 days | 93.3% | 🔴 |
| KPI-06 | Segregation-of-duties conflicts (e.g. ADAM Requisitioner + PO Approver) | 8 | 🔴 |
| KPI-07 | Governance coverage (CMDB vs OneCert) | 12 of 14 apps onboarded, 1 without owner | 🟠 |

**What I would tell the ISMS Steering Committee:** request fulfilment meets SLA, but the leaver process is the weak
point. About one in five leaver grants is not removed within a day, and 14 are still active. The seven on Tier-1
systems (ADAM, Financing & Collection System) are escalated first.

## Data quality is designed in

The generator **deliberately seeds defects**: blank Dept/Unit, ServiceNow requests for unknown employees, and a CMDB
application with no owner. BLOCKER checks stop the publish. WARN checks publish and report the issue. Records with a
blank Dept/Unit are shown as `Unassigned`, not dropped.

## Files

| Path | What it is |
|---|---|
| `src/generate_data.py` | Seeded synthetic extracts: 520 identities, 14 apps, ~2.1k grants, ~730 requests, ~3.4k review items |
| `src/build_warehouse.py` | Load → DQ gate → model → KPIs → JSON + MI pack |
| `sql/01_model.sql` | Typed star schema, calendar and SoD rulebook |
| `sql/02_kpi_views.sql` | One view per KPI |
| `sql/03_dq_checks.sql` | Data-quality gate |
| `microstrategy/semantic_layer.md` | MSTR schema objects, metrics, cubes, security filters, dossier. §9 covers the ISMS cubes |
| `docs/metric_dictionary.md` | Definitions, owners, thresholds, ISO 27001 mapping |

```bash
python src/generate_data.py && python src/build_warehouse.py
```
