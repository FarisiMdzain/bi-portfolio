"""
Synthetic source-system extracts for the IAM Access Controls MI project
(PUNB Operations Division units; ISO/IEC 27001:2022 A.5.15-A.5.18, A.8.2).

Simulates the feeds an IAM / ISMS reporting team typically consumes:
  * HR identity feed          -> hr_identities.csv
  * CMDB application register -> cmdb_applications.csv
  * Entitlement / access grants (from provisioning) -> access_grants.csv
  * ServiceNow access requests (RITMs)              -> servicenow_requests.csv
  * OneCert access recertification review items     -> onecert_reviews.csv

ALL DATA IS SYNTHETIC. Names, IDs and volumes are invented. The generator is
seeded so every run (locally or in CI) produces identical files.

Usage:  python src/generate_data.py [--out data/raw] [--seed 42]
"""
from __future__ import annotations

import argparse
import csv
import random
from datetime import date, datetime, timedelta
from pathlib import Path

AS_OF = date(2026, 11, 30)  # reporting cut-off ("business date")

# PUNB Operations Division (OD) departments / units. Headcount weights are illustrative.
BUSINESS_UNITS = {
    "GM-OD": 0.03, "OPERA": 0.09, "OSH": 0.06, "ICTD": 0.22, "CCU": 0.10,
    "EMDU": 0.14, "AMU": 0.11, "PMU": 0.10, "OMQI": 0.06, "STU": 0.09,
}
COUNTRIES = ["MY"]
GRADES = ["E12", "E11", "E10", "E9", "M7", "M6"]
FIRST = ["Aiman", "Siti", "Wei Jie", "Priya", "Daniel", "Nurul", "Arjun", "Mei Ling",
         "Hafiz", "Grace", "Kumar", "Farah", "Jason", "Aisyah", "Ravi", "Chloe",
         "Imran", "Li Na", "Zul", "Sarah"]
LAST = ["Tan", "Rahman", "Lim", "Nair", "Wong", "Ismail", "Lee", "Kaur", "Ong",
        "Hassan", "Chan", "Singh", "Abdullah", "Ng", "Yusof", "Teo"]

APPS = [
    # name, tier, owning unit, regulated/critical, roles (role, privileged?)
    ("e-ORI (e-Origination)", 1, "ICTD", True,
     [("Read Only", 0), ("Application Support", 0), ("e-ORI Admin", 1)]),
    ("ADAM Procurement", 1, "OPERA", True,
     [("Requisitioner", 0), ("PO Approver", 0), ("ADAM Admin", 1)]),
    ("Finance & General Ledger", 1, "GM-OD", True,
     [("GL Viewer", 0), ("Journal Maker", 0), ("Journal Approver", 0), ("Finance Admin", 1)]),
    ("Financing & Collection System", 1, "ICTD", True,
     [("Collection Officer", 0), ("Restructure Checker", 0), ("FCS Admin", 1)]),
    ("HR Management System", 2, "GM-OD", True,
     [("Employee", 0), ("HR Partner", 0), ("HR Admin", 1)]),
    ("Microsoft 365 / Exchange Online", 2, "ICTD", True,
     [("Standard User", 0), ("Site Owner", 0), ("Global Admin", 1)]),
    ("Server & Network Infrastructure", 1, "ICTD", True,
     [("Read Only", 0), ("Sudo", 1), ("Domain Admin", 1)]),
    ("Log Monitoring (SIEM)", 1, "ICTD", True,
     [("SOC Analyst", 0), ("SIEM Admin", 1)]),
    ("Data Warehouse & BI", 2, "OPERA", True,
     [("Report Consumer", 0), ("Analyst", 0), ("ETL Developer", 1), ("DW Admin", 1)]),
    ("Asset & Facilities Management", 2, "AMU", True,
     [("Asset Officer", 0), ("Work Order Approver", 0), ("AFM Admin", 1)]),
    ("Document Management System", 3, "OMQI", False,
     [("Contributor", 0), ("Records Officer", 0), ("DMS Admin", 1)]),
    ("Corporate Website CMS", 3, "CCU", False,
     [("Editor", 0), ("Publisher", 0), ("Web Admin", 1)]),
    ("Entrepreneur Events Portal", 3, "EMDU", False,
     [("Event Coordinator", 0), ("Portal Admin", 1)]),
    ("Legacy Reporting Tool", 3, "OPERA", False,
     [("Viewer", 0), ("Admin", 1)]),
]
ASSIGNMENT_GROUPS = ["ICTD-CyberServe-Access", "ICTD-AppServe-L2", "ICTD-Infra-Ops"]


