"""
Build the IAM Controls MI warehouse and publish outputs.

Pipeline (each step logs, and a failed BLOCKER data-quality check stops the publish):
  1. Load raw CSV extracts into SQLite as-is (raw_* tables, all TEXT)
  2. Run data-quality gate        (sql/03_dq_checks.sql)
  3. Build star schema            (sql/01_model.sql)
  4. Build governed KPI views     (sql/02_kpi_views.sql)
  5. Publish:
       - docs/data/iam.json                 -> feeds the GitHub Pages dashboard
       - reports/IAM_MI_Pack_<month>.md     -> monthly governance MI pack
       - data/warehouse/iam_mi.db           -> the SQLite warehouse itself

Standard library only, so it runs anywhere (laptop, CI runner, jump host).
Usage: python src/build_warehouse.py
"""
from __future__ import annotations

import csv
import json
import sqlite3
import statistics
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPO = ROOT.parent.parent
RAW = ROOT / "data" / "raw"
DB = ROOT / "data" / "warehouse" / "iam_mi.db"
AS_OF = "2026-11-30"

# RAG thresholds = the control appetite agreed with the control owner (see docs/metric_dictionary.md)
THRESHOLDS = {
    "leaver_1day_pct":   {"green": 95.0, "amber": 90.0, "higher_is_better": True},
    "orphaned_accounts": {"green": 0,    "amber": 5,    "higher_is_better": False},
    "sla_attainment_pct": {"green": 90.0, "amber": 80.0, "higher_is_better": True},
    "recert_on_time_pct": {"green": 95.0, "amber": 90.0, "higher_is_better": True},
    "priv_certified_pct": {"green": 98.0, "amber": 95.0, "higher_is_better": True},
    "sod_conflicts":     {"green": 0,    "amber": 3,    "higher_is_better": False},
}


def rag(metric: str, value: float | None) -> str:
    if value is None:
        return "n/a"
    t = THRESHOLDS[metric]
    if t["higher_is_better"]:
        return "Green" if value >= t["green"] else "Amber" if value >= t["amber"] else "Red"
    return "Green" if value <= t["green"] else "Amber" if value <= t["amber"] else "Red"


def log(msg: str) -> None:
    print(f"[build] {msg}")


def load_raw(con: sqlite3.Connection) -> None:
    for f in sorted(RAW.glob("*.csv")):
        table = "raw_" + f.stem
        with f.open(newline="", encoding="utf-8") as fh:
            rows = list(csv.reader(fh))
        header, body = rows[0], rows[1:]
        con.execute(f'DROP TABLE IF EXISTS "{table}"')
        con.execute(f'CREATE TABLE "{table}" ({", ".join(f"{c} TEXT" for c in header)})')
        con.executemany(f'INSERT INTO "{table}" VALUES ({",".join("?" * len(header))})', body)
        log(f"loaded {table:<28} {len(body):>6,} rows")
    con.execute("DROP TABLE IF EXISTS ctl_params")
    con.execute("CREATE TABLE ctl_params (as_of_date TEXT)")
    con.execute("INSERT INTO ctl_params VALUES (?)", (AS_OF,))


def run_dq(con: sqlite3.Connection) -> list[dict]:
    sql = (ROOT / "sql" / "03_dq_checks.sql").read_text()
    cur = con.execute(sql)
    cols = [c[0] for c in cur.description]
    results = [dict(zip(cols, r)) for r in cur.fetchall()]
    for r in results:
        status = "PASS" if r["failed_rows"] == 0 else ("FAIL" if r["severity"] == "BLOCKER" else "WARN")
        r["status"] = status
        log(f"DQ {r['check_id']} {status:<4} {r['failed_rows']:>4}  {r['description']}")
    return results


def q(con, sql, params=()):
    cur = con.execute(sql, params)
    cols = [c[0] for c in cur.description]
    return [dict(zip(cols, r)) for r in cur.fetchall()]


def pct(n, d):
    return round(100.0 * n / d, 1) if d else None


