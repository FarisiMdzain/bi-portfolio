"""
Synthetic ISMS records for the ISMS Compliance & Security Metrics MI project.

Models the routine ISMS reporting of an ISO/IEC 27001:2022-certified organisation
(PUNB Operations Division dept/unit codes), consolidated in ONE single-source
workbook ("ISMS_Reporting") and refreshed monthly by the 15th:

  metric_catalogue.csv      governed security-metric definitions (ISMS Monitoring procedure)
  metric_values.csv         monthly submissions by metric owners
  capa_register.csv         corrective / preventive actions (SIRIM audit, internal audit, incidents ...)
  change_requests.csv       ICT change requests (ServiceNow-style CHG records)
  awareness.csv             IS awareness completion + InfoSecure Bulletin acknowledgement per unit
  activity_tracker.csv      routine ISMS activities: due vs completed

ALL DATA IS SYNTHETIC (seeded, reproducible). No real findings, people or figures.
Usage: python src/generate_data.py
"""
from __future__ import annotations

import csv
import random
from datetime import date, timedelta
from pathlib import Path

AS_OF = date(2026, 11, 30)
OUT = Path(__file__).resolve().parent.parent / "data" / "raw"
UNITS = ["GM-OD", "OPERA", "OSH", "ICTD", "CCU", "EMDU", "AMU", "PMU", "OMQI", "STU"]
HEADCOUNT = {"GM-OD": 6, "OPERA": 24, "OSH": 14, "ICTD": 58, "CCU": 26, "EMDU": 38, "AMU": 30, "PMU": 25, "OMQI": 15, "STU": 22}
MONTHS = [f"2026-{m:02d}" for m in range(1, 12)]

CATALOGUE = [
    # id, name, Annex A / clause, owner, unit of measure, target, amber, higher_is_better, source, effective_from, effective_to
    ("SM-01", "Critical patches applied within 30 days", "A.8.8", "ICTD", "%", 95, 90, 1, "Patch management console", "2026-01", ""),
    ("SM-02", "Endpoints with active EDR protection", "A.8.7", "ICTD", "%", 98, 95, 1, "EDR console / CMDB", "2026-01", ""),
    ("SM-03", "Changes implemented with an approved CR", "A.8.32", "ICTD", "%", 100, 95, 1, "ServiceNow CHG", "2026-01", "2026-11"),
    ("SM-03R", "Critical suppliers evaluated for IS requirements", "A.5.22", "OPERA", "%", 100, 90, 1, "Supplier evaluation register", "2026-12", ""),
    ("SM-04", "User access reviews completed on time", "A.5.18", "OPERA", "%", 95, 90, 1, "OneCert / access review records", "2026-01", ""),
    ("SM-05", "Backup restore tests successful", "A.8.13", "ICTD", "%", 100, 90, 1, "Backup restore test log", "2026-01", ""),
    ("SM-06", "Phishing simulation click rate", "A.6.3", "OPERA", "%", 5, 10, 0, "Phishing simulation platform", "2026-01", ""),
    ("SM-07", "Security incidents responded to within SLA", "A.5.26", "ICTD", "%", 90, 80, 1, "ServiceNow incident", "2026-01", ""),
    ("SM-08", "Staff completed IS awareness (YTD)", "A.6.3", "OPERA", "%", 90, 80, 1, "LMS completion report", "2026-01", ""),
]

CAPA_SOURCES = [("SIRIM Surveillance Audit", 0.20), ("Internal ISMS Audit", 0.35), ("Security Incident", 0.15),
                ("Management Review", 0.10), ("Risk Assessment", 0.20)]
CONTROLS = ["5.9", "5.15", "5.18", "5.22", "5.23", "5.30", "6.3", "7.10", "8.8", "8.13", "8.15", "8.32"]   # Annex A
CLAUSES = ["6.1.3", "7.5", "9.1", "9.2", "10.2"]                                                         # main clauses
ROOT_CAUSES = ["Process not documented", "Evidence not retained", "Owner not assigned", "Resource constraint",
               "Awareness gap", "System limitation"]