def dt(d: date, hour_min: tuple[int, int] = (9, 0)) -> datetime:
    return datetime(d.year, d.month, d.day, *hour_min)


def rand_date(rng: random.Random, start: date, end: date) -> date:
    return start + timedelta(days=rng.randint(0, (end - start).days))


def write(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(f"  wrote {path} ({len(rows):,} rows)")


def generate(out: Path, seed: int) -> None:
    rng = random.Random(seed)

    # ---------------- HR identities ----------------
    identities = []
    bus, weights = zip(*BUSINESS_UNITS.items())
    for i in range(1, 521):
        bu = rng.choices(bus, weights)[0]
        hire = rand_date(rng, date(2012, 1, 1), date(2026, 10, 1))
        status, term = "Active", ""
        r = rng.random()
        if r < 0.09 and hire < date(2026, 5, 1):          # leavers in last ~12 months
            status = "Leaver"
            term = rand_date(rng, max(hire + timedelta(days=60), date(2025, 12, 1)), AS_OF - timedelta(days=1)).isoformat()
        elif r < 0.14:
            status = "Mover"
        identities.append({
            "employee_id": f"E{100000 + i}",
            "full_name": f"{rng.choice(FIRST)} {rng.choice(LAST)}",
            "business_unit": bu,
            "country": rng.choice(COUNTRIES),
            "job_grade": rng.choice(GRADES),
            "employment_status": status,
            "hire_date": hire.isoformat(),
            "termination_date": term,
            "manager_id": "",
        })
    # assign managers within BU (senior grades)
    by_bu: dict[str, list[dict]] = {}
    for p in identities:
        by_bu.setdefault(p["business_unit"], []).append(p)
    for bu, people in by_bu.items():
        managers = [p for p in people if p["job_grade"] in ("M6", "M7", "E12") and p["employment_status"] != "Leaver"]
        for p in people:
            cand = [m for m in managers if m is not p]
            p["manager_id"] = rng.choice(cand)["employee_id"] if cand else ""
    # DQ defect seeded on purpose: a few identities with blank BU
    for p in rng.sample(identities, 4):
        p["business_unit"] = ""

    # ---------------- CMDB applications ----------------
    apps = []
    for n, (name, tier, bu, reg, _roles) in enumerate(APPS, start=1):
        onboarded = not name.startswith(("Legacy", "Entrepreneur Events"))
        apps.append({
            "app_id": f"APP{n:04d}",
            "app_name": name,
            "criticality_tier": tier,
            "owning_business_unit": bu,
            "app_owner_id": "" if name == "Legacy Reporting Tool" else rng.choice(by_bu[bu])["employee_id"] if bu in by_bu else "",
            "regulated": "Y" if reg else "N",
            "onecert_onboarded": "Y" if onboarded else "N",
            "hosting": rng.choice(["On-prem", "Private Cloud", "SaaS"]),
        })
    app_by_name = {a["app_name"]: a for a in apps}

    # ---------------- Access grants + ServiceNow requests ----------------
    grants, requests = [], []
    g_id, r_id = 0, 0
    start_window = date(2025, 12, 1)

    def new_request(emp, app, rtype, opened: datetime, fulfil_hours: float, state="Closed Complete"):
        nonlocal r_id
        r_id += 1
        approved = (opened + timedelta(hours=rng.uniform(0.5, 10))).replace(microsecond=0)
        fulfilled = (opened + timedelta(hours=fulfil_hours)).replace(microsecond=0) if state == "Closed Complete" else None
        requests.append({
            "request_id": f"RITM{3000000 + r_id}",
            "employee_id": emp,
            "app_id": app["app_id"],
            "request_type": rtype,
            "opened_at": opened.isoformat(sep=" "),
            "approved_at": approved.isoformat(sep=" ") if state != "Open - Awaiting Approval" else "",
            "fulfilled_at": fulfilled.isoformat(sep=" ") if fulfilled else "",
            "state": state,
            "sla_target_hours": 48 if app["criticality_tier"] == 1 else 72,
            "assignment_group": rng.choice(ASSIGNMENT_GROUPS),
        })
        return requests[-1]["request_id"]

    for p in identities:
        n_apps = rng.randint(2, 6)
        chosen = rng.sample(APPS, n_apps)
        # bias: BU's own apps more likely
        for (name, tier, bu, reg, roles) in chosen:
            app = app_by_name[name]
            role, priv = rng.choices(roles, weights=[5 if r[1] == 0 else 1 for r in roles])[0]
            hire = date.fromisoformat(p["hire_date"])
            granted = rand_date(rng, max(hire, date(2019, 1, 1)), AS_OF - timedelta(days=3))
            req = ""
            if granted >= start_window:
                # SLA performance improves through the year (a story for the trend line)
                month_idx = (granted.year - 2025) * 12 + granted.month - 12  # 0..11
                base = 30 if tier == 1 else 46
                hours = max(2, rng.gauss(base - month_idx * 1.1, 16))
                if rng.random() < 0.06:
                    hours += rng.uniform(40, 120)  # escalations / missing approvals
                req = new_request(p["employee_id"], app, "New Access",
                                  dt(granted - timedelta(days=int(hours // 24) + 1), (rng.randint(8, 17), rng.randint(0, 59))),
                                  hours)
            g_id += 1
            grants.append({
                "grant_id": f"G{500000 + g_id}",
                "employee_id": p["employee_id"],
                "app_id": app["app_id"],
                "role_name": role,
                "privileged": "Y" if priv else "N",
                "granted_date": granted.isoformat(),
                "revoked_date": "",
                "source_request_id": req,
            })

    # Toxic combinations (Segregation of Duties): a handful of users holding maker+approver
    sod_pairs = [("ADAM Procurement", "Requisitioner", "PO Approver"),
                 ("Finance & General Ledger", "Journal Maker", "Journal Approver"),
                 ("Asset & Facilities Management", "Asset Officer", "Work Order Approver")]
    actives = [p for p in identities if p["employment_status"] != "Leaver"]
    for app_name, r1, r2 in sod_pairs:
        app = app_by_name[app_name]
        for p in rng.sample(actives, rng.randint(2, 4)):
            for role in (r1, r2):
                g_id += 1
                grants.append({
                    "grant_id": f"G{500000 + g_id}", "employee_id": p["employee_id"], "app_id": app["app_id"],
                    "role_name": role, "privileged": "N",
                    "granted_date": rand_date(rng, date(2023, 1, 1), date(2026, 9, 1)).isoformat(),
                    "revoked_date": "", "source_request_id": "",
                })

    # Leaver revocations (the "joiner-mover-leaver" control). Most are revoked within 24h,
    # some late, a few never (orphaned accounts = control exceptions).
    id_index = {p["employee_id"]: p for p in identities}
    for g in grants:
        p = id_index[g["employee_id"]]
        if p["employment_status"] == "Leaver":
            term = date.fromisoformat(p["termination_date"])
            if date.fromisoformat(g["granted_date"]) > term:
                g["granted_date"] = (term - timedelta(days=30)).isoformat()
            r = rng.random()
            if r < 0.80:
                lag = 0 if rng.random() < 0.85 else 1
            elif r < 0.93:
                lag = rng.randint(2, 14)
            else:
                lag = None  # orphaned
            if lag is not None and term + timedelta(days=lag) <= AS_OF:
                g["revoked_date"] = (term + timedelta(days=lag)).isoformat()
                app = next(a for a in apps if a["app_id"] == g["app_id"])
                new_request(g["employee_id"], app, "Revoke Access", dt(term, (9, 0)),
                            lag * 24 + rng.uniform(1, 6))
        elif rng.random() < 0.03:
            g["revoked_date"] = rand_date(rng, date.fromisoformat(g["granted_date"]), AS_OF).isoformat()

    # A few open requests and ServiceNow records pointing at unknown employees (DQ defects)
    for _ in range(25):
        app = rng.choice(apps)
        new_request(rng.choice(actives)["employee_id"], app, "New Access",
                    dt(AS_OF - timedelta(days=rng.randint(0, 6)), (10, 0)), 0, state="Open - Awaiting Approval")
    for _ in range(3):
        new_request("E999999", rng.choice(apps), "Modify Access", dt(date(2026, 8, 3), (11, 0)), 20)

    # ---------------- OneCert recertification campaigns ----------------
    reviews = []
    campaigns = [("CERT-2026-Q1", date(2026, 3, 31)), ("CERT-2026-Q2", date(2026, 6, 30)),
                 ("CERT-2026-Q3", date(2026, 9, 30)), ("CERT-2026-Q4", date(2026, 12, 15))]
    onboarded_ids = {a["app_id"] for a in apps if a["onecert_onboarded"] == "Y"}
    rv = 0
    for ci, (camp, due) in enumerate(campaigns):
        launch = due - timedelta(days=30)
        in_scope = [g for g in grants if g["app_id"] in onboarded_ids
                    and date.fromisoformat(g["granted_date"]) < launch
                    and (not g["revoked_date"] or date.fromisoformat(g["revoked_date"]) >= launch)]
        # privileged access every quarter; standard access semi-annually (Q2, Q4)
        in_scope = [g for g in in_scope if g["privileged"] == "Y" or camp.endswith(("Q2", "Q4"))]
        for g in in_scope:
            rv += 1
            mgr = id_index[g["employee_id"]]["manager_id"]
            ontime_p = [0.86, 0.90, 0.94, 0.0][ci]
            if camp.endswith("Q4"):  # in-flight campaign at the as-of date
                done = rng.random() < 0.62
                completed = rand_date(rng, launch, AS_OF) if done else None
            else:
                r = rng.random()
                if r < ontime_p:
                    completed = rand_date(rng, launch, due)
                else:
                    completed = due + timedelta(days=rng.randint(1, 20))
            decision = "Pending"
            if completed:
                decision = "Revoke" if rng.random() < (0.07 if g["privileged"] == "Y" else 0.04) else "Certify"
            reviews.append({
                "review_item_id": f"RV{700000 + rv}",
                "campaign_id": camp,
                "grant_id": g["grant_id"],
                "reviewer_id": mgr,
                "launch_date": launch.isoformat(),
                "due_date": due.isoformat(),
                "completed_date": completed.isoformat() if completed else "",
                "decision": decision,
            })

    out.mkdir(parents=True, exist_ok=True)
    write(out / "hr_identities.csv", identities)
    write(out / "cmdb_applications.csv", apps)
    write(out / "access_grants.csv", grants)
    write(out / "servicenow_requests.csv", requests)
    write(out / "onecert_reviews.csv", reviews)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    here = Path(__file__).resolve().parent.parent
    ap.add_argument("--out", type=Path, default=here / "data" / "raw")
    ap.add_argument("--seed", type=int, default=42)
    a = ap.parse_args()
    print(f"Generating synthetic IAM extracts (as-of {AS_OF}) -> {a.out}")
    generate(a.out, a.seed)