def bu_slice(con: sqlite3.Connection, bu: str | None) -> dict:
    """All dashboard aggregates for one OD dept/unit (None = whole Operations Division)."""
    f = "" if bu is None else "AND business_unit = :bu"
    p = {"bu": bu}

    lv = q(con, f"SELECT revocation_bucket b, COUNT(*) n FROM v_leaver_revocation WHERE 1=1 {f} GROUP BY 1 ORDER BY 1", p)
    lv_total = sum(r["n"] for r in lv)
    lv_1d = sum(r["n"] for r in lv if r["b"].startswith("1."))
    orphaned = sum(r["n"] for r in lv if r["b"].startswith("4."))

    sla = q(con, f"""SELECT opened_month m, SUM(fulfilled_requests) n, SUM(within_sla) ok,
                            ROUND(SUM(avg_fulfilment_hours*fulfilled_requests)/SUM(fulfilled_requests),1) avg_h
                     FROM v_request_sla_monthly WHERE opened_month >= '2025-12' {f} GROUP BY 1 ORDER BY 1""", p)
    # median fulfilment hours: computed in Python (SQLite has no MEDIAN)
    hrs = [r["h"] for r in q(con, f"""SELECT r.fulfilment_hours h FROM fact_access_request r
                       JOIN dim_identity i USING(employee_id)
                       WHERE r.request_type='New Access' AND r.fulfilled_at IS NOT NULL
                         AND r.opened_month >= '2025-12' {f.replace('business_unit', 'i.business_unit')}""", p)]
    sla_n, sla_ok = sum(r["n"] for r in sla), sum(r["ok"] for r in sla)

    rc = q(con, f"""SELECT campaign_id c, SUM(review_items) items, SUM(completed) done, SUM(completed_on_time) ontime,
                           SUM(overdue) overdue, SUM(revoked) revoked
                    FROM v_recert_campaign WHERE 1=1 {f} GROUP BY 1 ORDER BY 1""", p)
    closed = [r for r in rc if r["c"] != "CERT-2026-Q4"]
    last_closed = closed[-1] if closed else {"c": "n/a", "ontime": 0, "items": 0}

    pa = q(con, f"""SELECT app_name app, COUNT(*) total, SUM(certified_last_120d) certified
                    FROM v_privileged_access WHERE is_onecert_onboarded = 1 {f} GROUP BY 1 ORDER BY total DESC""", p)
    pa_total, pa_cert = sum(r["total"] for r in pa), sum(r["certified"] for r in pa)

    sod = q(con, f"SELECT COUNT(DISTINCT employee_id || rule_id) n FROM v_sod_conflicts WHERE 1=1 {f}", p)[0]["n"]

    kpis = {
        "leaver_1day_pct": pct(lv_1d, lv_total) if lv_total else None,
        "orphaned_accounts": orphaned,
        "sla_attainment_pct": pct(sla_ok, sla_n) if sla_n else None,
        "recert_on_time_pct": pct(last_closed["ontime"], last_closed["items"]) if last_closed["items"] else None,
        "priv_certified_pct": pct(pa_cert, pa_total) if pa_total else None,
        "sod_conflicts": sod,
    }
    return {
        "kpis": {k: {"value": v, "rag": rag(k, v)} for k, v in kpis.items()},
        "kpi_context": {
            "leaver_grants": lv_total, "requests": sla_n,
            "median_fulfilment_hours": round(statistics.median(hrs), 1) if hrs else None,
            "last_closed_campaign": last_closed["c"], "privileged_grants": pa_total,
        },
        "sla_trend": [{"month": r["m"], "pct": pct(r["ok"], r["n"]), "n": r["n"], "avg_h": r["avg_h"]} for r in sla],
        "recert": [{"campaign": r["c"], "items": r["items"], "completion_pct": pct(r["done"], r["items"]),
                    "on_time_pct": pct(r["ontime"], r["items"]), "overdue": r["overdue"],
                    "revoke_rate_pct": pct(r["revoked"], r["done"])} for r in rc],
        "leaver_buckets": [{"bucket": r["b"][3:], "count": r["n"]} for r in lv],
        "privileged_by_app": [{"app": r["app"], "total": r["total"], "certified": r["certified"],
                               "uncertified": r["total"] - r["certified"]} for r in pa],
    }


