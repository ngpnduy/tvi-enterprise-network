# TVI Enterprise Network

> A three-site network lab that connects Ho Chi Minh City, Hanoi and Da Nang over two independent WAN paths. Each site can reach the simulated Internet locally while internal traffic stays on encrypted tunnels.

[Technical report](docs/report-latex/main.pdf) · [Logical topology](design/diagrams/logical-topology.png) · [Validation results](tests/test-matrix.csv)

## Network architecture

[![GNS3 lab showing the HQ data center, three campuses and both Internet providers](design/diagrams/gns3-topology.webp)](design/diagrams/gns3-topology.webp)

*GNS3 lab topology. From left to right, the HQ data center, Ho Chi Minh City campus, Hanoi and Da Nang. Select the image to view it at full size.*

### WAN overlay

```mermaid
flowchart TB
    subgraph HQ["Ho Chi Minh City · AS 65010"]
        services["DHCP and DNS pair"] --- core["Campus distribution"]
        core --- a["HQ Edge 1"]
        core --- b["HQ Edge 2"]
    end
    a ---|ISP A| hn1["Hanoi Edge 1"]
    a ---|ISP A| dn1["Da Nang Edge 1"]
    b ---|ISP B| hn2["Hanoi Edge 2"]
    b ---|ISP B| dn2["Da Nang Edge 2"]
    hn1 --- hn["Hanoi · AS 65020"]
    hn2 --- hn
    dn1 --- dn["Da Nang · AS 65030"]
    dn2 --- dn
```

Each WAN link in the diagram represents a dual-stack GRE tunnel protected by IPsec. The [full logical topology](design/diagrams/logical-topology.png) includes the provider routers, access layer and data center.

Each physical diagram pairs the cabling layout with a port map. Open the [WAN](design/diagrams/physical-topology-wan.png), [HQ](design/diagrams/physical-topology-hq.png), [Hanoi](design/diagrams/physical-topology-hn.png), [Da Nang](design/diagrams/physical-topology-dn.png) or [data center](design/diagrams/physical-topology-dc.png) view. Both [Draw.io sources](design/diagrams/) are editable.

OSPF carries routes inside each campus. BGP exchanges site summaries over the tunnels and prefers ISP A. A separate default route handles Internet traffic. At the edge, IPv4 overload translates corporate and guest addresses. IPv6 uses native routing. Discard routes catch internal destinations when both tunnels disappear.

## What happens when a link fails?

In two Hanoi trials, shutting down the primary tunnel cost **one ping per trial**. Powering off the entire router produced a **153-second outage** in the completed timed run.

The difference came from how the remaining router detected the failure. OSPF removed its neighbor, but a local summary still resolved the missing BGP next hop to Null0. The preferred route survived until the iBGP hold timer expired. [Read the timeline and router observations](tests/evidence/wan/T07_edge_failure_2026-12-23.md).

## Access model

| Source | Intended access |
| --- | --- |
| Corporate clients | Internal services, corporate subnets and selected application endpoints |
| Guests | DHCP, DNS and the simulated Internet test network |
| IoT devices | DHCP, DNS, time synchronization and replies to management probes |
| Voice endpoints | Infrastructure services and voice networks across sites |
| Management VLANs | SSH administration and monitoring probes |

The [policy table](design/policies/access-policy.csv) drives the inbound rules. Compare the [generated policy stages](configurations/policies/) with the [saved device configurations](configurations/devices/) to see what was deployed.

## Quick start

Run these checks from the repository root with Python 3.11 or newer on macOS or Linux. The offline workflow uses the included device snapshots and needs no GNS3 server or credentials.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r automation/requirements.txt
export PYTHONPATH=automation/src
python -m tvi_automation.auto_provision --offline --all
python design/tools/check_campus.py
python -m tvi_automation.acceptance
```

The preview compares twelve switch exports with the desired baseline. The campus check compares the address plan with saved interfaces and DHCP pools. The final command groups recorded outcomes and checks the evidence links.

For a complete offline run, use `bash automation/scripts/check.sh`. For a live lab, start with the [GNS3 setup guide](lab/README.md).

## Change workflow

The [automation package](automation/README.md) separates planning from applying a change. A live preview produces a run ID. Before writing, the tool recomputes the plan and rejects changes that differ from the reviewed run. It checks the resulting configuration before saving.

| Experiment | Recorded result |
| --- | --- |
| [Baseline deployment](tests/evidence/automation/provisioning.md) | All 12 switches reported zero changes on the second run. |
| [Backup interruption](tests/evidence/automation/backup.md) | A timeout on one switch did not stop the next backup. |
| [Address validation](tests/evidence/routing/addressing.md) | 58 SVI addresses matched the planned values. |
| [Service failover](tests/evidence/services/T15_HQ_console_2026-12-20.txt) | The HQ server pair passed all eight checks. |

## Lab limits

IPv6 forwarding failed on the virtual gateway during a distribution switch outage. Branch DHCP also failed in the final session after earlier successful leases. The two-leaf EVPN experiment and the IOSv underlay ran separately. The [validation guide](docs/validation/README.md) separates these observations from the proposed design.

## Further reading

- [Routing and design decisions](docs/architecture/decisions.md)
- [Address capacity and expansion](design/capacity/capacity-2030.md)
- [Configuration generation](configurations/README.md)
- [Operations and troubleshooting](docs/operations/README.md)
- [Credential handling](SECURITY.md)

This team project was built at Ho Chi Minh City University of Technology. The [technical report](docs/report-latex/main.pdf) credits the contributors and describes the experimental setup.
