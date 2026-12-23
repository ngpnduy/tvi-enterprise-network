# Rebuilding the lab

Use the [physical drawing](../../design/diagrams/physical-topology.drawio) for placement and the [link map](../../design/addressing/link-map.csv) for exact ports. Recreate each node using compatible images. The repository contains no complete VM snapshot.

1. Establish console access and recreate credentials locally. Use either the [saved device state](../../configurations/devices/) or the staged templates for a given lab.
2. Verify switching, inter-switch port channels and the routed campus adjacencies. Configure the HQ service hosts on VLAN 70.
3. Check provider links and BGP defaults. Bring up the encrypted tunnels and compare learned site summaries with the address plan.
4. Check DHCP relay, snooping bindings and permitted services. Test the ACLs from clients. Locally generated switch pings do not exercise inbound client ACLs.
5. Follow the [validation guide](../validation/README.md) and save new captures outside Git until reviewed.