def mi_pack(out: dict) -> str:
    a = out["slices"]["All"]
    k, c = a["kpis"], a["kpi_context"]
    names = {
        "leaver_1day_pct": ("Leaver access revoked within 1 day", "%"),
        "orphaned_accounts": ("Orphaned accounts (leaver access still active)", ""),
        "sla_attainment_pct": ("Access request SLA attainment (12m)", "%"),
        "recert_on_time_pct": (f"Recertification on-time ({c['last_closed_campaign']})", "%"),
        "priv_certified_pct": ("Privileged access certified in last 120 days", "%"),
        "sod_conflicts": ("Segregation-of-Duties conflicts", ""),
    }
    icon = {"Green": "🟢", "Amber": "🟠", "Red": "🔴", "n/a": "⚪"}
    lines = [f"# IAM Access Controls MI Pack — business date {AS_OF}", "",
             "> Auto-generated by `src/build_warehouse.py`. **All data is synthetic.**", "",
             "## 1. Control scorecard (OD-wide)", "",
             "| KPI | Value | RAG | Threshold (Green / Amber) |", "|---|---:|:---:|---|"]
    for key, (label, unit) in names.items():
        t = THRESHOLDS[key]
        op = "≥" if t["higher_is_better"] else "≤"
        lines.append(f"| {label} | {k[key]['value']}{unit} | {icon[k[key]['rag']]} {k[key]['rag']} "
                     f"| {op}{t['green']}{unit} / {op}{t['amber']}{unit} |")
    lines += ["", "## 2. Scorecard by OD dept/unit", "",
              "| Dept/Unit | Leaver ≤1d | Orphaned | SLA | Recert on-time | Priv. certified | SoD |",
              "|---|---:|---:|---:|---:|---:|---:|"]
    for bu in out["business_units"]:
        kk = out["slices"][bu]["kpis"]
        lines.append(f"| {bu} | " + " | ".join(f"{icon[kk[m]['rag']]} {kk[m]['value']}" for m in names) + " |")
    lines += ["", "## 3. Exceptions requiring action", "",
              f"**Orphaned accounts:** {len(out['exceptions']['orphaned'])} grants still active after the user left.", "",
              "| Employee | Unit | Application | Privileged | Days since exit |", "|---|---|---|:---:|---:|"]
    for r in out["exceptions"]["orphaned"][:15]:
        lines.append(f"| {r['employee_id']} | {r['business_unit']} | {r['app_name']} | {'Y' if r['is_privileged'] else 'N'} | {r['days_after_exit']} |")
    lines += ["", f"**SoD conflicts:** {len(out['exceptions']['sod'])}", "",
              "| Rule | Employee | Unit | Application | Conflicting roles |", "|---|---|---|---|---|"]
    for r in out["exceptions"]["sod"]:
        lines.append(f"| {r['rule_id']} | {r['employee_id']} | {r['business_unit']} | {r['app_name']} | {r['role_a']} + {r['role_b']} |")
    lines += ["", "## 4. Data-quality gate", "", "| Check | Description | Severity | Failed rows | Status |",
              "|---|---|---|---:|---|"]
    for r in out["dq"]:
        lines.append(f"| {r['check_id']} | {r['description']} | {r['severity']} | {r['failed_rows']} | {r['status']} |")
    lines += ["", "## 5. Governance coverage (CMDB vs OneCert)", "",
              "| Application | Tier | Regulated | OneCert onboarded | Owner assigned | Active grants |",
              "|---|:---:|:---:|:---:|:---:|---:|"]
    for r in out["apps"]:
        yn = lambda b: "✅" if b else "❌"
        lines.append(f"| {r['app_name']} | {r['criticality_tier']} | {yn(r['is_regulated'])} | "
                     f"{yn(r['is_onecert_onboarded'])} | {yn(r['has_owner'])} | {r['active_grants']} |")
    return "\n".join(lines) + "\n"


def main() -> int:
    if not RAW.exists():
        log("raw data missing - run src/generate_data.py first"); return 1
    DB.parent.mkdir(parents=True, exist_ok=True)
    if DB.exists():
        DB.unlink()
    con = sqlite3.connect(DB)
    load_raw(con)

    dq = run_dq(con)
    blockers = [r for r in dq if r["status"] == "FAIL"]
    if blockers:
        log(f"PUBLISH STOPPED: {len(blockers)} BLOCKER data-quality check(s) failed"); return 2

    for f in ("01_model.sql", "02_kpi_views.sql"):
        con.executescript((ROOT / "sql" / f).read_text())
        log(f"executed sql/{f}")

    bus = [r["business_unit"] for r in q(con, "SELECT DISTINCT business_unit FROM dim_identity WHERE business_unit <> 'Unassigned' ORDER BY 1")]
    out = {
        "as_of": AS_OF,
        "generated_on": date.today().isoformat(),
        "synthetic_data": True,
        "thresholds": THRESHOLDS,
        "business_units": bus,
        "slices": {"All": bu_slice(con, None), **{b: bu_slice(con, b) for b in bus}},
        "exceptions": {
            "orphaned": q(con, """SELECT employee_id, business_unit, app_name, criticality_tier, is_privileged,
                                         termination_date, days_after_exit
                                  FROM v_orphaned_accounts ORDER BY is_privileged DESC, days_after_exit DESC"""),
            "sod": q(con, "SELECT rule_id, risk, employee_id, business_unit, app_name, role_a, role_b FROM v_sod_conflicts ORDER BY rule_id, employee_id"),
        },
        "apps": q(con, "SELECT * FROM v_app_coverage ORDER BY is_onecert_onboarded, has_owner, criticality_tier, app_name"),
        "dq": dq,
    }
    con.commit(); con.close()

    data_out = REPO / "docs" / "data" / "iam.json"
    data_out.parent.mkdir(parents=True, exist_ok=True)
    data_out.write_text(json.dumps(out, indent=1))
    data_out.with_suffix(".js").write_text("window.IAM_DATA = " + json.dumps(out) + ";\n")  # file:// friendly copy for the dashboard
    log(f"published {data_out.relative_to(REPO)}")

    rep = ROOT / "reports" / f"IAM_MI_Pack_{AS_OF[:7]}.md"
    rep.parent.mkdir(exist_ok=True)
    rep.write_text(mi_pack(out), encoding="utf-8")
    log(f"published {rep.relative_to(REPO)}")
    k = out["slices"]["All"]["kpis"]
    log("OD-wide: " + ", ".join(f"{m}={v['value']} ({v['rag']})" for m, v in k.items()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
