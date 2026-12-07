"""
Build the ISMS Compliance & Security Metrics MI and publish it.

  1. Load the ISMS_Reporting extracts as-is (raw_* tables)
  2. Validate owner submissions        (sql/03_dq_checks.sql) - BLOCKER stops the publish
  3. Build the model                   (sql/01_model.sql)     - duplicates/out-of-range quarantined
  4. Governed KPI views                (sql/02_kpi_views.sql)
  5. Publish:
       docs/data/isms.json (+ .js)                      -> "ISMS Compliance" dashboard tab
       reports/ISMS_Management_Review_Pack_<month>.md   -> clause 9.3 management review input

Standard library only.  Usage: python src/build_isms.py
"""
from __future__ import annotations

import csv
import json
import sqlite3
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPO = ROOT.parent.parent
RAW = ROOT / "data" / "raw"
AS_OF = "2026-11-30"
LATEST_PERIOD = "2026-10"    # latest period whose submission deadline (15 Nov) has passed
UNITS = ["GM-OD", "OPERA", "OSH", "ICTD", "CCU", "EMDU", "AMU", "PMU", "OMQI", "STU"]

THRESHOLDS = {   # agreed with the ISMS Steering Committee (see docs/metric_dictionary.md)
    "metrics_on_target_pct":   {"green": 85, "amber": 70, "higher_is_better": True},
    "submissions_on_time_pct": {"green": 100, "amber": 90, "higher_is_better": True},
    "overdue_capa":            {"green": 0, "amber": 3, "higher_is_better": False},
    "capa_closed_on_time_pct": {"green": 90, "amber": 80, "higher_is_better": True},
    "unauthorised_changes_90d": {"green": 0, "amber": 1, "higher_is_better": False},
    "change_success_pct_90d":  {"green": 95, "amber": 90, "higher_is_better": True},
    "awareness_pct":           {"green": 90, "amber": 80, "higher_is_better": True},
    "activities_on_time_pct":  {"green": 95, "amber": 85, "higher_is_better": True},
}
LABELS = {
    "metrics_on_target_pct": "Security metrics on target",
    "submissions_on_time_pct": "Metric submissions by the 15th",
    "overdue_capa": "Overdue CAPA",
    "capa_closed_on_time_pct": "CAPA closed within target date",
    "unauthorised_changes_90d": "Unauthorised changes (90 days)",
    "change_success_pct_90d": "Change success rate (90 days)",
    "awareness_pct": "IS awareness completion",
    "activities_on_time_pct": "Routine ISMS activities on time (Nov)",
}


def rag(k: str, v):
    if v is None:
        return "n/a"
    t = THRESHOLDS[k]
    if t["higher_is_better"]:
        return "Green" if v >= t["green"] else "Amber" if v >= t["amber"] else "Red"
    return "Green" if v <= t["green"] else "Amber" if v <= t["amber"] else "Red"


def log(m):
    print(f"[isms] {m}")


def q(con, sql, p=()):
    cur = con.execute(sql, p)
    cols = [c[0] for c in cur.description]
    return [dict(zip(cols, r)) for r in cur.fetchall()]


def pct(n, d):
    return round(100.0 * n / d, 1) if d else None


def load(con):
    for f in sorted(RAW.glob("*.csv")):
        with f.open(newline="", encoding="utf-8") as fh:
            rows = list(csv.reader(fh))
        t = "raw_" + f.stem
        con.execute(f'CREATE TABLE "{t}" ({", ".join(c + " TEXT" for c in rows[0])})')
        con.executemany(f'INSERT INTO "{t}" VALUES ({",".join("?" * len(rows[0]))})', rows[1:])
        log(f"loaded {t:<24} {len(rows) - 1:>5} rows")
    con.execute("CREATE TABLE ctl_params (as_of_date TEXT)")
    con.execute("INSERT INTO ctl_params VALUES (?)", (AS_OF,))


