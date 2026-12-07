# Metric dictionary: IAM Controls MI

Every KPI has **one definition, one owner and one threshold**, agreed before it
appears on a dashboard. This is the "metrics governance" part of the job. If two
reports disagree, this page decides which one is right.

| ID | KPI | Definition (numerator / denominator) | Source | Control objective | ISO/IEC 27001:2022 | Green | Amber | Frequency |
|---|---|---|---|---|---|---|---|---|
| KPI-01 | Leaver access revoked ≤ 1 day | Leaver grants revoked ≤ 1 day after termination / all leaver grants (granted before exit) | HR + Entitlements | Access removed promptly at exit | A.5.18, A.6.5 | ≥ 95% | ≥ 90% | Daily |
| KPI-02 | Orphaned accounts | Count of leaver grants with no revocation at business date | HR + Entitlements | No active access for leavers | A.5.18 | 0 | ≤ 5 | Daily |
| KPI-03 | Access request SLA attainment | "New Access" requests fulfilled within SLA (Tier 1: 48h, others: 72h) / requests fulfilled, rolling 12 months | ServiceNow | Timely, approved provisioning | A.5.15, A.5.18 | ≥ 90% | ≥ 80% | Monthly |
| KPI-04 | Recertification on-time | Review items completed on or before due date / review items, last **closed** campaign | OneCert | Periodic access review | A.5.18 | ≥ 95% | ≥ 90% | Per campaign |
| KPI-05 | Privileged access certified | Active privileged grants (OneCert-onboarded apps) certified in last 120 days / active privileged grants | Entitlements + OneCert | Privileged access reviewed quarterly | A.8.2 | ≥ 98% | ≥ 95% | Monthly |
| KPI-06 | SoD conflicts | Distinct (employee, SoD rule) pairs holding both conflicting roles | Entitlements + SoD rulebook | Segregation of duties | A.5.3 | 0 | ≤ 3 | Daily |
| KPI-07 | Governance coverage | Applications onboarded to OneCert with an accountable owner / applications in CMDB | CMDB + OneCert | Every app is in the review scope | A.5.9, A.5.15 | 100% | ≥ 90% | Monthly |

## Rules that stop metric drift

1. **Business date, not run date.** All KPIs use `ctl_params.as_of_date`. A re-run of last month gives last month's numbers.
2. **In-flight campaigns are never scored.** KPI-04 uses the last *closed* campaign. The open campaign is shown as progress only.
3. **Unknown keys are surfaced, not dropped.** Requests for unknown employees appear as `Unknown identity` and as a DQ warning (DQ-04). They are not silently removed by an inner join.
4. **Thresholds live in one place:** `THRESHOLDS` in `src/build_warehouse.py`, mirrored here. Changing them needs control-owner sign-off and is logged in the change log below.

## Change log

| Date | Change | Approved by |
|---|---|---|
| 2026-11-30 | v1.0 baseline: KPI-01 to KPI-07 | IAM Governance Forum (demo) |
