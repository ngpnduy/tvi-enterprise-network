"""Regression checks for false-ready and inconsistent service handoffs."""
import csv
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import shutil
import tempfile
import unittest

import yaml

from validate_services import validate


class HandoffValidationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        source = Path(__file__).resolve().parents[1]
        for relative in (
            "design/policies/access-policy.csv", "design/addressing/ip-plan.csv", "design/addressing/link-map.csv",
            "automation/payloads/baseline.yaml", "tests/results/service-acceptance.json",
        ):
            target = self.root / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source / relative, target)
        # Unit fixtures exercise documents independently of machine-specific
        # runtime captures. Proof tests explicitly add their own PASS evidence.
        acceptance_path = self.root / "tests/results/service-acceptance.json"
        acceptance = json.loads(acceptance_path.read_text(encoding="utf-8"))
        for check in acceptance["checks"].values():
            check.update(status="BLOCKED", checked_at=None, evidence=[], blocker="TEST_PENDING")
        acceptance_path.write_text(json.dumps(acceptance), encoding="utf-8")

    def test_planned_is_valid_but_never_ready(self):
        result = validate(self.root)
        self.assertEqual(result["validation"], "PASS")
        self.assertEqual(result["readiness"], "BLOCKED")
        self.assertTrue(any(item["id"] == "M4-B01" for item in result["blockers"]))
        self.assertEqual(result["approved_service_allocations"], {})
        self.assertIn("10.10.2.11", result["canonical_service_allocations"]["TVI-HQ-SRV01"])

    def test_extra_csv_column_is_rejected(self):
        path = self.root / "design/policies/access-policy.csv"
        lines = path.read_text(encoding="utf-8").splitlines()
        lines[1] += ",unexpected"
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        self.assertIn("wrong CSV column count", " ".join(validate(self.root)["errors"]))

    def test_unknown_endpoint_is_rejected(self):
        path = self.root / "automation/payloads/baseline.yaml"
        baseline = yaml.safe_load(path.read_text(encoding="utf-8"))
        baseline["ntp_servers"] = ["10.10.70.10"]
        path.write_text(yaml.safe_dump(baseline), encoding="utf-8")
        self.assertIn("lacks a canonical server allocation", " ".join(validate(self.root)["errors"]))

    def test_approved_baseline_requires_approved_allocations(self):
        path = self.root / "automation/payloads/baseline.yaml"
        baseline = yaml.safe_load(path.read_text(encoding="utf-8"))
        baseline["status"] = "approved"
        path.write_text(yaml.safe_dump(baseline), encoding="utf-8")
        self.assertIn("lacks an APPROVED server allocation", " ".join(validate(self.root)["errors"]))

    def edit_server_allocation(self, hostname, **values):
        path = self.root / "design/addressing/ip-plan.csv"
        with path.open(encoding="utf-8-sig", newline="") as stream:
            reader = csv.DictReader(stream)
            fields, rows = reader.fieldnames, list(reader)
        row = next(row for row in rows if row["device"] == hostname)
        row.update(values)
        with path.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)

    def test_ipv6_link_local_gateway_is_accepted(self):
        self.edit_server_allocation("TVI-HQ-SRV01", gateway_ipv6="fe80::1")
        result = validate(self.root)
        self.assertEqual(result["validation"], "PASS")
        self.assertIn("2001:db8:10:70::11", result["canonical_service_allocations"]["TVI-HQ-SRV01"])

    def test_approved_rows_are_reported_separately(self):
        self.edit_server_allocation("TVI-HQ-SRV01", status="APPROVED")
        result = validate(self.root)
        self.assertEqual(set(result["approved_service_allocations"]), {"TVI-HQ-SRV01"})
        self.assertEqual(result["readiness"], "BLOCKED")

    def test_host_cidr_must_match_subnet_prefix(self):
        self.edit_server_allocation("TVI-HQ-SRV01", device_ipv4="10.10.2.11/24")
        self.assertIn("host CIDR prefix", " ".join(validate(self.root)["errors"]))

    def test_off_subnet_ipv4_gateway_is_rejected(self):
        self.edit_server_allocation("TVI-HQ-SRV01", gateway_ipv4="10.10.3.1")
        self.assertIn("TVI-HQ-SRV01 IPv4", " ".join(validate(self.root)["errors"]))

    def test_off_subnet_global_ipv6_gateway_is_rejected(self):
        self.edit_server_allocation("TVI-HQ-SRV01", gateway_ipv6="2001:db8:10:71::1")
        self.assertIn("TVI-HQ-SRV01 IPv6", " ".join(validate(self.root)["errors"]))

    def test_duplicate_server_address_is_rejected(self):
        self.edit_server_allocation("TVI-HQ-SRV02", device_ipv4="10.10.2.11")
        self.assertIn("duplicate server address", " ".join(validate(self.root)["errors"]))

    def test_wrong_yaml_status_type_reports_error(self):
        path = self.root / "automation/payloads/baseline.yaml"
        baseline = yaml.safe_load(path.read_text(encoding="utf-8"))
        baseline["status"] = ["planned"]
        path.write_text(yaml.safe_dump(baseline), encoding="utf-8")
        self.assertIn("status must be planned or approved", " ".join(validate(self.root)["errors"]))

    def test_aaa_cannot_be_enabled_without_fallback_proof(self):
        path = self.root / "automation/payloads/baseline.yaml"
        baseline = yaml.safe_load(path.read_text(encoding="utf-8"))
        baseline["aaa"] = {"approved": True, "commands": ["aaa new-model"]}
        path.write_text(yaml.safe_dump(baseline), encoding="utf-8")
        self.assertIn("AAA approved=false", " ".join(validate(self.root)["errors"]))

    def test_approved_policy_cannot_hide_pending_enforcement(self):
        path = self.root / "design/policies/access-policy.csv"
        with path.open(encoding="utf-8", newline="") as stream:
            reader = csv.DictReader(stream)
            fields, rows = reader.fieldnames, list(reader)
        rows[0].update(status="APPROVED", device_interface="SVI_PENDING_LINK_MAP")
        with path.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)
        self.assertIn("unresolved enforcement", " ".join(validate(self.root)["errors"]))

    def test_pass_requires_actual_evidence(self):
        path = self.root / "tests/results/service-acceptance.json"
        acceptance = json.loads(path.read_text(encoding="utf-8"))
        acceptance["checks"]["mac_ssh"]["status"] = "PASS"
        path.write_text(json.dumps(acceptance), encoding="utf-8")
        self.assertIn("mac_ssh PASS lacks valid proof", " ".join(validate(self.root)["errors"]))

    def write_preflight(self, date, free_gib, observed=None):
        path = self.root / f"tests/evidence/host/host-preflight-{date}.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({
            "observed_at_utc": (observed or datetime.now(timezone.utc)).isoformat(),
            "storage": {"free_bytes": free_gib * 2**30},
        }), encoding="utf-8")
        return path

    def test_latest_snapshot_replaces_previous_storage_result(self):
        self.write_preflight("2026-12-02", 3)
        latest = self.write_preflight("2026-12-03", 35)
        result = validate(self.root)
        self.assertEqual(result["preflight_evidence"], latest.relative_to(self.root).as_posix())
        self.assertFalse(any(item["id"] == "M4-B02" for item in result["blockers"]))

    def test_invalid_latest_snapshot_does_not_reuse_older_pass(self):
        self.write_preflight("2026-12-02", 35)
        latest = self.write_preflight("2026-12-03", 35)
        latest.write_text("{incomplete", encoding="utf-8")
        self.assertTrue(any(item["id"] == "M4-B02" for item in validate(self.root)["blockers"]))

    def test_stale_snapshot_cannot_clear_storage_gate(self):
        self.write_preflight("2026-12-02", 35, datetime.now(timezone.utc) - timedelta(days=2))
        self.assertTrue(any("stale" in item["detail"] for item in validate(self.root)["blockers"]))


if __name__ == "__main__":
    unittest.main()
