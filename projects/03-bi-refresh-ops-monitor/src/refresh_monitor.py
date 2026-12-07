"""
BI Refresh Operations Monitor.

Reads the cube refresh log and answers the questions the BI analyst on duty is
asked every morning:
  * Did every cube publish, and before the 07:30 SLA?
  * What failed, why, and what is the runbook action?
  * Did anything "succeed" with bad data? (row-count drift = silent failure)
  * Is any cube getting slower and heading for a breach? (duration creep)

Outputs
  docs/data/refresh_ops.json                           -> GitHub Pages dashboard
  reports/Refresh_Health_<business_date>.md            -> morning health report

Usage: python src/refresh_monitor.py [--date YYYY-MM-DD]
"""
from __future__ import annotations

import argparse
import csv
import json
import statistics
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPO = ROOT.parent.parent
LOG = ROOT / "data" / "cube_refresh_log.csv"
SLA_TIME = (7, 30)
ROW_DRIFT_LOW, ROW_DRIFT_HIGH = 0.70, 1.50   # vs trailing 14-day median
DURATION_FACTOR = 1.5                          # vs trailing 14-day median

RUNBOOK = {  # error code -> first action (full detail in runbook.md)
    "SRC_FILE_MISSING": "Chase file owner. Once landed, run manual_upload_validator.py, then re-publish the cube.",
    "DB_TIMEOUT": "Check DB health/locks with DBA. Re-run outside peak hours. If repeated, raise a capacity ticket.",
    "SCHEMA_CHANGE": "Freeze cube. Compare source DDL with the warehouse catalog. Update the MSTR logical table via change request.",
    "AUTH_EXPIRED": "Rotate the DB connection credential via the privileged-access vault. Re-run.",
    "CUBE_MEMORY": "Raise the cube memory limit or partition the cube. Review whether incremental refresh applies.",
    "ROW_DRIFT": "Do NOT circulate the dashboard. Reconcile row counts with the source owner, then reload.",
    "DURATION_CREEP": "Trend is heading for an SLA breach. Review the query plan and raise capacity before the breach.",
}


def ts(s: str) -> datetime:
    return datetime.fromisoformat(s)


def load() -> list[dict]:
    with LOG.open() as f:
        return list(csv.DictReader(f))


def daily_outcomes(rows: list[dict]) -> dict[tuple[str, str], dict]:
    """Collapse attempts into one outcome per (business_date, cube)."""
    grp: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for r in rows:
        grp[(r["business_date"], r["cube_name"])].append(r)
    out = {}
    for (d, cube), runs in grp.items():
        runs.sort(key=lambda r: int(r["attempt"]))
        first, ok = runs[0], next((r for r in runs if r["status"] == "SUCCESS"), None)
        bd = date.fromisoformat(d)
        sla_deadline = datetime(bd.year, bd.month, bd.day, *SLA_TIME)
        out[(d, cube)] = {
            "date": d, "cube": cube, "owner": first["owner_team"], "source": first["source_system"],
            "first_time_success": first["status"] == "SUCCESS",
            "published": ok is not None,
            "published_at": ok["finished_at"] if ok else None,
            "on_time": bool(ok) and ts(ok["finished_at"]) <= sla_deadline,
            "error_code": first["error_code"] or None,
            "recovery_min": round((ts(ok["finished_at"]) - ts(first["finished_at"])).total_seconds() / 60)
                            if ok and first["status"] == "FAILED" else None,
            "rows": int(ok["rows_loaded"]) if ok else None,
            "duration_min": round((ts(ok["finished_at"]) - ts(ok["started_at"])).total_seconds() / 60, 1) if ok else None,
            "attempts": len(runs),
        }
    return out


def slope(ys: list[float]) -> float:
    n = len(ys)
    if n < 3:
        return 0.0
    xs = range(n)
    mx, my = (n - 1) / 2, statistics.fmean(ys)
    den = sum((x - mx) ** 2 for x in xs)
    return sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / den


