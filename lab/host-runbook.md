# Shared host runbook — Member 4

**Shared-host procedure with a tested local canary.** Follow the blocker register in `../docs/member4-handoff.md`. On 3 December the owner explicitly approved deleting `Ubuntu` and `NetApp-EndHost`, including their guest data; both were removed. Preserve all other host data and VM disks.

## Tested local canary — 3 December

`TVI-GNS3-Canary` uses existing VirtualBox 7.2.6, 4 vCPUs and 2048 MiB RAM, stored at `C:\Users\HI\VirtualBox VMs\TVI-GNS3-Canary`. It is running for Member 2 access preparation and has joined Tailscale at `100.119.42.5`. The latest [Member 2 handoff](../docs/member2-host-handoff.md) and [evidence](../tests/evidence/host/member2-handoff-2026-12-03.json) record the API/console self-test and recovery from one unresponsive episode; remote-teammate verification remains pending. Its NAT-only network exposes these forwards only on Windows loopback:

| Local endpoint while running | Purpose | Observed result |
|---|---|---|
| `http://127.0.0.1:18080/v2/version` | GNS3 server API; guest TCP 80 | Version 2.2.61; API authentication now enabled |
| `127.0.0.1:18022` | Linux appliance SSH; guest TCP 22 | Local probe worked; does not count as device SSH |
| `127.0.0.1:15000` | First test node console; guest TCP 5000 | Actual VPCS `show ip` worked; check allocated ports before reuse |

Start only when host memory/disk headroom is available:

```powershell
& 'C:\Program Files\Oracle\VirtualBox\VBoxManage.exe' startvm 'TVI-GNS3-Canary' --type headless
curl.exe --user member4 http://127.0.0.1:18080/v2/version
# After saving/stopping nodes and closing projects:
& 'C:\Program Files\Oracle\VirtualBox\VBoxManage.exe' controlvm 'TVI-GNS3-Canary' acpipowerbutton
```

The first project is `M4-local-vpcs-canary`; its separate restored copy is `M4-local-vpcs-recovery`. Both are closed, with auto-start disabled. Keep one copy running at a time. Their isolated `192.0.2.0/30` link is a disposable test fixture, never a Member 1 allocation or a subnet to advertise. The tested export is `lab/exports/M4-local-vpcs-canary-2.2.61-2026-12-03.gns3project` (1486 bytes, SHA-256 in the [evidence](../tests/evidence/host/gns3-canary-2026-12-03.json)); it needs built-in VPCS and no vendor image. For API restoration: stop the original, `POST /v2/projects/{new-uuid}/import` with the binary archive, then `POST /v2/projects/{new-uuid}/open` **before** starting its nodes. Saved addresses and ping were verified after import.

The factory Linux password has been replaced, and GNS3 API authentication is enabled. Verification passed: new-password Linux SSH, unauthenticated project API HTTP 401, authenticated project API HTTP 200. Credentials are only in the ignored local `lab/runtime/canary/access-private.json`; read that file privately when curl prompts, never copy it into Git or a handoff bundle. The new API username is `member4`; Linux username remains `gns3`. These are host appliance accounts, not device credentials or a second device inventory.

**Limits:** no `/dev/kvm`; explicit QEMU KVM launch failed. VirtualBox reports nested VT-x/AMD-V unavailable under NEM. Windows GUI/VMware are not installed; their installers/package are staged. Tailscale 1.106.3 is authenticated inside the guest but advertises no management routes. Its `tailscale0` input is limited to TCP 80, console TCP 5000–10000 and ICMP control traffic, for both IP families, using the isolated `tvi_gns3_tailnet` nft table and enabled `tvi-gns3-tailnet.service`. Do not add public/LAN forwards. Approved switch boot, actual teammate console, Mac→device SSH and switch recovery remain BLOCKED.

