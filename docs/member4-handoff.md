# Member 4 handoff v1 — 2 December 2026

**Active host update, 4 December:** IOSvL2 2020 is imported on WSL2 KVM, all three N2-dev switches booted with 16 e1000 interfaces and 1024 MiB each. Cloud is wired through a dedicated TAP to ACC01 Gi2/0; default startup config export/reimport and template persistence passed. Same API endpoint and credentials. Member 2 can configure/test LAN now. Feature approval, teammate console and Mac device SSH remain pending. [Current handoff](member2-host-handoff.md), [runbook](../lab/wsl-host-runbook.md). Older dated installation/image-missing narratives below are historical.


**Overall state: DRAFT / runtime BLOCKED.** The policy and service plan are prepared. The supplied server allocation and management IPv4 prefixes have been recorded; both NTP/Syslog baseline lists are filled. Review/provisioning approval and remote device SSH/recovery remain open; actual switch boot and local saved-config reimport now passed. Passing a document check does not establish a working host or complete the image milestone.

**Address handoff, 3 December:** the owner supplied SRV01/SRV02, server subnet/gateways, HQ/HN/DN management IPv4 prefixes and AUTO01. These are now reconciled in [the canonical IP plan](../design/ip-plan.csv), [service plan](../configurations/services/README.md) and [proposed baseline](../automation/payloads/baseline.yaml). The IPv6 gateway remains `fe80::1` and needs its actual server-facing interface at deployment. Baseline endpoints are `10.10.2.11` and `10.10.2.12`; IPv6 endpoint values remain in the IP/service plan pending adapter review. AAA stays disabled.

The proposed baseline can now be reviewed by Member 5 without waiting for the host or WAN tests. Missing management gateways/IPv6, client scopes and link/interface map affect later integration; they do not erase the supplied server allocation. No Member 5 review or full design-v1 sign-off is implied by recording this input.

**Member 2 host request, 3 December:** [the access handoff](member2-host-handoff.md) records server/console requirements, the official 16-adapter IOSvL2 template, missing image/KVM, and the requested Cloud-to-ACC01 management connection. The VM joined the tailnet at `100.119.42.5`; authenticated API port 80 and an existing VPCS console passed a self-test at that address. A scoped IPv4/IPv6 input filter allows API/console ports. One unresponsive VM episode was recovered by restarting only the canary; its tailnet login persisted. A teammate-side test is still pending. AUTO01 ownership is not yet clear, so `10.10.1.20/25` has not been assigned to a machine.

**Continuation, 3 December:** following package cleanup, the owner explicitly authorized permanent deletion of both disposable old VMs (`Ubuntu` and `NetApp-EndHost`), including guest data. That recovered 13.59 GiB on E: and 0.43 GiB on C:; host data outside their approved folders was preserved. See [removal evidence](../tests/evidence/host/old-vm-removal-2026-12-03.json).

A new isolated `TVI-GNS3-Canary` VM was imported using existing VirtualBox 7.2.6, with 4 vCPUs / 2 GiB RAM and localhost-only access. GNS3 server 2.2.61, two VPCS nodes, the local console, saved configurations, export and reimport all worked. **KVM failed:** `/dev/kvm` is absent and the VirtualBox log says nested virtualization cannot be enabled in NEM mode. This is local control-plane evidence, not approved-switch or remote-device acceptance. Tailscale 1.106.3 is installed inside the VM but needs team login; no routes are advertised. The test projects are closed and the VM was shut down cleanly. [Canary evidence](../tests/evidence/host/gns3-canary-2026-12-03.json).

The final 12:00 Vietnam snapshot reports C: 17.21 GiB and E: 18.34 GiB free, below the original full-lab 30 GiB allowance. The factory Linux password was replaced and GNS3 API authentication verified (unauthenticated HTTP 401, authenticated HTTP 200); credentials remain in ignored local storage, outside the handoff bundle. Windows GNS3 GUI and VMware remain uninstalled. The VMware route needs the owner's Broadcom download/login and administrator installation, followed by a new acceleration test. No Windows security/BIOS changes or host reboot were performed. The document handoff remains DRAFT, and the shared-host acceptance remains BLOCKED.

## Deliverables available now

| Image item | Artifact | Current state | Next acceptance owner |
|---|---|---|---|
| Access matrix v1 | `design/access-policy.csv` and zone definitions in `design/README.md` | DRAFT; dual-stack intent, no interface binding | Member 1 + Member 2/3 review; Member 4 resolves enforcement |
| HQ service plan | `configurations/services/README.md` | DRAFT; two nodes, supplied addresses, HA approach, ports, relay and test handoff | Member 2 reviews relay/IPv6; Member 4 implements later |
| Server addresses | Canonical `design/ip-plan.csv`; service plan references those rows | Supplied allocation RECORDED and reconciled; full design-v1 remains incomplete | Member 1 owns the canonical plan; Member 4 uses exact supplied values |
| Proposed baseline | `automation/payloads/baseline.yaml` | DRAFT; both IPv4 NTP/Syslog endpoint lists filled; banner retained; AAA disabled | Member 5 reviews schema/platform commands now |
| Shared host | `lab/environment.md`, `lab/host-runbook.md`, host/canary evidence | WSL GNS3/KVM and three IOSvL2 boots work; remote console/SSH and feature acceptance still pending | Member 4 operates; Members 2/5 witness boot/access |

Run from the project root:

```powershell
python lab/validate_member4.py
python lab/validate_member4.py --require-ready
powershell -NoProfile -File lab/scripts/host-preflight.ps1 -LabPath 'E:\Bean\hcmut\documents(real)\Computer Network'
powershell -NoProfile -File lab/scripts/stage-host-assets.ps1
```

The first command checks document structure and prints readiness blockers; exit 0 means that validation passed, not that the lab is ready. `--require-ready` exits 2 while required review/input/runtime evidence is incomplete; malformed files exit 1. Host preflight only reads system state and prints JSON.

## Who depends on Member 4?

| Consumer | Handoff needed | Work that can proceed before it |
|---|---|---|
| Member 1 | Server requirements, approved policy intent and service destinations | Remaining design and routing plan |
| Member 2 | Bootable host and image, later DHCP/relay details for trust ports | Switching drafts and independent image probes |
| Member 3 | Host resources, images and module schedule | WAN/DC drafts and independent probes |
| Member 5 | Baseline contract, actual device endpoint, real Mac→device SSH | Parsing, validation, adapters and offline error handling |

The single device inventory remains `automation/inventory.yaml`, maintained by Member 5. This handoff creates no alternate inventory. Member 1 owns the IP/link allocation, Member 2 owns switch SSH, and Member 3 owns routing/tunnel interfaces. Keep their configuration boundaries.

## Blocker register

| ID | Missing result | Responsible person / dependency | Unblock evidence |
|---|---|---|---|
| M4-B01 | Remaining network plan for integration; server allocation and management IPv4 prefixes are received | Member 1 allocation/link map; Member 4 reconciliation | Management gateways/IPv6, remaining VLAN client scopes and actual link/interface map; do not guess missing values |
| M4-B02 | Full-lab storage headroom | Member 4 / host owner | Original 30 GiB free-volume allowance remains unmet; measured small C-runtime/E-staging canary succeeded separately |
| M4-B03 | RESOLVED for file/import/boot; image feature approval still with Member 2 | Member 4 fetched/hash-verified/imported; Member 2 probes features | IOSvL2 2020 identity/size matches registry; all three nodes booted. No feature/licensing sign-off implied |
| M4-B04 | RESOLVED for selected compute and actual switch boot | Member 4 | WSL QEMU/KVM runs all three IOSvL2 with 16 ports; show version and service-user KVM fds recorded |
| M4-B05 | Tailnet authentication, approved management routes and access policy | Member 4 + tailnet administrator; requires M4-B01/B04 | Team connection, approved subnet route and successful private GNS3 console access |
| M4-B06 | Real SSH/Netmiko from Member 5's Mac | Member 2 enables SSH; Member 4 supplies path; Member 5 tests | Timestamped read-only device command from Mac; redacted output |
| M4-B07 | Export/import recovery | Member 4; Member 2/5 verify | Saved config, project export and successful reimport/boot/SSH |
| M4-B08 | Policy/baseline review | Member 1/2/3 review policy; Member 5 reviews baseline | Reviewers and time recorded; approved endpoints and resolved interface map |
| M4-B09 | Host schedule and private credentials handoff | Member 4 / host owner | Confirmed operating hours and privately shared credentials; no secrets in Git |

Input unavailability does not stop drafts, static validation, capacity measurement or isolated capability tests. The default full-lab storage gate remains in force. The small canary used measured reserves on both drives; its isolated `192.0.2.0/30` test link is not an integrated address allocation and is never advertised to Tailscale.

## Acceptance record

| Check | Status | Evidence / required action |
|---|---|---|
| Policy CSV + baseline YAML structure | See `tests/results/member4-validation.json` | Re-run validator after every edit |
| HQ service plan prepared | DRAFT | Service plan above; no running-service claim |
| Server allocation reconciled | RECORDED | Supplied IPv4/IPv6 addresses and server gateways match canonical rows and service plan; baseline IPv4 endpoints match |
| Policy approved / interfaces resolved | BLOCKED M4-B08 | Matrix uses named zones and PENDING enforcement locations |
| Baseline approved for apply | BLOCKED M4-B08 | Endpoint lists filled; `status: draft`; AAA false; Member 5 review still required |
| Host appliance boot | PASS (host scope) | Three actual IOSvL2 nodes boot, 16 interfaces verified, resources measured; no Member 2 feature or remote-access acceptance implied |
| Remote GNS3 project and console | BLOCKED M4-B05 | Tailnet login and port filter configured; Member 2 reports API HTTP 401 over Tailscale. Authenticated project access and actual teammate console still outstanding |
| Mac SSH/Netmiko | BLOCKED M4-B06 | Member 5 witness required |
| Recovery | BLOCKED M4-B07 (remote device scope) | Actual IOSvL2 saved-config export/reimport boot and template persistence passed locally; Mac device SSH recovery still pending |
| Host schedule confirmed | BLOCKED M4-B09 | Hours must be supplied by owner |

No review or runtime check may be marked PASS just from prepared commands. Full services/ACL/NAT/QoS deployment, T04/T08/T10/T15, and advanced design work remain subsequent milestones from `task_assignment.md`.

## Final-night procedure

Release the drafts for offline work immediately. At 23:45 prioritize validation, capturing actual evidence and packaging. By 23:55 hand over the current files and exact blockers. If midnight passes with prerequisites missing, preserve the real state and record the next attempt in Vietnam time; do not backdate results. No messages to teammates or publication are performed by this document.
