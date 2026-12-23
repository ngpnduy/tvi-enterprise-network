# Staged network policies

Files are grouped by site and hostname. An edge policy contains NAT, WAN filters and QoS together because they share interface state. A distribution policy includes the relay, client filters and management controls.

1. Back up the running configuration. Keep console access available.
2. Review the preparation file against existing ACLs. Replacing a named list can affect an existing attachment.
3. Apply one interface block at a time. Verify gateway roles, routing neighbors and permitted traffic before continuing.
4. Apply VTY restrictions only after confirming the management source. Test a fresh SSH login before saving.

Rollback files remove the staged settings. They may also clear active translations. Compare them with the original snapshot before use.
