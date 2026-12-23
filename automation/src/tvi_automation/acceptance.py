"""Check evidence references and report recorded outcomes without changing the matrix."""
import argparse
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
CORE = {f"T{i:02}" for i in range(1, 17)}
STATES = {"PARTIAL", "PASS", "FAIL", "NOT_RUN", "BLOCKED", "NOT_IMPLEMENTED"}


def summarize(root):
    groups = {"core": {}, "supplementary": {}}
    seen = set()
    issues = []
    with (root / "tests/test-matrix.csv").open(encoding="utf-8-sig", newline="") as file:
        for row in csv.DictReader(file):
            key, state = row["test_id"], row["status"]
            if None in row or None in row.values() or not key or key in seen or state not in STATES:
                raise ValueError("Invalid or duplicate matrix row")
            seen.add(key)
            group = groups["core" if key in CORE else "supplementary"]
            group.setdefault(state, []).append(key)
            if state in {"PASS", "FAIL", "PARTIAL"} or row["evidence_path"]:
                path = (root / row["evidence_path"]).resolve()
                if not path.is_relative_to(root.resolve()) or not path.is_file() or not path.stat().st_size:
                    issues.append(key)
    return {**groups, "missing_tests": sorted(CORE - seen), "missing_evidence": issues}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--require-pass", action="store_true", help="Also fail if any T01–T16 is not PASS")
    args = parser.parse_args()
    result = summarize(ROOT)
    print(json.dumps(result, indent=2))
    if result["missing_tests"] or result["missing_evidence"]:
        return 2
    return int(args.require_pass and set(result["core"]) != {"PASS"})


if __name__ == "__main__":
    raise SystemExit(main())
