# Milestone 2: Independent dual-stack OSPF sample

- Planned owner: Person 1
- Operator: Person 5 assisting Person 1
- Planned milestone: 2026-12-03
- Actual execution date: 2026-12-10
- Project: M4-OSPF-ready
- Overall status: PASS (independent two-router sample only)
- Host preparation: Person 4; IOSv 15.9(3)M6, Gi0/0-to-Gi0/0 link.
- Configuration and procedure: `lab/modules/ospf/README.md`
- Evidence provenance: user-operated console sessions and user-provided chat output; not a live test by the assistant.

| Check | Observed result | Status |
|---|---|---|
| Image and topology | Both show version outputs identify IOSv 15.9(3)M6; host handoff and user-shared topology show the Gi0/0 link | PASS |
| IPv4/IPv6 addressing | Both interface summaries match the sample; Gi0/0 and Loopback0 up/up | PASS |
| OSPFv2 adjacency | R1 sees 10.10.0.2 FULL; R2 sees 10.10.0.1 FULL | PASS |
| OSPFv3 adjacency | Both routers see the remote router ID FULL after passive exception repair | PASS |
| IPv4 route learning | Remote loopback /32 learned as O, metric [110/2], through the peer transit address | PASS |
| IPv6 route learning | Remote loopback /128 learned as O, metric [110/1], through the peer link-local address | PASS |
| Loopback reachability | IPv4 and IPv6: 10/10 in both directions, sourced from Loopback0 | PASS |
| Passive interfaces | Both protocols on both routers: passive-interface default, Gi0/0 exception | PASS |
| Configuration saved | Both copy running-config startup-config operations returned [OK] | PASS |

## Evidence

- `raw/OSPF-R1_session.txt`: initial device/address output plus final IPv4 neighbors, dual-stack routes, both process configurations, IPv4 ping and save confirmation.
- `raw/OSPF-R2_session.txt`: corresponding R2 output.
- `raw/2026-12-10_OSPFv3_recovery_excerpts.txt`: selected user-provided excerpts of the failure, repair, OSPFv3 FULL neighbors and IPv6 pings.
- `../host/ospf-host-readiness-2026-12-10.json`: earlier host boot/read-only console evidence.
- Topology screenshot was reviewed in chat; an image copy has not yet been added to this evidence directory.

The final output was appended to existing session files without replacing the
initial captures. Device clock text is preserved as received; its synchronization
has not been independently verified.

## Observed issue and correction

R1 initially reported `No Hellos (Passive interface)` on Gi0/0. Applying
`no passive-interface GigabitEthernet0/0` under `ipv6 router ospf 10` restored
adjacency. Both routers now show the exception. The reason the original exception
was absent is not established. Prepared configs apply the OSPFv3 exception after
interface attachment; no fresh deployment test of that ordering is claimed.

R2 also pinged its own IPv6 loopback once. That output is retained but is not
counted as cross-router reachability evidence. The subsequent ping to R1 passed.

The actual IOS output uses `O` for IPv6 OSPF intra-area and `OI` for inter-area;
the earlier guide's intra-area label was corrected to match this image.

## Handoff and limits

The planned 03 December independent OSPF sample is complete as of 10 December.
No default route is required in this isolated lab. Save acknowledgments establish
that the save commands succeeded, not that reload/recovery was tested.
This does not complete multi-site T05, campus integration, WAN redistribution,
or failover/reload acceptance. The global test-matrix status is unchanged.