SYSTEMS = ["e-ORI", "ADAM", "Finance & GL", "M365 / Exchange Online", "Server & Network", "SIEM", "Data Warehouse & BI", "Corporate Website"]
ACTIVITIES = [  # activity, frequency, owner, day-of-month due
    ("Collect & validate security metrics (all owners)", "Monthly", "OPERA", 15),
    ("Update ISMS_Reporting single-source workbook", "Monthly", "OPERA", 15),
    ("Publish InfoSecure Bulletin", "Monthly", "OPERA", 25),
    ("CAPA follow-up with action owners", "Monthly", "OMQI", 20),
    ("Review emergency & failed change requests", "Monthly", "ICTD", 10),
    ("Privileged access log review", "Monthly", "ICTD", 10),
    ("Risk register & treatment plan review", "Quarterly", "OPERA", 28),
    ("Supplier IS evaluation (critical suppliers)", "Quarterly", "OPERA", 28),
    ("BCM / DR test evidence filing", "Quarterly", "ICTD", 28),
    ("ISMS Management Review pack", "Half-yearly", "OPERA", 28),
]


def write(name: str, rows: list[dict]) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / name).open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader(); w.writerows(rows)
    print(f"  wrote data/raw/{name} ({len(rows):,} rows)")


def due_15th(period: str) -> date:
    y, m = map(int, period.split("-"))
    return date(y + (m == 12), m % 12 + 1, 15)


