# TVI Enterprise Network, CO3094 Assignment 2

Advanced Enterprise Network Design and Implementation for TechViet Innovations.
Class CC04. Members: Nguyen Xuan An 2452023, Kieu Gia Bao 2410236, Nguyen Duc Trung 2413702, Tran Thanh Nguyen 2352839, Nguyen Phuoc Nhat Duy 2452205.

## Contents

| Folder | Content |
|---|---|
| `Report/` | `TVI_Technical_Explanation_Report.pdf` |
| `Configurations/HQ_Startup_Configs/`, `Hanoi_Startup_Configs/`, `DaNang_Startup_Configs/` | Campus switches (`*_startup.cfg`) and edge routers (`*_intended.cfg`) |
| `Configurations/ISP/`, `DataCentre/`, `DataCentre_Underlay_IOSv/` | Provider simulation, EVPN-VXLAN fabric, IOSv version of the underlay |
| `Configurations/Policy_Modules/` | Access lists, relay, NAT and QoS for each device, with rollback files |
| `Configurations/Servers/` | Kea DHCP, BIND, chrony and rsyslog files for SRV01 and SRV02 |
| `Automation/` | `auto_provision.py`, `inventory.yaml`, payloads, `backups/`, `logs/` |
| `design/`, `tests/`, `lab/` | IP plan, cable list, Draw.io diagrams, test table, console evidence, SNMPv3 template |

`*_startup.cfg` files are exports of `show startup-config`; the first line gives the date. The exports of HQ-DIST01, HQ-ACC01 and the four Hanoi switches are from 21/12/2026 and contain the access lists. For the other switches, load the files in `Policy_Modules/` after the startup file.
`*_intended.cfg` files are the configurations we loaded in the lab as designed. They are not exports from the devices.

Passwords and keys were removed. Look for `<da bo>` (removed) and `<<IKEV2_PSK>>` and set your own values.

## 1. Run the automation without a lab

Needs Python 3.10 or newer. Run from this folder.

Windows (PowerShell):

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r Automation\requirements.txt
.\.venv\Scripts\python.exe Automation\auto_provision.py --offline --all
```

Linux or macOS:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r Automation/requirements.txt
.venv/bin/python Automation/auto_provision.py --offline --all
```

Offline mode compares the policy with the exported configurations of the 12 switches. It connects to nothing. Nine switches show 0 changes. HQ-DIST02 and the two Da Nang distribution switches show 5, because their export (16/12) is older than the provisioning run of 19/12. Results go to `Automation/backups/<UTC time>/` and `Automation/logs/automation.log`.

## 2. Build the lab

1. Install GNS3 2.2.61 with KVM. Import Cisco IOSv 15.9(3)M6, IOSvL2 15.2, Arista vEOS 4.29.2F and Ubuntu 24.04. Images are not included because of their licences.
2. Create the nodes and cables from `design/link-map.csv` and `design/diagrams/physical-topology.drawio`.
3. On each switch, open the console, enter `configure terminal`, paste the startup file, create a local user with privilege 15, run `crypto key generate rsa modulus 2048`, then `write memory`.
4. Load the ISP routers, then the edge routers. Use the same IKEv2 key on both ends of a tunnel.
5. Copy `Configurations/Servers/srv01` and `srv02` to the two Ubuntu servers and run `install.sh`.
6. For each device in `Policy_Modules/`, load `*_1_prepare.cfg` first and `*_2_apply.cfg` second.

A host with 16 GB of RAM cannot start all 50 nodes. Start HQ first, then one branch, then the data centre alone.

## 3. Run the automation on live switches

Check each SSH host key as described in `Automation/README.md`. Then:

```sh
python Automation/auto_provision.py --device TVI-HQ-ACC02
python Automation/auto_provision.py --device TVI-HQ-ACC02 --apply --reviewed-run RUN_ID
```

The first command only prints the plan and a `RUN_ID`. The second applies the plan you reviewed. Run the first command again: it should report 0 changes.

## 4. Quick checks

| Check | Command | Expected |
|---|---|---|
| Gateway | `show standby brief` on DIST01 | Active, priority 110 |
| LACP | `show etherchannel summary` | `Po1(SU)`, both ports `(P)` |
| OSPF | `show ip ospf neighbor` | FULL on all routed links |
| VPN | `show crypto ikev2 sa` on an edge | READY |
| BGP | `show ip bgp` on HQ-EDGE01 | 10.20.0.0/16 and 10.30.0.0/16 with local preference 200 |
| DHCP | `ip dhcp` on a PC | Lease from 10.10.2.11 |

Items that are not finished are listed in section 14 of the report.
