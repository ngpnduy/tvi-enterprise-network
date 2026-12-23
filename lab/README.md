# GNS3 lab

The reference environment used GNS3 2.2.61, IOSv, IOSvL2, VPCS and Linux servers. The two-leaf experiment also used vEOS. Provide your own licensed images. Import the [appliance templates](gns3/templates/) and match device names and interface numbers to the [link map](../design/addressing/link-map.csv).

## Start small

1. Start the two distribution switches, one access switch and a client at one campus. Verify VLANs and both gateways.
2. Add the local edge, its provider and the simulated Internet server. For DHCP at a branch, also start the HQ tunnel peer, HQ distribution, the server access switch and DHCP server.
3. Add the alternate path before testing a failure. Run the fabric experiment separately on memory-constrained hosts.

The [modules](modules/) are scoped experiments. Build the integrated topology from the [deployment guide](../docs/deployment/README.md). The original workstation snapshots and vendor images are excluded.

The console tools accept `TVI_GNS3_HOST` and `TVI_GNS3_PORT` for the private API. Check script-specific arguments and project names before connecting. The optional WSL utilities in [scripts](scripts/) assume a dedicated host and may change local services.
