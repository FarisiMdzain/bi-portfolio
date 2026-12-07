"""
Simulate 91 days of Intelligent Cube refresh history (the kind of log you would
pull from MicroStrategy job monitoring / the cube cache API).

Injected on purpose so the monitor has real problems to find:
  * Manual-upload cube fails on mornings when the business file is late
  * A database-timeout incident hitting several cubes on one day
  * A "silent failure": status SUCCESS but rows loaded drop ~60%
  * Gradual duration creep on one cube (capacity issue building up)

ALL DATA IS SYNTHETIC.   Usage: python src/simulate_refresh_logs.py
"""
from __future__ import annotations

import csv
import random
from datetime import date, datetime, timedelta
from pathlib import Path

START, END = date(2026, 9, 1), date(2026, 11, 30)
CUBES = [
    # cube, schedule (h, m), base duration min, base rows, source, owner unit
    ("IC_IAM_Entitlements",       (6, 0),  14, 2100,   "Entitlement store",         "OPERA (ISMS)"),
    ("IC_IAM_Requests",           (6, 10),  9, 730,    "ServiceNow",                "OPERA (ISMS)"),
    ("IC_IAM_Recertification",    (6, 0),  18, 3400,   "OneCert",                   "OPERA (ISMS)"),
    ("IC_CMDB_Coverage",          (6, 30),  3, 14,     "CMDB",                      "ICTD"),
    ("IC_SoD_Rulebook",           (6, 20),  2, 3,      "Manual upload",             "OPERA (ISMS)"),
    ("IC_ISMS_Security_Metrics",  (5, 45), 22, 26000,  "ISMS_Reporting workbook",   "OPERA (ISMS)"),
    ("IC_ISMS_CAPA_Register",     (6, 5),  11, 9200,   "CAPA register",             "OMQI"),
    ("IC_ISMS_Change_Requests",   (6, 15),  8, 5400,   "ServiceNow",                "ICTD"),
    ("IC_Cert_Expiry",            (6, 25),  4, 2100,   "Certificate mgmt",          "ICTD"),
    ("IC_Vulnerability_Aging",    (5, 30), 27, 41000,  "Vulnerability scanner",     "ICTD"),
]
SLA = (7, 30)  # all cubes must be published by 07:30 MYT
ERRORS = {
    "SRC_FILE_MISSING": "Source file not found in landing folder",
    "DB_TIMEOUT": "ODBC: query exceeded governing timeout (1800s)",
    "SCHEMA_CHANGE": "Column 'assignment_group' not found in source table",
    "CUBE_MEMORY": "Intelligent Cube exceeds memory governing limit",
    "AUTH_EXPIRED": "Database connection credential expired",
}


def main() -> None:
    rng = random.Random(7)
    rows, run = [], 0
    d = START
    while d <= END:
        weekday = d.weekday()
        for cube, (h, m), dur, base_rows, src, owner in CUBES:
            day_idx = (d - START).days
            sched = datetime(d.year, d.month, d.day, h, m)
            # duration creep on the vulnerability cube (+0.25 min/day)
            mins = max(1, rng.gauss(dur + (0.25 * day_idx if cube == "IC_Vulnerability_Aging" else 0), dur * 0.12))
            n_rows = int(base_rows * (1 + 0.0015 * day_idx) * rng.uniform(0.97, 1.03))
            status, err = "SUCCESS", ""

            if cube == "IC_SoD_Rulebook" and weekday == 0 and rng.random() < 0.35:
                status, err = "FAILED", "SRC_FILE_MISSING"
            elif d == date(2026, 10, 14) and cube in ("IC_IAM_Entitlements", "IC_IAM_Recertification", "IC_ISMS_Security_Metrics", "IC_ISMS_CAPA_Register"):
                status, err = "FAILED", "DB_TIMEOUT"
            elif d == date(2026, 11, 5) and cube == "IC_IAM_Requests":
                status, err = "FAILED", "SCHEMA_CHANGE"
            elif d == date(2026, 9, 22) and cube == "IC_Cert_Expiry":
                status, err = "FAILED", "AUTH_EXPIRED"
            elif cube == "IC_Vulnerability_Aging" and (d == END or (day_idx > 75 and rng.random() < 0.25)):
                status, err = "FAILED", "CUBE_MEMORY"
            elif rng.random() < 0.006:
                status, err = "FAILED", rng.choice(["DB_TIMEOUT", "SRC_FILE_MISSING"])

            # silent failure: upstream sent a partial extract
            if cube == "IC_IAM_Entitlements" and d in (date(2026, 11, 18), date(2026, 11, 30)):
                n_rows = int(n_rows * 0.41)

            start = sched + timedelta(minutes=rng.uniform(0, 3))
            if status == "FAILED":
                end = start + timedelta(minutes=mins * rng.uniform(0.2, 1.0) if err != "DB_TIMEOUT" else 30)
            else:
                end = start + timedelta(minutes=mins)
            run += 1
            rows.append(dict(run_id=f"R{run:06d}", business_date=d.isoformat(), cube_name=cube, source_system=src,
                             owner_team=owner, attempt=1, scheduled_at=sched.isoformat(sep=" ", timespec="minutes"),
                             started_at=start.isoformat(sep=" ", timespec="seconds"),
                             finished_at=end.isoformat(sep=" ", timespec="seconds"), status=status, error_code=err,
                             error_message=ERRORS.get(err, ""), rows_loaded=0 if status == "FAILED" else n_rows))

            # operator re-run after triage (not on the last day - leaves an open incident to report)
            if status == "FAILED" and not (d == END and cube == "IC_Vulnerability_Aging"):
                fix_min = {"SRC_FILE_MISSING": rng.uniform(35, 140), "DB_TIMEOUT": rng.uniform(20, 70),
                           "SCHEMA_CHANGE": rng.uniform(180, 300), "AUTH_EXPIRED": rng.uniform(60, 120),
                           "CUBE_MEMORY": rng.uniform(30, 90)}[err]
                s2 = end + timedelta(minutes=fix_min)
                e2 = s2 + timedelta(minutes=mins)
                run += 1
                rows.append(dict(run_id=f"R{run:06d}", business_date=d.isoformat(), cube_name=cube, source_system=src,
                                 owner_team=owner, attempt=2, scheduled_at=sched.isoformat(sep=" ", timespec="minutes"),
                                 started_at=s2.isoformat(sep=" ", timespec="seconds"),
                                 finished_at=e2.isoformat(sep=" ", timespec="seconds"), status="SUCCESS", error_code="",
                                 error_message="", rows_loaded=n_rows))
        d += timedelta(days=1)

    out = Path(__file__).resolve().parent.parent / "data" / "cube_refresh_log.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader(); w.writerows(rows)
    print(f"wrote {out} ({len(rows):,} refresh runs, {START} to {END})")


if __name__ == "__main__":
    main()
