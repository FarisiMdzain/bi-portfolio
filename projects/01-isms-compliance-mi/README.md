# 01 · ISMS Compliance & Security Metrics MI

**Business question:** *Is our ISO/IEC 27001 ISMS performing, are corrective actions closed on time, and does the reporting itself arrive on time?*

[Live dashboard](https://FarisiMdzain.github.io/bi-portfolio/isms.html) · [Sample Management Review pack](reports/ISMS_Management_Review_Pack_2026-11.md) · [Metric dictionary](docs/metric_dictionary.md)

![dashboard](../../docs/screenshots/isms.png)

## Why this project

In my current role I run ISMS routine reporting for the Operations Division (OD): security metrics, IS awareness,
CAPA, change requests and SIRIM audit follow-up. This project rebuilds that reporting as a governed BI pipeline,
using **synthetic data** and PUNB OD Dept/Unit codes (GM-OD, OPERA, OSH, ICTD, CCU, EMDU, AMU, PMU, OMQI, STU).
The same skills apply to IAM and controls reporting: collecting metrics from many owners, validating them,
governing their definitions, and reporting to management.

## Data flow

```mermaid
flowchart LR
  subgraph ISMS_Reporting [ISMS_Reporting single-source workbook, by the 15th]
    MC[Metric catalogue] --- MV[Metric submissions]
    CA[CAPA register] --- CR[Change requests - ServiceNow CHG]
    AW[Awareness] --- AT[Routine activity tracker]
  end
  ISMS_Reporting --> DQ{Validation<br/>03_dq_checks.sql}
  DQ -- BLOCKER --> STOP[Publish stopped]
  DQ -- PASS / WARN, quarantine --> M[(Model<br/>01_model.sql)]
  M --> K[KPI views<br/>02_kpi_views.sql]
  K --> D[ISMS dashboard tab]
  K --> MR[Management Review pack<br/>clause 9.3]
```

## Results on the synthetic data (as at 30 Nov 2026)

| KPI | Value | RAG | Story |
|---|---|:---:|---|
| Security metrics on target (Oct) | 4 of 8 | 🔴 | Patching and EDR recovered. Awareness and phishing still below target |
| Metric submissions by the 15th | 87.5% | 🔴 | Up from 25–75% a month in H1 after moving to one single-source workbook |
| Overdue CAPA | 14 | 🔴 | PMU has the most (3). Includes the SIRIM A.5.22 OFI owned by OPERA |
| CAPA closed within target | 84.9% | 🟠 | |
| Unauthorised changes (90 days) | 0 | 🟢 | 4 earlier in the year, none since early August |
| Routine ISMS activities on time (Nov) | 100% | 🟢 | Was 53.5% across H1 |

## What it shows for the target role

| Role requirement | Evidence here |
|---|---|
| Collate, validate and report metrics for governance | Metric catalogue with owner and target, 8 validation checks, versioned metric changes |
| Data integration | Six sources joined, including ServiceNow-style change records |
| Stakeholder reporting | Management Review pack structured as clause 9.3 inputs, with decisions requested |
| MicroStrategy | Cube and metric design in [`semantic_layer.md` §9](../02-iam-access-controls-mi/microstrategy/semantic_layer.md) |

## Files

| Path | What it is |
|---|---|
| `src/generate_data.py` | Seeded synthetic records, including deliberate data defects |
| `src/build_isms.py` | Load → validate → model → KPIs → JSON + Management Review pack |
| `sql/01_model.sql` | Model with quarantine and deduplication rules |
| `sql/02_kpi_views.sql` | Governed KPI views |
| `sql/03_dq_checks.sql` | Validation of owner submissions |
| `docs/metric_dictionary.md` | Definitions, owners, targets, Annex A mapping, change log |

```bash
python src/generate_data.py && python src/build_isms.py
```