def analyse(outcomes: dict, as_of: date) -> dict:
    cubes = sorted({k[1] for k in outcomes})
    dates = sorted({k[0] for k in outcomes if date.fromisoformat(k[0]) <= as_of})
    last30 = [d for d in dates if date.fromisoformat(d) > as_of - timedelta(days=30)]

    # ---- daily trend
    daily = []
    for d in dates:
        day = [outcomes[(d, c)] for c in cubes if (d, c) in outcomes]
        daily.append({"date": d,
                      "first_time_success_pct": round(100 * sum(o["first_time_success"] for o in day) / len(day), 1),
                      "on_time_pct": round(100 * sum(o["on_time"] for o in day) / len(day), 1),
                      "failures": sum(not o["first_time_success"] for o in day)})

    # ---- health per cube on as_of, with drift & creep detection
    health, alerts = [], []
    for c in cubes:
        hist = [outcomes[(d, c)] for d in dates if (d, c) in outcomes]
        today = hist[-1]
        prior = [o for o in hist[:-1] if o["published"]][-14:]
        med_rows = statistics.median([o["rows"] for o in prior]) if prior else None
        med_dur = statistics.median([o["duration_min"] for o in prior]) if prior else None
        dur30 = [o["duration_min"] for o in hist[-30:] if o["published"]]
        trend = round(slope(dur30), 2)
        flags = []
        if not today["published"]:
            flags.append(today["error_code"])
        elif not today["first_time_success"]:
            flags.append(f"{today['error_code']} (recovered)")
        if today["published"] and not today["on_time"]:
            flags.append("SLA_BREACH")
        row_ratio = round(today["rows"] / med_rows, 2) if today["published"] and med_rows else None
        if row_ratio is not None and not (ROW_DRIFT_LOW <= row_ratio <= ROW_DRIFT_HIGH):
            flags.append("ROW_DRIFT")
        if today["published"] and med_dur and today["duration_min"] > DURATION_FACTOR * med_dur:
            flags.append("DURATION_SPIKE")
        if trend >= 0.15:
            flags.append("DURATION_CREEP")
        status = ("Red" if (not today["published"] or "ROW_DRIFT" in flags)
                  else "Amber" if flags else "Green")
        h = {"cube": c, "owner": today["owner"], "source": today["source"], "status": status,
             "published_at": today["published_at"][11:16] if today["published_at"] else None,
             "attempts": today["attempts"], "rows": today["rows"], "rows_vs_median": row_ratio,
             "duration_min": today["duration_min"], "duration_trend_min_per_day": trend,
             "ftsr_30d_pct": round(100 * sum(outcomes[(d, c)]["first_time_success"] for d in last30) / len(last30), 1),
             "flags": flags}
        health.append(h)
        for fl in flags:
            code = fl.split(" ")[0]
            if code in RUNBOOK or code == "SLA_BREACH":
                sev = ("P1" if code == "ROW_DRIFT" or (code == today["error_code"] and not today["published"])
                       else "P2" if code == "SLA_BREACH" else "P3")
                alerts.append({"cube": c, "severity": sev, "signal": fl,
                               "action": RUNBOOK.get(code, "Notify consumers of late publish. Log the SLA breach in the ops register.")})

    # ---- 30-day KPIs & failure pareto (91 days)
    o30 = [outcomes[(d, c)] for d in last30 for c in cubes if (d, c) in outcomes]
    rec = [o["recovery_min"] for o in o30 if o["recovery_min"] is not None]
    pareto = Counter(o["error_code"] for o in outcomes.values() if o["error_code"])
    pareto_rows = [{"error_code": k, "failures": v, "runbook_action": RUNBOOK[k]} for k, v in pareto.most_common()]
    alerts.sort(key=lambda a: (a["severity"], a["cube"]))
    return {
        "as_of": as_of.isoformat(), "synthetic_data": True, "cube_count": len(cubes),
        "kpis_30d": {
            "first_time_success_pct": round(100 * sum(o["first_time_success"] for o in o30) / len(o30), 1),
            "on_time_publish_pct": round(100 * sum(o["on_time"] for o in o30) / len(o30), 1),
            "failed_refreshes": sum(not o["first_time_success"] for o in o30),
            "mean_time_to_recover_min": round(statistics.fmean(rec)) if rec else None,
        },
        "today": {"red": sum(h["status"] == "Red" for h in health), "amber": sum(h["status"] == "Amber" for h in health),
                  "green": sum(h["status"] == "Green" for h in health)},
        "daily": daily, "failure_pareto": pareto_rows, "health": health, "alerts": alerts,
    }


