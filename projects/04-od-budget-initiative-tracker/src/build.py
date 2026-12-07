"""
Operations Budget & Initiative Tracker: generate synthetic inputs, build the
model, publish MI.

Inspired by a real division-level dashboard I built in my current role (Power BI
+ Power Query on procurement-system exports). Dept/unit codes follow PUNB
Operations Division naming; initiative names are generic and ALL FIGURES ARE SYNTHETIC.

Inputs (mirroring the real three-source design):
  data/raw/po_lines.csv            procurement system PO-item export (untouched)
  data/raw/initiative_po_map.csv   governed PO -> initiative mapping
  data/raw/initiatives.csv         approved budget + planned progress per initiative

Usage: python src/build.py
"""
from __future__ import annotations

import csv
import json
import random
import sqlite3
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPO = ROOT.parent.parent
RAW = ROOT / "data" / "raw"
AS_OF = date(2026, 11, 30)

INITIATIVES = [
    # PUNB OD dept/unit, initiative (generic, synthetic), OPEX/CAPEX, Project/Routine, budget RM, planned % at as-of, behaviour
    ("OPERA", "ISMS Document Review & Standardisation", "OPEX", "Project", 180_000, 90, "on_track"),
    ("OPERA", "BCM Simulation Exercise", "OPEX", "Project", 95_000, 100, "over"),
    ("OPERA", "Security Log Monitoring Service", "OPEX", "Routine", 420_000, 92, "on_track"),
    ("OPERA", "ISO/IEC 27001 Surveillance Audit", "OPEX", "Routine", 60_000, 100, "on_track"),
    ("OSH", "HIRARC Review & Safety Training", "OPEX", "Project", 75_000, 80, "behind"),
    ("ICTD", "Core Network Refresh", "CAPEX", "Project", 2_400_000, 85, "on_track"),
    ("ICTD", "Endpoint Security (EDR) Upgrade", "CAPEX", "Project", 950_000, 90, "behind"),
    ("ICTD", "Microsoft 365 Licence Renewal", "OPEX", "Routine", 1_600_000, 92, "on_track"),
    ("ICTD", "e-ORI Enhancement Phase 2", "CAPEX", "Project", 3_100_000, 60, "over"),
    ("CCU", "Brand Awareness Campaign", "OPEX", "Project", 780_000, 75, "on_track"),
    ("CCU", "Media Monitoring Service", "OPEX", "Routine", 220_000, 92, "on_track"),
    ("EMDU", "Entrepreneur Showcase Programme", "OPEX", "Project", 340_000, 70, "behind"),
    ("AMU", "Office Space Renovation", "CAPEX", "Project", 1_250_000, 70, "behind"),
    ("AMU", "Building Maintenance Contract", "OPEX", "Routine", 640_000, 92, "on_track"),
    ("PMU", "Property Insurance Renewal", "OPEX", "Routine", 320_000, 100, "on_track"),
    ("OMQI", "Process Improvement Pilot", "OPEX", "Project", 120_000, 55, "behind"),
    ("STU", "Sustainability Reporting Framework", "OPEX", "Project", 90_000, 65, "on_track"),
]
VENDORS = ["Vendor %s Sdn Bhd" % c for c in "ABCDEFGHJKLMNP"]