An independent diagnostic of the existing Ubuntu WSL2 distribution passed actual KVM guest execution using [the small probe](scripts/kvm-smoke.c); [evidence](../tests/evidence/host/wsl-kvm-probe-2026-12-03.json) records the exact scope. This is an alternative compute candidate, not a deployed GNS3 backend. The probe used root; a future service account needs KVM permissions. No Windows security/boot setting, Tailscale identity or active server endpoint was changed. A WSL compute would still need isolated GNS3/QEMU setup, networking/console/resource checks and the actual approved switch image before acceptance.

## Current host — 4 December

**Use [the WSL host runbook](wsl-host-runbook.md) for the active host.** GNS3 2.2.61 and QEMU now run on WSL2 with KVM under a dedicated service account, retaining `100.119.42.5:80`. The VirtualBox host is powered off; its tailscaled is disabled to prevent duplicate identity. PC1/PC2 and Cloud exist in `N2-dev`. Real QEMU 16-adapter/768 MiB boot, VPCS consoles, saved-config recovery and service restart passed. IOSvL2 is still absent; actual switch/peer-console/Mac-SSH acceptance remains pending. Earlier canary descriptions above and the original VMware procedure below are historical/planned alternatives, not the active configuration.

## 1. Original capacity gate and VMware installation plan

1. Run `scripts/host-preflight.ps1` from PowerShell and retain the redacted JSON under `tests/evidence/host/`. Select a lab volume with at least 30 GiB free for initial staging, image growth and a small recovery export; measure actual needs before importing larger modules. Current E: and C: free space are both below that budget.
2. Inventory disposable downloads/caches before cleanup. Resolve and check every deletion target; preserve source data, checkpoints, user media and unknown archives. Delete a VM/data-bearing VHDX only when the owner explicitly names it as disposable and authorizes guest-data loss; that approval applied only to the two old VMs already removed. If safe candidates are insufficient, leave M4-B02 BLOCKED and obtain capacity from the owner.
   After full-lab capacity is available, run `powershell -NoProfile -File lab/scripts/stage-host-assets.ps1` from the project root. This checks the 30 GiB gate, pins both official GNS3 2.2.61 downloads and verifies their SHA-256 hashes. `-CanaryAssessment` instead permits download-only staging with a 10 GiB guard; it does not install/import or pass full-lab readiness. Existing verified artifacts are reused. `lab/installers/` and `lab/runtime/` are ignored; the current canary runtime is separately on C: as recorded above.
3. Install VMware Workstation Pro from the official Broadcom distribution, and GNS3 GUI/server 2.2.61 with the matching VMware GNS3 VM package from the same GNS3 release. Broadcom documents an owner portal login/download and Windows administrator installation; both are outstanding here. The public update-catalog probe returned 404. A successful VMware installation alone does not prove guest acceleration: retest it. Record actual installed versions; no unplanned reboot or host security-setting change.
4. Import a **new** GNS3 VM; set 4 vCPUs and 4096 MiB RAM, enable supported nested virtualization. Free enough memory by closing owner-selected applications before boot. Do not infer BIOS state from WMI booleans while a Windows hypervisor is present; use the actual VM/KVM/appliance boot result.
5. Inside the VM inspect `/dev/kvm` and run `test -r /dev/kvm && test -w /dev/kvm`. Import the Member 2 approved IOSvL2 image; record version and SHA-256 locally. Boot one switch and one lightweight client. KVM probe and appliance boot are separate evidence items. Do not change Windows Hyper-V/VBS/BIOS settings automatically to resolve an error.
6. The GNS3 VM is the team's central main server; clients use the remote-server profile and the same GNS3 version. Start with `M4-canary`, individual `N1-dev`…`N5-dev`, then `TVI-integration`. Member 4 controls integration changes/start-stop. Shared GNS3 2.x projects have no per-user isolation.

