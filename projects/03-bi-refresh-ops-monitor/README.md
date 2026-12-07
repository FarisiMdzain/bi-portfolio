# 03 · BI Refresh Operations Monitor

**Business question:** *At 07:00, did every Intelligent Cube publish before the 07:30 SLA, with correct data? If not, what do I do next?*

[Live dashboard](https://FarisiMdzain.github.io/bi-portfolio/refresh.html) · [Sample health report](reports/Refresh_Health_2026-11-30.md) · [Runbook](runbook.md)

![dashboard](../../docs/screenshots/refresh.png)

## What it catches

| Signal | How it is detected | Severity |
|---|---|---|
| Cube not published | No successful attempt for the business date | P1 |
| **Silent failure** | Status *SUCCESS* but rows loaded are outside 0.70–1.50× the 14-day median | **P1** |
| Late publish | Final success after 07:30 | P2 |
| Recovered failure | First attempt failed, re-run succeeded (counts against first-time success) | P3 |
| **Duration creep** | 30-day slope of refresh duration ≥ +0.15 min/day, flagged *before* it breaches | P3 |

On the sample business date (30 Nov), the monitor raises:
- **P1** `IC_IAM_Entitlements`: refresh "succeeded" with **41% of normal rows**. The dashboard is held.
- **P1** `IC_Vulnerability_Aging`: not published (cube memory limit).
- **P3** `IC_Vulnerability_Aging`: duration has risen about 0.2 min/day for 30 days. That explains the memory failure and was visible weeks earlier.

## Components

| File | Purpose |
|---|---|
| `src/simulate_refresh_logs.py` | 91 days of refresh history for 10 cubes (IAM, ISMS and ICT cubes owned by OPERA, ICTD and OMQI), with seeded incidents (late files, DB timeout, schema change, expired credential, memory) |
| `src/refresh_monitor.py` | Collapses attempts into daily outcomes, computes SLA / first-time success / MTTR / pareto, detects drift and creep, writes the health report |
| `src/manual_upload_validator.py` | Checks business-supplied files against a JSON **data contract** before upload: columns, blanks, allowed values, patterns, duplicate keys, row-count change |
| `contracts/*.contract.json` | The contract per manual-upload cube |
| `src/mstr_adapter.py` | Offline status from logs. Live mode sketches re-publishing a cube with `mstrio-py` (credentials from environment variables, never hard-coded) |
| `runbook.md` | Decision tree per error code, communication templates, post-incident rule |

```bash
python src/simulate_refresh_logs.py
python src/refresh_monitor.py --date 2026-11-30
python src/manual_upload_validator.py contracts/sod_rulebook.contract.json samples/sod_rulebook_bad.csv
```
