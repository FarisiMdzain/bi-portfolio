"""
Manual Upload Validator: a pre-publish gate for business-supplied files.

Manual uploads (rulebooks, mapping tables, targets) are the most common cause of
broken dashboards: a renamed column, a blank key, a typo in a category. This
script checks a file against a JSON "data contract" BEFORE it is loaded into
the warehouse / Intelligent Cube. A file that fails is never uploaded.

Checks: required columns, no unexpected columns, non-null, unique key,
allowed values, regex pattern, and row-count change vs the previous version.

Usage:
  python src/manual_upload_validator.py contracts/sod_rulebook.contract.json samples/sod_rulebook_good.csv
  python src/manual_upload_validator.py contracts/sod_rulebook.contract.json samples/sod_rulebook_bad.csv --previous samples/sod_rulebook_good.csv
Exit code 0 = PASS (safe to upload), 1 = FAIL.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from pathlib import Path


def read(path: Path) -> tuple[list[str], list[dict]]:
    with path.open(newline="", encoding="utf-8-sig") as f:   # utf-8-sig: tolerate Excel's BOM
        r = csv.DictReader(f)
        return [c.strip() for c in (r.fieldnames or [])], [{k.strip(): (v or "").strip() for k, v in row.items()} for row in r]


def validate(contract: dict, cols: list[str], rows: list[dict], previous_count: int | None = None) -> list[str]:
    errs: list[str] = []
    spec = contract["columns"]
    missing = [c for c in spec if c not in cols]
    extra = [c for c in cols if c not in spec]
    if missing:
        errs.append(f"Missing required column(s): {missing}")
    if extra and not contract.get("allow_extra_columns", False):
        errs.append(f"Unexpected column(s): {extra}")
    if len(rows) < contract.get("min_rows", 1):
        errs.append(f"Too few rows: {len(rows)} < {contract.get('min_rows', 1)}")

    for col, rule in spec.items():
        if col not in cols:
            continue
        for i, row in enumerate(rows, start=2):  # line 1 = header
            v = row.get(col, "")
            if rule.get("required") and v == "":
                errs.append(f"Line {i}: '{col}' is blank")
                continue
            if v and "allowed" in rule and v not in rule["allowed"]:
                errs.append(f"Line {i}: '{col}'='{v}' not in allowed list")
            if v and "pattern" in rule and not re.fullmatch(rule["pattern"], v):
                errs.append(f"Line {i}: '{col}'='{v}' does not match pattern {rule['pattern']}")

    key = contract.get("unique_key", [])
    if key and all(k in cols for k in key):
        seen: dict[tuple, int] = {}
        for i, row in enumerate(rows, start=2):
            t = tuple(row[k] for k in key)
            if t in seen:
                errs.append(f"Line {i}: duplicate key {dict(zip(key, t))} (first seen line {seen[t]})")
            seen.setdefault(t, i)

    if previous_count:
        change = abs(len(rows) - previous_count) / previous_count
        if change > contract.get("max_row_change_pct", 50) / 100:
            errs.append(f"Row count moved {change:.0%} vs previous file ({previous_count} -> {len(rows)}). Confirm with the file owner")
    return errs


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("contract", type=Path)
    ap.add_argument("file", type=Path)
    ap.add_argument("--previous", type=Path, help="previously accepted version, for row-count drift check")
    a = ap.parse_args()
    contract = json.loads(a.contract.read_text())
    cols, rows = read(a.file)
    prev = len(read(a.previous)[1]) if a.previous else None
    errs = validate(contract, cols, rows, prev)
    print(f"Contract : {contract['name']} v{contract['version']} (owner: {contract['owner']})")
    print(f"File     : {a.file.name}  ({len(rows)} rows)")
    if errs:
        print(f"RESULT   : FAIL - {len(errs)} issue(s). DO NOT UPLOAD")
        for e in errs:
            print(f"  - {e}")
        return 1
    print("RESULT   : PASS - safe to upload and re-publish the cube")
    return 0


if __name__ == "__main__":
    sys.exit(main())
