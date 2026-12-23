# HQ service pair

SRV01 and SRV02 serve the campus at 10.10.2.11 and 10.10.2.12. Their bundles contain Kea, BIND, time synchronization, logging and packet filtering settings.

Review the matching installer on each disposable Linux server. The first installation resets legacy Kea leases after backup. Generate the shared credentials privately on SRV01 and transfer them to SRV02 over a trusted management path. Preserve the installer’s existing local secret paths and migration markers.

Verify the network interface, zone transfer policy, DHCP HA state and active lease files before testing a server outage. See the [server failover capture](../../tests/evidence/services/T15_HQ_console_2026-12-20.txt).
