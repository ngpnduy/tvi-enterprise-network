# Campus capacity

Each subnet reserves its first 20 usable addresses for infrastructure. The model assumes one phone per user, guest demand at 25% of users and 30% spare capacity for users, voice and guests. IoT uses dedicated pools.

## Current allocations

| Site | Users | With reserve | Corporate capacity | Phones required | Voice capacity | Guest demand | Guest capacity | IoT | IoT capacity |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| HQ | 1,700 | 2,210 | 1,726 | 2,210 | 2,026 | 553 | 1,002 | 2,000 | 4,052 |
| HN | 1,100 | 1,430 | 1,086 | 1,430 | 1,002 | 358 | 490 | 4,000 | 8,104 |
| DN | 1,200 | 1,560 | 1,342 | 1,560 | 1,002 | 390 | 490 | 4,000 | 8,104 |
| **Total** | **4,000** | **5,200** | **4,154** | **5,200** | **4,030** | **1,301** | **1,982** | **10,000** | **20,260** |

### Capacity gaps

- HQ: users current load (1,700/1,726) below the 30% reserve
- HQ: phones current load (1,700/2,026) below the 30% reserve
- HN: users need 1,100, current capacity 1,086 — **shortfall**
- HN: phones need 1,100, current capacity 1,002 — **shortfall**
- DN: users current load (1,200/1,342) below the 30% reserve
- DN: phones need 1,200, current capacity 1,002 — **shortfall**

## 2030 expansion

Allocate new VLANs from each site's reserved upper /17. Existing WAN summaries remain valid.

| VLAN | Purpose | HQ | Hanoi | Da Nang | Usable per site |
|---:|---|---|---|---|---:|
| 11 | EXEC_FINANCE_2 | 10.10.128.0/21 | 10.20.128.0/21 | 10.30.128.0/21 | 2,026 |
| 21 | RND_ENGINEERING_2 | 10.10.136.0/21 | 10.20.136.0/21 | 10.30.136.0/21 | 2,026 |
| 31 | LOGISTICS_OPS_2 | 10.10.144.0/21 | 10.20.144.0/21 | 10.30.144.0/21 | 2,026 |
| 61 | VOICE_2 | 10.10.160.0/20 | 10.20.160.0/20 | 10.30.160.0/20 | 4,074 |
| 41 | GUEST_2 | 10.10.152.0/21 | 10.20.152.0/21 | 10.30.152.0/21 | 2,026 |
| 98 | AP_MGMT | 10.10.176.0/24 | 10.20.176.0/24 | 10.30.176.0/24 | 234 |

| Site | Users | With reserve | Corporate capacity | Phones required | Voice capacity | IoT | IoT pool | Free blocks |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| HQ | 4,250 | 5,525 | 7,804 | 5,525 | 6,100 | 4,000 | 16,208 | 10.10.177.0/24, 10.10.178.0/23, 10.10.180.0/22 |
| HN | 2,750 | 3,575 | 7,164 | 3,575 | 5,076 | 8,000 | 16,208 | 10.20.177.0/24, 10.20.178.0/23, 10.20.180.0/22 |
| DN | 3,000 | 3,900 | 7,420 | 3,900 | 5,076 | 8,000 | 16,208 | 10.30.177.0/24, 10.30.178.0/23, 10.30.180.0/22 |

Projected capacity meets the modeled totals: True.
Before activating an expansion VLAN, update the generator, trunks, gateways, DHCP pools and policy rules.

## Address checks

Checked 58 SVI addresses against six distribution exports.
No subnet or interface conflicts detected.
