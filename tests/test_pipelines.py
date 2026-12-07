"""
Reconciliation tests: published numbers are re-derived independently from the
raw extracts (plain Python, no SQL). If the SQL logic and this second
implementation disagree, the build fails. This is how I make sure a dashboard
number can be defended in front of an auditor.

Run: python -m unittest discover -s tests -v   (after python run_all.py --no-tests)
"""
import csv
import json
import subprocess
import sys
import unittest
from datetime import date
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
P1 = REPO / "projects" / "02-iam-access-controls-mi"
P2 = REPO / "projects" / "03-bi-refresh-ops-monitor"


def rows(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


class IamControlsMI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out = json.loads((REPO / "docs" / "data" / "iam.json").read_text())
        raw = P1 / "data" / "raw"
        cls.hr = {r["employee_id"]: r for r in rows(raw / "hr_identities.csv")}
        cls.grants = rows(raw / "access_grants.csv")

    def _leaver_grants(self):
        out = []
        for g in self.grants:
            p = self.hr.get(g["employee_id"])
            if p and p["employment_status"] == "Leaver" and g["granted_date"] <= p["termination_date"]:
                out.append((g, p))
        return out

    def test_kpi01_leaver_revocation_reconciles(self):
        lg = self._leaver_grants()
        within = sum(1 for g, p in lg if g["revoked_date"] and
                     (date.fromisoformat(g["revoked_date"]) - date.fromisoformat(p["termination_date"])).days <= 1)
        expected = round(100 * within / len(lg), 1)
        self.assertEqual(self.out["slices"]["All"]["kpis"]["leaver_1day_pct"]["value"], expected)

    def test_kpi02_orphaned_accounts_reconciles(self):
        expected = sum(1 for g, _ in self._leaver_grants() if not g["revoked_date"])
        self.assertEqual(self.out["slices"]["All"]["kpis"]["orphaned_accounts"]["value"], expected)
        self.assertEqual(len(self.out["exceptions"]["orphaned"]), expected)

    def test_unit_slices_add_up_to_od_total(self):
        # orphaned accounts across OD dept/units (+ Unassigned) must equal the OD total
        od_total = self.out["slices"]["All"]["kpis"]["orphaned_accounts"]["value"]
        by_bu = sum(self.out["slices"][b]["kpis"]["orphaned_accounts"]["value"] for b in self.out["business_units"])
        unassigned = sum(1 for r in self.out["exceptions"]["orphaned"] if r["business_unit"] == "Unassigned")
        self.assertEqual(od_total, by_bu + unassigned)

    def test_no_blocker_dq_failures_published(self):
        self.assertFalse([d for d in self.out["dq"] if d["status"] == "FAIL"])

    def test_rag_matches_thresholds(self):
        for k, v in self.out["slices"]["All"]["kpis"].items():
            t = self.out["thresholds"][k]
            ok = v["value"] >= t["green"] if t["higher_is_better"] else v["value"] <= t["green"]
            self.assertEqual(v["rag"] == "Green", ok, k)


class RefreshOps(unittest.TestCase):
    def test_silent_failure_is_caught_as_p1(self):
        out = json.loads((REPO / "docs" / "data" / "refresh_ops.json").read_text())
        self.assertIn(("IC_IAM_Entitlements", "ROW_DRIFT", "P1"),
                      {(a["cube"], a["signal"], a["severity"]) for a in out["alerts"]})

    def test_upload_validator_gates(self):
        v = [sys.executable, str(P2 / "src" / "manual_upload_validator.py"), str(P2 / "contracts" / "sod_rulebook.contract.json")]
        self.assertEqual(subprocess.run(v + [str(P2 / "samples" / "sod_rulebook_good.csv")], capture_output=True).returncode, 0)
        bad = subprocess.run(v + [str(P2 / "samples" / "sod_rulebook_bad.csv")], capture_output=True, text=True)
        self.assertEqual(bad.returncode, 1)
        self.assertIn("duplicate key", bad.stdout)


class BudgetTracker(unittest.TestCase):
    def test_units_reconcile_to_total_and_unmapped_flagged(self):
        out = json.loads((REPO / "docs" / "data" / "ops_budget.json").read_text())
        self.assertAlmostEqual(sum(u["budget_rm"] for u in out["units"]), out["totals"]["budget_rm"])
        self.assertEqual(len(out["unmapped_po"]), 2)


class IsmsCompliance(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out = json.loads((REPO / "docs" / "data" / "isms.json").read_text())
        cls.raw = REPO / "projects" / "01-isms-compliance-mi" / "data" / "raw"

    def test_overdue_capa_reconciles(self):
        expected = sum(1 for c in rows(self.raw / "capa_register.csv")
                       if not c["closed_date"] and c["target_date"] < self.out["as_of"])
        self.assertEqual(self.out["kpis"]["overdue_capa"]["value"], expected)

    def test_submission_timeliness_reconciles(self):
        # independent: first submission per metric for the latest period, due on the 15th of next month
        p = self.out["latest_period"]
        y, m = map(int, p.split("-"))
        due = date(y + (m == 12), m % 12 + 1, 15).isoformat()
        first = {}
        for r in rows(self.raw / "metric_values.csv"):
            if r["period"] == p and 0 <= float(r["value"]) <= 100:
                first.setdefault(r["metric_id"], r)
        on_time = sum(r["submitted_date"] <= due for r in first.values())
        self.assertEqual(self.out["kpis"]["submissions_on_time_pct"]["value"], round(100 * on_time / len(first), 1))

    def test_quarantine_and_versioning(self):
        values = [v["value"] for m in self.out["metrics"] for v in m["values"].values()]
        self.assertTrue(all(0 <= v <= 100 for v in values), "out-of-range value leaked into the model")
        ids = {m["metric_id"] for m in self.out["metrics"]}
        self.assertIn("SM-03", ids)            # still effective in Nov 2026
        self.assertNotIn("SM-03R", ids)        # starts Dec 2026
        self.assertFalse([d for d in self.out["dq"] if d["status"] == "FAIL"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