def main() -> None:
    rng = random.Random(27001)
    print(f"Generating synthetic ISMS records (as-of {AS_OF})")

    write("metric_catalogue.csv", [dict(metric_id=c[0], metric_name=c[1], iso_ref=c[2], owner_unit=c[3], uom=c[4],
                                        target=c[5], amber_threshold=c[6], higher_is_better=c[7], data_source=c[8],
                                        effective_from=c[9], effective_to=c[10]) for c in CATALOGUE])

    # ---- monthly metric submissions (period M is due on the 15th of M+1)
    base = {"SM-01": (86, 1.0), "SM-02": (95.5, 0.3), "SM-03": (93, 0.6), "SM-04": (88, 0.8), "SM-05": (90, 1.0),
            "SM-06": (14, -0.9), "SM-07": (84, 0.8), "SM-08": (8, 8.6)}
    vals = []
    for mid, (start, step) in base.items():
        for i, p in enumerate(MONTHS):
            due = due_15th(p)
            if due > AS_OF:      # Nov 2026 not due yet
                continue
            v = start + step * i + rng.gauss(0, 1.2 if mid != "SM-05" else 0)
            if mid == "SM-05":   # restore tests: either all pass or one fails out of 10
                v = 100.0 if rng.random() < 0.7 else 90.0
            v = round(min(100.0, max(0.0, v)), 1)
            late_p = 0.55 if i < 6 else 0.25 if i < 9 else 0.05     # timeliness improves after mid-year
            submitted = due + timedelta(days=rng.randint(1, 12)) if rng.random() < late_p else due - timedelta(days=rng.randint(0, 9))
            vals.append(dict(metric_id=mid, period=p, value=v, submitted_date=submitted.isoformat(),
                             submitted_by=next(c[3] for c in CATALOGUE if c[0] == mid), evidence_ref=f"EV-{mid}-{p}"))
    # seeded DQ defects: one out-of-range value and one duplicate submission
    vals.append(dict(vals[5], value=104.0, evidence_ref="EV-DUP"))
    write("metric_values.csv", vals)

    # ---- CAPA register
    capa = []
    weights = [w for _, w in CAPA_SOURCES]
    for n in range(1, 71):
        src = rng.choices([s for s, _ in CAPA_SOURCES], weights)[0]
        raised = date(2026, 1, 5) + timedelta(days=rng.randint(0, 320))
        if src == "SIRIM Surveillance Audit":
            raised = date(2026, 6, 18)
        ftype = rng.choices(["Major NC", "Minor NC", "OFI"], [0.06, 0.44, 0.50])[0]
        days = {"Major NC": 30, "Minor NC": 60, "OFI": 90}[ftype]
        target = raised + timedelta(days=days)
        r = rng.random()
        closed = ""
        if r < 0.62:
            c = raised + timedelta(days=int(days * rng.uniform(0.4, 1.0)))
            closed = c.isoformat() if c <= AS_OF else ""
        elif r < 0.80:
            c = target + timedelta(days=rng.randint(5, 45))
            closed = c.isoformat() if c <= AS_OF else ""
        unit = rng.choices(UNITS, [1, 6, 2, 9, 2, 2, 3, 2, 3, 1])[0]
        capa.append(dict(capa_id=f"CAPA-26-{n:03d}", source=src, finding_type=ftype,
                         iso_ref=("Clause " + rng.choice(CLAUSES)) if rng.random() < 0.25 else ("A." + rng.choice(CONTROLS)),
                         owner_unit=unit, raised_date=raised.isoformat(), target_date=target.isoformat(),
                         closed_date=closed, root_cause=rng.choice(ROOT_CAUSES)))
    # the SIRIM OFI on supplier review that triggered the metric change (A.5.22)
    capa.append(dict(capa_id="CAPA-26-071", source="SIRIM Surveillance Audit", finding_type="OFI", iso_ref="A.5.22",
                     owner_unit="OPERA", raised_date="2026-06-18", target_date="2026-09-16", closed_date="",
                     root_cause="Process not documented"))
    capa.append(dict(capa[-1], capa_id="CAPA-26-072", owner_unit="", iso_ref="A.5.30"))   # DQ: missing owner
    write("capa_register.csv", capa)

    # ---- change requests (ServiceNow CHG)
    crs = []
    for n in range(1, 341):
        opened = date(2026, 1, 2) + timedelta(days=rng.randint(0, 331))
        ctype = rng.choices(["Standard", "Normal", "Emergency"], [0.45, 0.45, 0.10])[0]
        approved = opened + timedelta(days=rng.randint(0, 5)) if ctype != "Standard" else opened
        impl = approved + timedelta(days=rng.randint(0, 6))
        unauth = ctype != "Standard" and rng.random() < (0.05 if opened.month < 7 else 0.015)
        outcome = rng.choices(["Successful", "Failed", "Rolled back"], [0.93, 0.03, 0.04])[0]
        crs.append(dict(cr_id=f"CHG{6100000 + n}", change_type=ctype, system=rng.choice(SYSTEMS),
                        requested_by_unit=rng.choices(UNITS, [0, 3, 0, 14, 1, 1, 1, 0, 1, 0])[0],
                        risk=rng.choices(["Low", "Medium", "High"], [0.5, 0.38, 0.12])[0],
                        opened_date=opened.isoformat(),
                        cab_approved_date="" if unauth else approved.isoformat(),
                        implemented_date=impl.isoformat() if impl <= AS_OF else "",
                        outcome=outcome if impl <= AS_OF else "Scheduled",
                        pir_done="Y" if (outcome != "Successful" or ctype == "Emergency") and rng.random() < 0.75 else ("N" if outcome != "Successful" or ctype == "Emergency" else "N/A")))
    write("change_requests.csv", crs)

    # ---- awareness per unit
    aw = []
    for u in UNITS:
        hc = HEADCOUNT[u]
        aw.append(dict(unit=u, headcount=hc, completed_awareness=round(hc * rng.uniform(0.74, 1.0)),
                       bulletin_issue="10/2026", bulletin_acknowledged=round(hc * rng.uniform(0.6, 0.98))))
    write("awareness.csv", aw)

    # ---- routine ISMS activity tracker
    acts = []
    k = 0
    for name, freq, owner, dom in ACTIVITIES:
        months = range(1, 12) if freq == "Monthly" else (3, 6, 9) if freq == "Quarterly" else (6,)
        for m in months:
            due = date(2026, m, min(dom, 28))
            if due > AS_OF:
                continue
            ontime_p = 0.62 if m <= 6 else 0.78 if m <= 10 else 0.95
            if rng.random() < ontime_p:
                done = due - timedelta(days=rng.randint(0, 6))
            elif rng.random() < 0.8:
                done = due + timedelta(days=rng.randint(2, 25))
            else:
                done = None
            if done and done > AS_OF:
                done = None
            k += 1
            acts.append(dict(activity_id=f"ACT-{k:03d}", activity=name, frequency=freq, owner_unit=owner,
                             period=f"2026-{m:02d}", due_date=due.isoformat(), completed_date=done.isoformat() if done else ""))
    write("activity_tracker.csv", acts)


if __name__ == "__main__":
    main()
