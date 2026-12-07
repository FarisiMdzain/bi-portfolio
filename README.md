# BI Portfolio: ISMS, IAM & Controls Reporting

**Muhammad Farisi bin Md Zain** · Kuala Lumpur · [Live dashboards](https://FarisiMdzain.github.io/bi-portfolio/) · **[Executive Summary](EXECUTIVE_SUMMARY.md)** · [Manual](MANUAL.md) · [Abbreviations](GLOSSARY.md)

[![build-and-reconcile](https://github.com/FarisiMdzain/bi-portfolio/actions/workflows/ci.yml/badge.svg)](https://github.com/FarisiMdzain/bi-portfolio/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-stdlib_only-3776AB) ![SQL](https://img.shields.io/badge/SQL-SQLite_%7C_ANSI-003B57) ![MicroStrategy](https://img.shields.io/badge/MicroStrategy-semantic_layer_design-D9232E) ![ISO 27001](https://img.shields.io/badge/ISO%2FIEC_27001-2022-0A7) ![Data](https://img.shields.io/badge/data-100%25_synthetic-lightgrey)

> I build reporting that holds up under audit. I'm an **ISO/IEC 27001:2022 Lead Auditor** who runs ISMS reporting
> and builds management dashboards for the Operations Division (OD) at PUNB. Every metric has one definition.
> Every publish passes validation. Every exception names the owner and the next action.

The portfolio uses **synthetic data** and **PUNB OD Dept/Unit codes** (GM-OD, OPERA, OSH, ICTD, CCU, EMDU, AMU, PMU,
OMQI, STU). It shows the work of a **BI Analyst in an IAM and controls function**.

| | Project | Answers the question | Live |
|---|---|---|---|
| 01 | [**ISMS Compliance & Security Metrics MI**](projects/01-isms-compliance-mi) | *Is the ISMS performing, are CAPA closed on time, and does the reporting arrive by the 15th?* | [Dashboard](https://FarisiMdzain.github.io/bi-portfolio/isms.html) |
| 02 | [**IAM Access Controls MI**](projects/02-iam-access-controls-mi) | *Are access controls working, and which accounts need action?* | [Dashboard](https://FarisiMdzain.github.io/bi-portfolio/iam.html) |
| 03 | [**BI Refresh Operations Monitor**](projects/03-bi-refresh-ops-monitor) | *Did every cube publish on time, with correct data?* | [Dashboard](https://FarisiMdzain.github.io/bi-portfolio/refresh.html) |
| 04 | [**OD Budget & Initiative Tracker**](projects/04-od-budget-initiative-tracker) | *Are OD initiatives spending in line with plan?* | [Dashboard](https://FarisiMdzain.github.io/bi-portfolio/budget.html) |

![ISMS Compliance dashboard](docs/screenshots/isms.png)

---

## How this maps to a BI Analyst (IAM and controls) role

| Role requirement | Where it is shown |
|---|---|
| Build and maintain IAM reporting solutions | [02](projects/02-iam-access-controls-mi): star schema, 7 KPIs, dashboard, [MI pack](projects/02-iam-access-controls-mi/reports/IAM_MI_Pack_2026-11.md) |
| Collate, validate and report metrics for governance | [01](projects/01-isms-compliance-mi): [metric dictionary](projects/01-isms-compliance-mi/docs/metric_dictionary.md), validation of owner submissions, versioned metric changes, [Management Review pack](projects/01-isms-compliance-mi/reports/ISMS_Management_Review_Pack_2026-11.md) |
| Monitor MicroStrategy cube refreshes and schedules, troubleshoot failures | [03](projects/03-bi-refresh-ops-monitor): SLA tracking, failure pareto, silent-failure detection, [runbook](projects/03-bi-refresh-ops-monitor/runbook.md) |
| MicroStrategy development and administration | [`semantic_layer.md`](projects/02-iam-access-controls-mi/microstrategy/semantic_layer.md): schema objects, metric syntax, IAM and ISMS cubes, security filters, subscriptions |
| Manual uploads, refresh and publish operations | [Upload validator](projects/03-bi-refresh-ops-monitor/src/manual_upload_validator.py) with data contracts. Publish pipelines that stop on a BLOCKER |
| Data integration: ServiceNow, OneCert, CMDB | 02 joins all three with the HR feed. 01 uses ServiceNow-style change records |
| Governance reporting and presentation | Management Review pack (clause 9.3), MI pack, health report, hold and resolution notices |

## Design principles

1. **A number must be defensible.** KPIs are computed in SQL and **recalculated independently** in [tests](tests/test_pipelines.py). CI fails if the two disagree.
2. **Validate before you consolidate.** Owner submissions and extracts pass data-quality checks. A BLOCKER stops the publish. A WARN is quarantined or flagged and reported.
3. **Reporting discipline is a KPI.** Submissions by the 15th and routine ISMS activities done on time are measured like any other control.
4. **Version metrics, don't overwrite them.** The SIRIM OFI on supplier review (A.5.22) changed SM-03 from Dec 2026 without rewriting history.
5. **"Succeeded" is not the same as "correct".** A cube that loads 41% of its usual rows is treated as a P1 failure.
6. **Minimise personal data.** Exception lists show IDs, not names (A.5.34).

## Run it (about 5 seconds, no installs)

```bash
python run_all.py      # generate data → validate → build models → publish → reconcile (11 tests)
```

Then open `docs/index.html`. Full step-by-step instructions (publishing, using each tab, updating, interview script) are in the **[Manual](MANUAL.md)**.

```
bi-portfolio/
├── projects/
│   ├── 01-isms-compliance-mi/            ISMS metrics, CAPA, changes, awareness, MR pack
│   ├── 02-iam-access-controls-mi/        IAM model, KPI views, DQ gate, MSTR design
│   ├── 03-bi-refresh-ops-monitor/        cube refresh monitor, upload validator, runbook
│   └── 04-od-budget-initiative-tracker/  budget vs commitment vs payment
├── docs/                                 GitHub Pages site (7 tabs incl. Abbreviations and Guide)
├── tools/                                glossary source + site-docs builder
├── tests/                                independent reconciliation tests
├── EXECUTIVE_SUMMARY.md · MANUAL.md · GLOSSARY.md
└── run_all.py
```

## About me

- **Now:** Executive, Operations Division, PUNB (Jul 2025–present). I run ISMS reporting and ISO/IEC 27001:2022 compliance
  (security metrics, IS awareness, CAPA, change requests, SIRIM audit follow-up). I also build OD management dashboards
  (Power BI, Power Query, Excel) on ADAM procurement and budget data.
- **Before:** Quality Engineer, Samsung Electronics Malaysia (2022–2024), incoming quality control for 3 production lines.
  Assistant Engineer, BESI APAC (2021–2022). SAP user at both.
- **Credentials:** B.Eng (Hons) Mechanical, UTeM · Google Data Analytics · Microsoft Power BI ·
  SIRIM ISO/IEC 27001:2022 Lead Auditor · AWS re/Start (in progress)

---
<sub>**All data in this repository is synthetic** and generated by seeded scripts. Dept/Unit codes and system names (ADAM, e-ORI)
are used for context only. No real records, findings, people, vendors or figures are published.</sub>
