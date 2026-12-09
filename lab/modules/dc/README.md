# Module DC EVPN-VXLAN — Người 3 (N3.1 PoC, N3.4 fabric)

## Bước 1 — PoC 2 node (chốt quyết định EVPN, F7–F8)

| Node | Template | RAM | Cấu hình |
|---|---|---|---|
| TVI-HQ-LEAF01, TVI-HQ-LEAF02 | vEOS-lab (Aboot CD-ROM + disk IDE, NIC e1000) | 2048 MB, 2 vCPU | `poc-2node/*_poc.cfg` |
| TVI-HQ-DCHOST01, DCHOST02 | VPCS | — | `ip 10.10.204.11/24 10.10.204.1`, `ip 10.10.204.12/24 10.10.204.1` |

Dây: LEAF01 Ethernet1 ↔ LEAF02 Ethernet1 (chỉ trong PoC); DCHOST01 ↔ LEAF01 Ethernet4; DCHOST02 ↔ LEAF02 Ethernet4.

Lần boot đầu: đăng nhập `admin`, `zerotouch cancel` (máy tự reload). Sau đó `configure`, dán cấu hình, `end`, `write memory`, `reload` (một lần, cho `service routing protocols model multi-agent`). Management1 cần nối VLAN 99 mới SSH được; PoC có thể làm hoàn toàn qua console.

## Bước 2 — Fabric 2 spine + 2 leaf (theo link-map)

| A | Port | B | Port | Link |
|---|---|---|---|---|
| SPINE01 | Ethernet1 | LEAF01 | Ethernet1 | DC-FAB-01 |
| SPINE01 | Ethernet2 | LEAF02 | Ethernet1 | DC-FAB-02 |
| SPINE02 | Ethernet1 | LEAF01 | Ethernet2 | DC-FAB-03 |
| SPINE02 | Ethernet2 | LEAF02 | Ethernet2 | DC-FAB-04 |
| LEAF01 / LEAF02 | Ethernet4 | DCHOST01 / DCHOST02 | eth0 | DC-ACC-01/02 |
| LEAF01 / LEAF02 | Ethernet3 | HQ-DIST01 / HQ-DIST02 | Gi1/3 | DC-BND-01/02 (chỉ khi tích hợp) |
| SPINE01…LEAF02 | Management1 | HQ-ACC02 | Gi2/0–2/3 | VLAN 99 (khi tích hợp) |

Cấu hình: `configurations/dc/*_intended.cfg`. Khi chạy riêng, Ethernet3 và Management1 để trống: OSPF VRF không có neighbor là bình thường; T11 bước 1–6 vẫn chạy được.

Không bật cùng campus đầy đủ trên host 16 GB: tắt module campus trước khi bật 4 vEOS.