Official downloads: [GNS3 2.2.61](https://github.com/GNS3/gns3-gui/releases/tag/v2.2.61), [VMware installation guidance](https://knowledge.broadcom.com/external/article/387947), [GNS3 VM setup](https://docs.gns3.com/docs/getting-started/setup-wizard-gns3-vm).

## 2. Private remote access through Tailscale

Target path:

```text
Team GNS3 client --Tailscale--> GNS3 VM API + actual console ports
Member 5 Mac --Tailscale approved subnet route--> GNS3 VM
             --dedicated management TAP/Cloud--> VLAN 99 --> device SSH
```

1. For the current VirtualBox canary, Tailscale 1.106.3 is installed **inside the GNS3 VM**, authenticated and `Running` at `100.119.42.5`. Its Linux password and API authentication are configured. If moving to a fresh VMware VM, repeat those setup and authentication steps; never copy auth keys into the repo or evidence. Windows host VPN access alone is insufficient.
2. Give the VM a dedicated management TAP/bridge connection, attached to a GNS3 Cloud on the **VM compute**, then the lab management segment. Use only the Member 1 approved prefix and a reserved gateway address for this connection. Add host routes through the lab's management gateway for any additional approved site management subnet; Member 1/3 own routing inside the lab.
3. Enable IPv4/IPv6 forwarding as required on this VM. Preserve unrelated sysctl/firewall settings. Advertise only the approved management prefixes with `tailscale set --advertise-routes=<approved-management-CIDRs>`. Never advertise `10.0.0.0/8`, corporate prefixes, WAN transit or default routes as a shortcut.
4. Tailnet administrator approves those routes and grants only team identities access to the VM API, allocated console ports and lab SSH. Retain subnet-router default SNAT for the first canary; document the VM management source address for device filters. This avoids requiring tailnet return routes on every lab device.
5. Discover the actual GNS3 API listener and console range from its configuration; default API TCP 3080 is a starting expectation, not an observed fact. Restrict listeners/firewall to the private path, set server authentication, and verify returned console addresses are reachable from clients. Do not expose emulator consoles publicly.
6. From a teammate's GNS3 client open the shared project **and an actual console**. From Member 5's Mac check the approved route and run native SSH to the device's real management IP/port, then a read-only Netmiko `show version`/equivalent. Ordinary device SSH credentials are separate from Tailscale authentication. Member 5 records the endpoint in the canonical inventory.

Sources: [Tailscale subnet routers](https://tailscale.com/docs/features/subnet-routers), [GNS3 shared main server](https://docs.gns3.com/docs/getting-started/installation/one-server-multiple-clients), [VPN protection of GNS3 consoles](https://docs.gns3.com/docs/getting-started/installation/remote-server).

Installation sources: [Tailscale Ubuntu 26.04 packages](https://pkgs.tailscale.com/stable/#ubuntu-resolute), [Broadcom download/login requirements](https://knowledge.broadcom.com/external/article/344595), [Windows administrator installation](https://knowledge.broadcom.com/external/article/387947).

## 3. Operating hours and ownership

Host hours are PENDING_OWNER_CONFIRMATION. Until confirmed, do not promise continuous availability. During agreed sessions: connect power, prevent sleep for that session, start only the required module, and keep at least one console/local recovery path. Schedule campus/WAN/DC separately when memory is tight. Owners configure their own modules; Member 4 controls host power, integration merges and exports. Restore the previous sleep setting when the session ends.

Stop order: owners save device configuration → export service/config changes → stop nodes cleanly → close project → shut down the GNS3 VM. Record unplanned outages with time and affected module. Tell the team through the agreed human coordination channel before maintenance.

## 4. Recovery acceptance

1. Save the sample switch startup config, export a project recovery package, record GNS3/image versions and hashes, and identify external base images required to restore. Keep vendor disks and secrets out of Git.
2. Stop the original project; import the export as a separate recovery project. Verify links, switch boot, saved settings, console and Mac→device SSH. Retain the original until the recovered copy is verified; run one copy at a time to avoid duplicate IPs.
3. Store the small reviewed export in `lab/exports/` if appropriate, sanitized startup config in `configurations/`, and timestamped results in `tests/evidence/host/`. Large local runtime files remain ignored. An export that depends on missing base images is not a self-contained recovery copy.
4. VM snapshots need additional disk headroom and are not a substitute for the tested project recovery package. A second independent recovery copy is still required for the later final acceptance milestone.

M4-B04/B05/B06/B07 close only after the corresponding real tests; a command listing or runbook is not a PASS.