def compute_kpis(con) -> dict:
    latest = q(con, "SELECT rag, submitted_on_time FROM v_metric_status WHERE period = ?", (LATEST_PERIOD,))
    capa = q(con, "SELECT status FROM fact_capa")
    closed = [c for c in capa if c["status"].startswith("Closed")]
    chg = q(con, "SELECT is_unauthorised, is_successful FROM fact_change WHERE opened_date > DATE(?, '-90 day')", (AS_OF,))
    aw = q(con, "SELECT SUM(headcount) hc, SUM(completed) c FROM fact_awareness")[0]
    act = q(con, "SELECT on_time FROM fact_activity WHERE period = '2026-11'")
    k = {
        "metrics_on_target_pct": pct(sum(r["rag"] == "Green" for r in latest), len(latest)),
        "submissions_on_time_pct": pct(sum(r["submitted_on_time"] for r in latest), len(latest)),
        "overdue_capa": sum(c["status"] == "Overdue" for c in capa),
        "capa_closed_on_time_pct": pct(sum(c["status"] == "Closed on time" for c in closed), len(closed)),
        "unauthorised_changes_90d": sum(c["is_unauthorised"] for c in chg),
        "change_success_pct_90d": pct(sum(c["is_successful"] for c in chg), len(chg)),
        "awareness_pct": pct(aw["c"], aw["hc"]),
        "activities_on_time_pct": pct(sum(a["on_time"] for a in act), len(act)),
    }
    return {key: {"value": v, "rag": rag(key, v), "label": LABELS[key]} for key, v in k.items()}


def mr_pack(o: dict) -> str:
    icon = {"Green": "🟢", "Amber": "🟠", "Red": "🔴", "n/a": "⚪"}
    k = o["kpis"]
    L = [f"# ISMS Management Review Pack: data as at {AS_OF}", "",
         "> Input to ISO/IEC 27001:2022 clause 9.3 Management Review. Auto-generated by `src/build_isms.py`. **All data is synthetic.**", "",
         "## 1. ISMS performance scorecard (clause 9.1)", "", "| KPI | Value | RAG | Green / Amber |", "|---|---:|:---:|---|"]
    for key, v in k.items():
        t = THRESHOLDS[key]; op = "≥" if t["higher_is_better"] else "≤"; u = "%" if "pct" in key else ""
        L.append(f"| {v['label']} | {v['value']}{u} | {icon[v['rag']]} {v['rag']} | {op}{t['green']}{u} / {op}{t['amber']}{u} |")
    L += ["", f"## 2. Security metrics, period {LATEST_PERIOD} (ISMS Monitoring procedure)", "",
          "| ID | Metric | Annex A | Owner | Target | Value | RAG | Submitted by 15th |", "|---|---|---|---|---:|---:|:---:|:---:|"]
    for m in o["metrics"]:
        v = m["values"].get(LATEST_PERIOD)
        if not v:
            continue
        op = "≥" if m["higher_is_better"] else "≤"
        L.append(f"| {m['metric_id']} | {m['metric_name']} | {m['iso_ref']} | {m['owner_unit']} | {op}{m['target']:g}% | "
                 f"{v['value']}% | {icon[v['rag']]} | {'✅' if v['on_time'] else '❌ late'} |")
    L += ["", "## 3. Changes to the metric set (governance log)", "", "| Effective | Change | Reason |", "|---|---|---|"]
    L += [f"| {c['effective']} | {c['change']} | {c['reason']} |" for c in o["metric_change_log"]]
    L += ["", "## 4. Nonconformities and corrective actions (clause 10.2)", "",
          "| Unit | Raised | Open | Overdue | Closed on time |", "|---|---:|---:|---:|---:|"]
    for u in o["capa_by_unit"]:
        L.append(f"| {u['owner_unit']} | {u['raised']} | {u['open_items']} | {u['overdue']} | {u['closed_on_time']} |")
    L += ["", "**Overdue CAPA (oldest first):**", "", "| CAPA | Source | Type | Ref | Unit | Target date | Days overdue |", "|---|---|---|---|---|---|---:|"]
    for c in sorted([c for c in o["capa"] if c["status"] == "Overdue"], key=lambda c: -c["days_overdue"]):
        L.append(f"| {c['capa_id']} | {c['source']} | {c['finding_type']} | {c['iso_ref']} | {c['owner_unit']} | {c['target_date']} | {c['days_overdue']} |")
    L += ["", "## 5. Data-quality checks on owner submissions", "", "| Check | Description | Severity | Rows | Status |", "|---|---|---|---:|---|"]
    L += [f"| {d['check_id']} | {d['description']} | {d['severity']} | {d['failed_rows']} | {d['status']} |" for d in o["dq"]]
    L += ["", "## 6. Decisions requested from management", "",
          "1. Endorse the SM-03 metric replacement (Supplier evaluation, A.5.22) effective Dec 2026.",
          "2. Escalate overdue CAPA older than 60 days to the dept/unit heads named above.",
          "3. Confirm that the single-source ISMS_Reporting workbook is updated by the 15th of each month."]
    return "\n".join(L) + "\n"


