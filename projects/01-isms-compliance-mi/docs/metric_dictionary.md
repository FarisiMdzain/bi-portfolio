# Metric dictionary: ISMS Compliance MI

This dictionary governs the metrics behind ISO/IEC 27001:2022 **clause 9.1 (Monitoring, measurement, analysis
and evaluation)**. It follows the organisation's *ISMS Monitoring* procedure. Each metric has one definition,
one owner Dept/Unit, one target and one data source. A metric is replaced by versioning it, never by editing history.

## A. Security metrics (submitted monthly by owners, due on the 15th of the following month)

| ID | Metric | Annex A | Owner | Target | Amber | Source | Effective |
|---|---|---|---|---|---|---|---|
| SM-01 | Critical patches applied within 30 days | A.8.8 | ICTD | ≥ 95% | ≥ 90% | Patch management console | 2026-01 → |
| SM-02 | Endpoints with active EDR protection | A.8.7 | ICTD | ≥ 98% | ≥ 95% | EDR console / CMDB | 2026-01 → |
| SM-03 | Changes implemented with an approved CR | A.8.32 | ICTD | 100% | ≥ 95% | ServiceNow CHG | 2026-01 → **2026-11** |
| SM-03R | Critical suppliers evaluated for IS requirements | A.5.22 | OPERA | 100% | ≥ 90% | Supplier evaluation register | **2026-12** → |
| SM-04 | User access reviews completed on time | A.5.18 | OPERA | ≥ 95% | ≥ 90% | OneCert / access review records | 2026-01 → |
| SM-05 | Backup restore tests successful | A.8.13 | ICTD | 100% | ≥ 90% | Backup restore test log | 2026-01 → |
| SM-06 | Phishing simulation click rate | A.6.3 | OPERA | ≤ 5% | ≤ 10% | Phishing simulation platform | 2026-01 → |
| SM-07 | Security incidents responded to within SLA | A.5.26 | ICTD | ≥ 90% | ≥ 80% | ServiceNow incident | 2026-01 → |
| SM-08 | Staff completed IS awareness (YTD) | A.6.3 | OPERA | ≥ 90% | ≥ 80% | LMS completion report | 2026-01 → |

## B. ISMS scorecard KPIs (computed by `src/build_isms.py`)

| KPI | Definition | Green | Amber |
|---|---|---|---|
| Security metrics on target | Metrics Green in the latest scored period / metrics submitted for that period | ≥ 85% | ≥ 70% |
| Metric submissions by the 15th | Submissions received on or before the 15th / submissions for the period | 100% | ≥ 90% |
| Overdue CAPA | CAPA not closed and past target date (Major NC 30 days, Minor NC 60, OFI 90) | 0 | ≤ 3 |
| CAPA closed within target | CAPA closed on or before target date / CAPA closed YTD | ≥ 90% | ≥ 80% |
| Unauthorised changes (90 days) | Non-standard changes implemented without prior CAB approval | 0 | ≤ 1 |
| Change success rate (90 days) | Changes with outcome *Successful* / changes implemented | ≥ 95% | ≥ 90% |
| IS awareness completion | Staff completed / headcount (all OD Dept/Units) | ≥ 90% | ≥ 80% |
| Routine ISMS activities on time | Activities completed by due date / activities due in the month | ≥ 95% | ≥ 85% |

## C. Rules

1. **Latest scored period** = the latest month whose submission deadline (the 15th) has passed. On 30 Nov 2026 that is Oct 2026.
2. **First submission wins.** Duplicates are flagged (DQ-03). A correction needs a documented resubmission.
3. **Out-of-range values are quarantined** (DQ-02), not silently capped. The owner is asked to resubmit.
4. **Versioning, not overwriting.** SM-03 ends in Nov 2026. SM-03R starts in Dec 2026. Reports for earlier months do not change.
5. **Thresholds** live in `THRESHOLDS` in `src/build_isms.py` and in this page. Both must change together, with approval.

## D. Change log

| Effective | Change | Reason | Approved by |
|---|---|---|---|
| 2026-12 | SM-03 replaced by SM-03R (A.5.22) | SIRIM surveillance audit OFI on supplier review (CAPA-26-071). Change control remains monitored through the change-request KPIs | ISMS Steering Committee (demo) |
| 2026-01 | v1.0 baseline, SM-01 to SM-08 | Annual ISMS objectives | ISMS Steering Committee (demo) |