def generate(rng: random.Random) -> None:
    inits, lines, mapping = [], [], []
    po_seq = 4500100000
    for n, (unit, name, stype, cat, budget, planned, beh) in enumerate(INITIATIVES, 1):
        iid = f"INI-26-{n:03d}"
        inits.append(dict(initiative_id=iid, initiative_name=name, unit=unit, spend_type=stype, category=cat,
                          approved_budget_rm=budget, planned_progress_pct=planned))
        commit_share = {"on_track": rng.uniform(0.85, 0.98), "behind": rng.uniform(0.6, 0.85), "over": rng.uniform(1.04, 1.12)}[beh]
        paid_vs_plan = {"on_track": rng.uniform(-6, 6), "behind": rng.uniform(-30, -14), "over": rng.uniform(12, 22)}[beh]
        target_paid = max(0.0, budget * (planned + paid_vs_plan) / 100)
        committed = budget * commit_share
        n_po = rng.randint(2, 5)
        cuts = sorted(rng.uniform(0.15, 1) for _ in range(n_po))
        weights = [c / sum(cuts) for c in cuts]
        for w in weights:
            po_seq += rng.randint(3, 40)
            po = str(po_seq)
            mapping.append(dict(po_number=po, initiative_id=iid))
            po_val = committed * w
            paid_po = min(po_val, target_paid * w)
            po_date = date(2026, 1, 5) + timedelta(days=rng.randint(0, 260))
            n_lines = rng.randint(1, 4)
            for ln in range(1, n_lines + 1):
                share = 1 / n_lines
                gr = min(po_val * share, paid_po * share * rng.uniform(1.0, 1.15))
                lines.append(dict(po_number=po, po_line=ln * 10, po_date=po_date.isoformat(), vendor=rng.choice(VENDORS),
                                  description=f"{name} - item {ln}", line_value_rm=round(po_val * share, 2),
                                  gr_value_rm=round(gr, 2), paid_value_rm=round(paid_po * share, 2)))
    # two POs from the export with no mapping yet -> reconciliation exception
    for _ in range(2):
        po_seq += 17
        lines.append(dict(po_number=str(po_seq), po_line=10, po_date="2026-11-21", vendor=rng.choice(VENDORS),
                          description="Unmapped purchase - pending initiative tagging", line_value_rm=round(rng.uniform(20_000, 90_000), 2),
                          gr_value_rm=0, paid_value_rm=0))
    RAW.mkdir(parents=True, exist_ok=True)
    for fname, rows in (("initiatives.csv", inits), ("po_lines.csv", lines), ("initiative_po_map.csv", mapping)):
        with (RAW / fname).open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
        print(f"[ops] wrote data/raw/{fname} ({len(rows)} rows)")


def q(con, sql):
    cur = con.execute(sql)
    cols = [c[0] for c in cur.description]
    return [dict(zip(cols, r)) for r in cur.fetchall()]


def build() -> dict:
    con = sqlite3.connect(":memory:")
    for f in RAW.glob("*.csv"):
        with f.open() as fh:
            rows = list(csv.reader(fh))
        con.execute(f"CREATE TABLE raw_{f.stem} ({', '.join(c + ' TEXT' for c in rows[0])})")
        con.executemany(f"INSERT INTO raw_{f.stem} VALUES ({','.join('?' * len(rows[0]))})", rows[1:])
    con.executescript((ROOT / "sql" / "budget_model.sql").read_text())
    init = q(con, "SELECT * FROM v_initiative_status ORDER BY unit, initiative_name")
    units = q(con, """SELECT unit, SUM(budget_rm) budget_rm, SUM(committed_rm) committed_rm, SUM(paid_rm) paid_rm,
                             ROUND(100.0*SUM(paid_rm)/SUM(budget_rm),1) utilisation_pct,
                             SUM(rag='Red') red, SUM(rag='Amber') amber, SUM(rag='Green') green
                      FROM v_initiative_status GROUP BY unit ORDER BY budget_rm DESC""")
    bands = q(con, """SELECT po_value_band band, COUNT(*) pos, ROUND(SUM(po_value_rm)) value_rm
                      FROM v_po GROUP BY 1 ORDER BY 1""")
    tot = q(con, """SELECT SUM(budget_rm) b, SUM(committed_rm) c, SUM(received_rm) r, SUM(paid_rm) p FROM v_initiative_status""")[0]
    out = {"as_of": AS_OF.isoformat(), "synthetic_data": True,
           "totals": {"budget_rm": tot["b"], "committed_rm": round(tot["c"]), "received_rm": round(tot["r"]),
                      "paid_rm": round(tot["p"]), "utilisation_pct": round(100 * tot["p"] / tot["b"], 1),
                      "commitment_pct": round(100 * tot["c"] / tot["b"], 1)},
           "units": units, "initiatives": init, "po_bands": bands,
           "unmapped_po": q(con, "SELECT * FROM v_unmapped_po")}
    return out


def main() -> None:
    generate(random.Random(11))
    out = build()
    j = REPO / "docs" / "data" / "ops_budget.json"
    j.parent.mkdir(parents=True, exist_ok=True)
    j.write_text(json.dumps(out, indent=1))
    j.with_suffix(".js").write_text("window.BUDGET_DATA = " + json.dumps(out) + ";\n")  # file:// friendly copy for the dashboard
    t = out["totals"]
    print(f"[ops] budget RM{t['budget_rm']:,.0f} | committed {t['commitment_pct']}% | paid {t['utilisation_pct']}% | "
          f"RAG red={sum(i['rag']=='Red' for i in out['initiatives'])} unmapped POs={len(out['unmapped_po'])}")
    print(f"[ops] wrote {j.relative_to(REPO)}")


if __name__ == "__main__":
    main()