def main() -> int:
    con = sqlite3.connect(":memory:")
    load(con)
    dq = q(con, (ROOT / "sql" / "03_dq_checks.sql").read_text())
    for d in dq:
        d["status"] = "PASS" if d["failed_rows"] == 0 else ("FAIL" if d["severity"] == "BLOCKER" else "WARN")
        log(f"DQ {d['check_id']} {d['status']:<4} {d['failed_rows']:>3}  {d['description']}")
    if any(d["status"] == "FAIL" for d in dq):
        log("PUBLISH STOPPED: BLOCKER data-quality failure"); return 2
    for f in ("01_model.sql", "02_kpi_views.sql"):
        con.executescript((ROOT / "sql" / f).read_text()); log(f"executed sql/{f}")

    periods = [r["period"] for r in q(con, "SELECT DISTINCT period FROM fact_metric_value ORDER BY 1")]
    metrics = []
    for m in q(con, "SELECT * FROM dim_metric WHERE effective_to IS NULL OR effective_to >= '2026-11' ORDER BY metric_id"):
        if m["effective_from"] > "2026-11":
            continue
        vals = q(con, "SELECT period, value, rag, submitted_on_time FROM v_metric_status WHERE metric_id = ?", (m["metric_id"],))
        m["values"] = {v["period"]: {"value": v["value"], "rag": v["rag"], "on_time": bool(v["submitted_on_time"])} for v in vals}
        metrics.append(m)

    out = {
        "as_of": AS_OF, "latest_period": LATEST_PERIOD, "generated_on": date.today().isoformat(), "synthetic_data": True,
        "units": UNITS, "thresholds": THRESHOLDS, "kpis": compute_kpis(con),
        "periods": periods, "metrics": metrics,
        "metric_change_log": [{"effective": "2026-12", "change": "SM-03 'Changes implemented with an approved CR' (A.8.32) replaced by "
                               "SM-03R 'Critical suppliers evaluated for IS requirements' (A.5.22)",
                               "reason": "SIRIM surveillance audit OFI on supplier review (CAPA-26-071). Change control stays monitored through the change-request KPIs on this page"}],
        "submission_timeliness": q(con, "SELECT * FROM v_submission_timeliness ORDER BY period"),
        "capa": q(con, "SELECT * FROM fact_capa ORDER BY capa_id"),
        "capa_by_unit": q(con, """SELECT owner_unit, SUM(raised) raised, SUM(open_items) open_items, SUM(overdue) overdue,
                                         SUM(closed_on_time) closed_on_time FROM v_capa_unit GROUP BY owner_unit
                                  ORDER BY SUM(open_items) DESC"""),
        "changes_monthly": q(con, "SELECT * FROM v_change_monthly ORDER BY opened_month"),
        "unauthorised_changes": q(con, """SELECT cr_id, change_type, system, risk, opened_date, implemented_date, outcome
                                          FROM fact_change WHERE is_unauthorised = 1 ORDER BY opened_date DESC"""),
        "activities": q(con, "SELECT * FROM fact_activity ORDER BY due_date"),
        "awareness": q(con, "SELECT a.* FROM fact_awareness a JOIN dim_unit u USING(unit) ORDER BY u.unit_order"),
        "dq": dq,
    }
    j = REPO / "docs" / "data" / "isms.json"
    j.parent.mkdir(parents=True, exist_ok=True)
    j.write_text(json.dumps(out, indent=1))
    j.with_suffix(".js").write_text("window.ISMS_DATA = " + json.dumps(out) + ";\n")
    rep = ROOT / "reports" / f"ISMS_Management_Review_Pack_{AS_OF[:7]}.md"
    rep.parent.mkdir(exist_ok=True)
    rep.write_text(mr_pack(out), encoding="utf-8")
    log(f"published {j.relative_to(REPO)} and {rep.relative_to(REPO)}")
    log("OD-wide: " + ", ".join(f"{k}={v['value']} ({v['rag']})" for k, v in out["kpis"].items()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
