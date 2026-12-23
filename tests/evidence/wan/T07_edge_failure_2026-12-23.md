# T07: complete failure of TVI-HN-EDGE01, 23/12/2026

Project `TVI-Final-Integrated`. HN-DIST01 pinged 10.10.0.1 (HQ-DIST01) from Loopback0 with a one-second timeout. The PC that drove the console stamped each reply, so one clock is used for the whole measurement. The node was switched off and on in GNS3. No configuration was changed or saved.

| Run | Result |
| --- | --- |
| Failure 1 | No reply for the remaining 142 s; the recording stopped before recovery. Traffic was back through EDGE02 when checked later. |
| Return 1 | EDGE01 switched on. 2,944 of 2,945 replies; longest gap 0.8 s. |
| Failure 2 | 153 s without a reply, then EDGE02 and tunnel B. 470 of 713 replies. |

The IOS totals are used. The totals in the JSON header also count dots in log messages, so they differ slightly; the gap is taken from the `!` replies only.

Cause of the long gap: OSPF removed EDGE01 after its 40 s dead timer, but EDGE02 kept the iBGP path to 10.10.0.0/16 (local preference 200) with next hop 10.20.0.3. That next hop still resolved through the local summary 10.20.0.0/16 to Null0, so BGP saw it as reachable. The path was removed only when the default iBGP hold time (180 s, counted from the last message) expired. Failure 1 shows this in `T07_edge_failure_hn_1_state_2026-12-23.txt`, failure 2 in `T07_edge_failure_hn_2_state_2026-12-23.txt`.
