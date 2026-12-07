"""
MicroStrategy adapter: the seam between the monitor and a real MSTR environment.

* OFFLINE (default): reads data/cube_refresh_log.csv, the simulated history
  used in this portfolio.
* LIVE: uses the official `mstrio-py` library (MicroStrategy REST API) to
  re-publish a failed Intelligent Cube after the root cause is fixed.

Live mode is a sketch for illustration. Object IDs, credentials and the exact
mstrio-py calls must be checked against the environment's library version.
Credentials come from environment variables (or a vault), never from code.

Usage:
  python src/mstr_adapter.py status                       # offline: latest status per cube
  python src/mstr_adapter.py republish --cube-id <ID>     # live: needs MSTR_* env vars + mstrio-py
"""
from __future__ import annotations

import argparse
import csv
import os
import sys
from pathlib import Path

LOG = Path(__file__).resolve().parent.parent / "data" / "cube_refresh_log.csv"


def offline_status() -> list[dict]:
    with LOG.open() as f:
        rows = list(csv.DictReader(f))
    latest: dict[str, dict] = {}
    for r in rows:  # file is ordered by time; last row per cube wins
        latest[r["cube_name"]] = r
    return list(latest.values())


def live_republish(cube_id: str) -> None:
    try:
        from mstrio.connection import Connection
        from mstrio.project_objects.datasets import OlapCube
    except ImportError:
        sys.exit("mstrio-py not installed: pip install mstrio-py")
    conn = Connection(
        base_url=os.environ["MSTR_BASE_URL"],            # e.g. https://<env>/MicroStrategyLibrary/api
        username=os.environ["MSTR_USERNAME"],
        password=os.environ["MSTR_PASSWORD"],
        project_name=os.environ.get("MSTR_PROJECT", "IAM Reporting"),
    )
    try:
        cube = OlapCube(connection=conn, id=cube_id)
        print(f"Re-publishing cube {cube.name} ({cube_id}) ...")
        cube.publish()
        print("Publish request submitted. Confirm completion in the monitor / Workstation.")
    finally:
        conn.close()


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("status")
    rp = sub.add_parser("republish")
    rp.add_argument("--cube-id", required=True)
    a = ap.parse_args()
    if a.cmd == "status":
        for r in offline_status():
            print(f"{r['cube_name']:<26} {r['business_date']}  attempt {r['attempt']}  {r['status']:<8} {r['error_code']}")
    else:
        live_republish(a.cube_id)


if __name__ == "__main__":
    main()
