"""Read-only validation of service documents, separate from live acceptance.

Exit 0: structure valid (readiness may still be BLOCKED).
Exit 1: malformed/inconsistent documents. Exit 2: --require-ready unmet.
This checker never connects to devices or implements operator's provisioning.
"""
from __future__ import annotations

import argparse
import csv
from datetime import datetime, timedelta, timezone
import ipaddress
import json
from pathlib import Path

import yaml


POLICY_FIELDS = [
    "policy_id", "source_zone", "destination_zone", "ip_family", "protocol",
    "destination_port", "action", "reason", "device_interface", "owner", "status",
]
SERVERS = ("TVI-HQ-SRV01", "TVI-HQ-SRV02")
ACCEPTANCE_KEYS = (
    "policy_review", "baseline_review", "host_boot", "tailnet_route_review",
    "remote_console", "mac_ssh", "restore", "host_schedule",
)


def validate(root: Path) -> dict:
    root = root.resolve()
    errors: list[str] = []
    blockers: list[dict[str, str]] = []

    def block(code: str, message: str) -> None:
        blockers.append({"id": code, "detail": message})

    def read_csv(relative: str, fields: list[str] | None = None) -> list[dict]:
        try:
            with (root / relative).open(encoding="utf-8-sig", newline="") as stream:
                reader = csv.DictReader(stream)
                if fields is not None and reader.fieldnames != fields:
                    errors.append(f"{relative}: unexpected CSV header")
                rows = list(reader)
                for number, row in enumerate(rows, 2):
                    if None in row or any(value is None for value in row.values()):
                        errors.append(f"{relative}:{number}: wrong CSV column count")
                return rows
        except (OSError, csv.Error) as exc:
            errors.append(f"{relative}: {exc}")
            return []

    policy = read_csv("design/policies/access-policy.csv", POLICY_FIELDS)
    if not policy:
        errors.append("Access policy has no rules")
    ids: set[str] = set()
    for number, row in enumerate(policy, 2):
        label = f"access-policy.csv:{number}"
        if None in row or any(row.get(field) is None for field in POLICY_FIELDS):
            continue
        if any(not row.get(field, "").strip() for field in POLICY_FIELDS):
            errors.append(f"{label}: empty field")
        rule_id = row["policy_id"]
        if rule_id in ids:
            errors.append(f"{label}: duplicate policy ID {rule_id}")
        ids.add(rule_id)
        family, proto, ports = row["ip_family"], row["protocol"], row["destination_port"]
        if family not in {"4", "6"} or proto not in {"tcp", "udp", "icmp", "icmpv6", "ip"}:
            errors.append(f"{label}: invalid family/protocol")
        if (proto == "icmp" and family != "4") or (proto == "icmpv6" and family != "6"):
            errors.append(f"{label}: ICMP family mismatch")
        if proto in {"tcp", "udp"}:
            try:
                if not all(1 <= int(port) <= 65535 for port in ports.split(";")):
                    raise ValueError
            except ValueError:
                errors.append(f"{label}: invalid destination port")
        elif proto in {"icmp", "icmpv6"}:
            try:
                if not ports.startswith("type:") or not all(
                    0 <= int(value) <= 255 for value in ports.removeprefix("type:").split(";")
                ):
                    raise ValueError
            except ValueError:
                errors.append(f"{label}: invalid ICMP type list")
        elif proto == "ip" and ports != "any":
            errors.append(f"{label}: protocol ip must use port any")
        if row["action"] not in {"ALLOW", "DENY"}:
            errors.append(f"{label}: invalid action")
        if row["status"] not in {"PLANNED", "APPROVED"}:
            errors.append(f"{label}: invalid review status")
        if row["status"] == "APPROVED" and "PENDING" in row["device_interface"]:
            errors.append(f"{label}: approved rule still has unresolved enforcement")
    for family in ("4", "6"):
        rules = [row for row in policy if row.get("ip_family") == family]
        if not rules or not (
            rules[-1].get("source_zone") == "ALL_LAB_ZONES"
            and rules[-1].get("destination_zone") == "ALL_DESTINATIONS"
            and rules[-1].get("action") == "DENY"
        ):
            errors.append(f"Policy requires a final default deny for IPv{family}")
        if not any(row.get("source_zone") == "GUEST" and row.get("destination_zone") == "HQ_DNS_SERVERS"
                   and row.get("action") == "ALLOW" for row in rules):
            errors.append(f"Policy missing Guest DNS exception for IPv{family}")
    if any(row.get("status") != "APPROVED" for row in policy):
        block("M4-B08", "Access policy is planned; review and actual interface resolution required")

    ip_rows = read_csv("design/addressing/ip-plan.csv")
    canonical_endpoints: set[str] = set()
    approved_endpoints: set[str] = set()
    allocations: dict[str, list[str]] = {}
    approved_allocations: dict[str, list[str]] = {}
    allocation_statuses: dict[str, str] = {}
    used_addresses: set[str] = set()
    for hostname in SERVERS:
        rows = [row for row in ip_rows if row.get("device") == hostname
                and row.get("site") == "HQ" and row.get("vlan_id") == "70"]
        if len(rows) != 1:
            if len(rows) > 1:
                errors.append(f"{hostname}: duplicate canonical HQ VLAN 70 allocations")
            block("M4-B01", f"Expected one canonical HQ VLAN 70 allocation for {hostname}")
            continue
        row = rows[0]
        allocation_statuses[hostname] = row.get("status", "")
        if row.get("status") != "APPROVED":
            block("M4-B01", f"{hostname} allocation is {row.get('status', 'unreviewed')}; deployment approval pending")
        addresses: list[str] = []
        for family in (4, 6):
            subnet_key = "ipv4_subnet" if family == 4 else "ipv6_prefix"
            try:
                host_value = row[f"device_ipv{family}"]
                host_interface = ipaddress.ip_interface(host_value)
                address = host_interface.ip
                network = ipaddress.ip_network(row[subnet_key], strict=True)
                if "/" in host_value and host_interface.network.prefixlen != network.prefixlen:
                    raise ValueError("host CIDR prefix does not match the canonical subnet")
                gateway = ipaddress.ip_address(row[f"gateway_ipv{family}"])
                # An IPv6 default router can use its on-link link-local address.
                # The actual interface must be supplied by the lab link map.
                gateway_on_link = gateway in network or (family == 6 and gateway.is_link_local)
                hq_network = ipaddress.ip_network("10.10.0.0/16" if family == 4 else "2001:db8:10::/48")
                if (address.version != family or network.version != family or gateway.version != family
                        or address not in network or not gateway_on_link or address == gateway
                        or not network.subnet_of(hq_network)
                        or (family == 6 and network.prefixlen != 64)
                        or address == network.network_address or gateway == network.network_address
                        or (family == 4 and (address == network.broadcast_address or gateway == network.broadcast_address))):
                    raise ValueError("invalid subnet/address/gateway relationship")
                value = str(address)
                if value in used_addresses:
                    raise ValueError("duplicate server address")
                used_addresses.add(value)
                addresses.append(value)
            except (KeyError, TypeError, ValueError) as exc:
                errors.append(f"{hostname} IPv{family}: {exc}")
        allocations[hostname] = addresses
        if len(addresses) == 2:
            canonical_endpoints.update(addresses)
            if row.get("status") == "APPROVED":
                approved_endpoints.update(addresses)
                approved_allocations[hostname] = addresses
    if not any(row.get("site") == "HQ" and row.get("vlan_id") == "99"
               and row.get("status") == "APPROVED" for row in ip_rows):
        block("M4-B01", "Approved HQ management subnet is absent from the canonical IP plan")
    links = read_csv("design/addressing/link-map.csv")
    if not links or any(row.get("status") != "APPROVED" for row in links):
        block("M4-B01", "Canonical link map is empty or not fully approved")

    baseline: dict = {}
    try:
        payload = yaml.safe_load((root / "automation/payloads/baseline.yaml").read_text(encoding="utf-8"))
        if not isinstance(payload, dict):
            raise ValueError("expected a YAML mapping")
        baseline = payload
        required = {"status", "ntp_servers", "syslog_servers", "banner", "aaa"}
        if not required.issubset(baseline):
            raise ValueError("missing baseline keys")
        if not isinstance(baseline["status"], str) or baseline["status"] not in {"planned", "approved"}:
            errors.append("baseline.yaml: status must be planned or approved")
        for key in ("ntp_servers", "syslog_servers"):
            values = baseline[key]
            if not isinstance(values, list):
                errors.append(f"baseline.yaml: {key} must be a list")
                continue
            canonical_values: list[str] = []
            for value in values:
                try:
                    if not isinstance(value, str):
                        raise ValueError("endpoint must be a string")
                    address = str(ipaddress.ip_address(value))
                    canonical_values.append(address)
                    if address not in canonical_endpoints:
                        errors.append(f"baseline.yaml: {key} endpoint {value} lacks a canonical server allocation")
                    elif baseline["status"] == "approved" and address not in approved_endpoints:
                        errors.append(f"baseline.yaml: approved {key} endpoint {value} lacks an APPROVED server allocation")
                except ValueError as exc:
                    errors.append(f"baseline.yaml: {key}: {exc}")
            if len(canonical_values) != len(set(canonical_values)):
                errors.append(f"baseline.yaml: duplicate {key} endpoint")
            expected_ipv4 = {value for value in canonical_endpoints if ipaddress.ip_address(value).version == 4}
            if not values or not expected_ipv4.issubset(set(canonical_values)) or len(expected_ipv4) != 2:
                block("M4-B01", f"{key} must contain both canonical server IPv4 endpoints")
        if not isinstance(baseline["banner"], str) or not baseline["banner"].strip():
            errors.append("baseline.yaml: nonempty banner required")
        aaa = baseline["aaa"]
        if not isinstance(aaa, dict) or aaa.get("approved") is not False or aaa.get("commands") != []:
            errors.append("baseline.yaml: this handoff requires AAA approved=false and commands=[] until fallback proof")
        if baseline["status"] != "approved":
            block("M4-B08", "Baseline remains planned pending operator review")
    except (OSError, ValueError, KeyError, yaml.YAMLError) as exc:
        errors.append(f"baseline.yaml: {exc}")

    acceptance: dict = {}
    try:
        acceptance = json.loads((root / "tests/results/service-acceptance.json").read_text(encoding="utf-8-sig"))
        checks = acceptance["checks"]
        if not isinstance(checks, dict) or acceptance.get("schema_version") != 1:
            raise ValueError("invalid acceptance schema")
        for key in ACCEPTANCE_KEYS:
            check = checks.get(key, {})
            if not isinstance(check, dict) or check.get("status") not in {"PASS", "FAIL", "BLOCKED", "NOT_RUN"}:
                errors.append(f"acceptance: {key} has invalid/missing status")
                continue
            if not check.get("owner"):
                errors.append(f"acceptance: {key} needs an owner")
            if check["status"] != "PASS":
                block(check.get("blocker", "M4-B08"), f"Acceptance check {key}: {check['status']}")
                continue
            try:
                if not isinstance(check.get("checked_at"), str):
                    raise ValueError("timestamp with timezone required")
                stamp = datetime.fromisoformat(check["checked_at"].replace("Z", "+00:00"))
                if stamp.tzinfo is None or not isinstance(check["evidence"], list) or not check["evidence"]:
                    raise ValueError("timestamp with timezone and evidence list required")
                for relative in check["evidence"]:
                    evidence = (root / relative).resolve()
                    if not evidence.is_relative_to(root) or not evidence.is_file() or evidence.stat().st_size == 0:
                        raise ValueError("evidence must be a nonempty file inside this repository")
            except (KeyError, TypeError, ValueError, OSError) as exc:
                errors.append(f"acceptance: {key} PASS lacks valid proof: {exc}")
    except (OSError, ValueError, KeyError, TypeError) as exc:
        errors.append(f"service-acceptance.json: {exc}")

    snapshot_path = None
    observed_at = None
    try:
        snapshots = sorted((root / "tests/evidence/host").glob("host-preflight-*.json"), reverse=True)
        if not snapshots:
            raise ValueError("no dated preflight snapshot")
        # ISO-date filenames sort chronologically. Never silently fall back to an
        # older snapshot if the newest one is incomplete or invalid.
        snapshot_path = snapshots[0]
        snapshot = json.loads(snapshot_path.read_text(encoding="utf-8-sig"))
        observed_at = datetime.fromisoformat(snapshot["observed_at_utc"].replace("Z", "+00:00"))
        if observed_at.tzinfo is None:
            raise ValueError("snapshot timestamp needs a timezone")
        age = datetime.now(timezone.utc) - observed_at
        if age > timedelta(days=1) or age < -timedelta(minutes=5):
            block("M4-B02", "Newest preflight is stale or future-dated; rerun the host measurement")
        free = snapshot["storage"]["free_bytes"]
        if not isinstance(free, int) or isinstance(free, bool) or free < 30 * 2**30:
            block("M4-B02", "Measured lab volume has less than the 30 GiB initial storage budget")
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        block("M4-B02", "Newest read-only host preflight evidence is missing or invalid")

    return {
        "checked_at_utc": datetime.now(timezone.utc).isoformat(),
        "validation": "FAIL" if errors else "PASS",
        "readiness": "BLOCKED" if errors or blockers else "READY_FOR_REVIEWED_HANDOFF",
        "policy_rule_count": len(policy),
        "canonical_service_allocations": allocations,
        "approved_service_allocations": approved_allocations,
        "allocation_review_statuses": allocation_statuses,
        "preflight_evidence": str(snapshot_path.relative_to(root)).replace("\\", "/") if snapshot_path else None,
        "preflight_observed_at_utc": observed_at.isoformat() if observed_at else None,
        "errors": errors,
        "blockers": blockers,
        "scope_note": "Document validation is separate from live device/service acceptance. AAA stays disabled.",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--require-ready", action="store_true", help="exit 2 if readiness is blocked")
    args = parser.parse_args()
    result = validate(Path(__file__).resolve().parents[1])
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if result["errors"]:
        return 1
    return 2 if args.require_ready and result["readiness"] == "BLOCKED" else 0


if __name__ == "__main__":
    raise SystemExit(main())
