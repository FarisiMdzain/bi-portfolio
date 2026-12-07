# Runbook: Intelligent Cube refresh failure triage

**Scope:** daily refresh of IAM and operational MI cubes. **SLA:** every cube published by **07:30 MYT**.
**On duty:** BI Analyst (primary), BI Platform Admin (escalation).

## 07:00 morning check (10 minutes)

1. Run `python src/refresh_monitor.py --date <business date>` or open the Refresh Ops dashboard.
2. Every **P1** alert must be acknowledged by 07:15 in the ops channel.
3. **Do not circulate any dashboard built on a Red cube.** Send the hold notice (template below).
4. Work the alerts by severity. Log each one in the Ops Register (date, cube, cause, fix, minutes to recover).

## Decision tree

```
Cube not published?
├── error = SRC_FILE_MISSING ──► chase file owner ──► validate with manual_upload_validator.py ──► upload ──► re-publish
├── error = DB_TIMEOUT ────────► check DB locks/health with DBA ──► re-run ──► 2nd timeout in 7 days? raise capacity ticket
├── error = SCHEMA_CHANGE ─────► FREEZE cube ──► diff source DDL vs warehouse catalog ──► change request ──► update logical table ──► re-publish
├── error = AUTH_EXPIRED ──────► rotate connection credential via vault (never hard-code) ──► re-run
└── error = CUBE_MEMORY ───────► partition / incremental refresh, or raise governing limit via platform admin ──► re-publish

Cube published, but…
├── ROW_DRIFT (rows <70% or >150% of 14-day median) ──► treat as FAILED: hold dashboard, reconcile with source owner
├── SLA_BREACH (published after 07:30) ──► notify consumers, log breach, find upstream delay
└── DURATION_CREEP (slope ≥ +0.15 min/day over 30 days) ──► raise capacity/performance review BEFORE it breaches
```

## Why "silent failures" get P1

A cube that fails loudly is easy to spot. A cube that **succeeds with 40% of its
rows** shows management wrong control numbers. In IAM reporting, for example,
orphaned accounts would look like they dropped when they did not. Row-count drift
is therefore treated as a failure, not a warning.

## Communication templates

**Hold notice (P1):**
> *[IAM MI] The <dashboard> for business date <date> is on hold. Cause: <one line>. Next update by <time>. Please do not use yesterday's export for decisions.*

**Resolution notice:**
> *[IAM MI] <dashboard> re-published at <time>. Root cause: <cause>. Data reconciled to source (<rows> rows). No action needed from you.*

## Post-incident (same day)

* Record root cause and minutes to recover. The monitor tracks MTTR, and the trend is reported monthly.
* If the same error code appears 3 times in 30 days, open a problem ticket. The fix must remove the cause, not just restart the job.