def report(a: dict) -> str:
    k, t = a["kpis_30d"], a["today"]
    icon = {"Red": "🔴", "Amber": "🟠", "Green": "🟢"}
    L = [f"# BI Refresh Health Report: business date {a['as_of']}", "",
         "> Auto-generated by `src/refresh_monitor.py`. **Synthetic data.**", "",
         f"**Today:** {icon['Red']} {t['red']} red · {icon['Amber']} {t['amber']} amber · {icon['Green']} {t['green']} green "
         f"across {a['cube_count']} Intelligent Cubes", "",
         "**Last 30 days:** "
         f"first-time success {k['first_time_success_pct']}% · on-time publish {k['on_time_publish_pct']}% · "
         f"{k['failed_refreshes']} failed refreshes · mean time to recover {k['mean_time_to_recover_min']} min", "",
         "## Alerts and actions", "", "| Sev | Cube | Signal | Runbook action |", "|---|---|---|---|"]
    L += [f"| {x['severity']} | `{x['cube']}` | {x['signal']} | {x['action']} |" for x in a["alerts"]] or ["| - | - | No alerts | - |"]
    L += ["", "## Cube health", "",
          "| Status | Cube | Published | Attempts | Rows | Rows vs 14d median | Duration (min) | Trend (min/day) | 30d FTSR |",
          "|---|---|---|---:|---:|---:|---:|---:|---:|"]
    for h in a["health"]:
        L.append(f"| {icon[h['status']]} | `{h['cube']}` | {h['published_at'] or 'NOT PUBLISHED'} | {h['attempts']} | "
                 f"{h['rows'] if h['rows'] is not None else '-'} | {h['rows_vs_median'] if h['rows_vs_median'] is not None else '-'} | "
                 f"{h['duration_min'] if h['duration_min'] is not None else '-'} | {h['duration_trend_min_per_day']:+} | {h['ftsr_30d_pct']}% |")
    L += ["", "## Failure pareto (last 91 days)", "", "| Error code | Failures | First action |", "|---|---:|---|"]
    L += [f"| `{p['error_code']}` | {p['failures']} | {p['runbook_action']} |" for p in a["failure_pareto"]]
    return "\n".join(L) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default="2026-11-30")
    args = ap.parse_args()
    as_of = date.fromisoformat(args.date)
    a = analyse(daily_outcomes(load()), as_of)
    j = REPO / "docs" / "data" / "refresh_ops.json"
    j.parent.mkdir(parents=True, exist_ok=True)
    j.write_text(json.dumps(a, indent=1))
    j.with_suffix(".js").write_text("window.REFRESH_DATA = " + json.dumps(a) + ";\n")  # file:// friendly copy for the dashboard
    r = ROOT / "reports" / f"Refresh_Health_{as_of}.md"
    r.parent.mkdir(exist_ok=True)
    r.write_text(report(a), encoding="utf-8")
    print(f"[monitor] {a['today']} | 30d {a['kpis_30d']}")
    for x in a["alerts"]:
        print(f"[monitor] {x['severity']} {x['cube']:<24} {x['signal']}")
    print(f"[monitor] wrote {j.relative_to(REPO)} and {r.relative_to(REPO)}")


if __name__ == "__main__":
    main()
