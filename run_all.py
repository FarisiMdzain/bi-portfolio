"""
One command to rebuild everything: generate synthetic data, build models,
publish dashboard data and reports, then run reconciliation tests.

    python run_all.py              # build + test
    python run_all.py --no-tests   # build only

Standard library only (Python 3.10+). No pip install needed.
"""
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent
STEPS = [
    ("projects/01-isms-compliance-mi", "src/generate_data.py"),
    ("projects/01-isms-compliance-mi", "src/build_isms.py"),
    ("projects/02-iam-access-controls-mi", "src/generate_data.py"),
    ("projects/02-iam-access-controls-mi", "src/build_warehouse.py"),
    ("projects/03-bi-refresh-ops-monitor", "src/simulate_refresh_logs.py"),
    ("projects/03-bi-refresh-ops-monitor", "src/refresh_monitor.py"),
    ("projects/04-od-budget-initiative-tracker", "src/build.py"),
    (".", "tools/build_site_docs.py"),          # Abbreviations + Guide tabs
]

for cwd, script in STEPS:
    print(f"\n=== {cwd}/{script}")
    r = subprocess.run([sys.executable, script], cwd=REPO / cwd)
    if r.returncode:
        sys.exit(f"FAILED: {cwd}/{script} (exit {r.returncode})")

if "--no-tests" not in sys.argv:
    print("\n=== reconciliation tests")
    sys.exit(subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"], cwd=REPO).returncode)
