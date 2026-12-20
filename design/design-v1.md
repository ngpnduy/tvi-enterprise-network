# design-v1 — Chuẩn thiết kế dùng chung (Người 1)

**Trạng thái:** DRAFT chờ review, chưa phải APPROVED. **Ngày:** 02/12/2026.
**Giới hạn:** số host mỗi VLAN là **giả định** (dòng `DRAFT_ASSUMED_HOSTS` trong `ip-plan.csv`), xem [kiểm tra quy mô](../tests/evidence/routing/T01_campus.md) và [phần mở rộng](capacity-plan.csv). Khi có số liệu thật, Người 1 sửa `design/tools/gen_design.py` rồi chạy lại. Subnet có thể đổi kích thước nhưng quy tắc trong tài liệu này giữ nguyên.

Nguồn dữ liệu duy nhất là `design/tools/gen_design.py`, dùng để sinh `ip-plan.csv` và `link-map.csv`. Sơ đồ `diagrams/logical-topology.drawio` được sinh từ `link-map.csv` bằng `gen_diagram.py`. **Không sửa tay CSV**, vì script còn kiểm tra overlap, trùng IP và trùng port.

```bash
python3 design/tools/gen_design.py && python3 design/tools/gen_diagram.py
python3 design/tools/gen_physical.py
python3 design/tools/check_campus.py
```

## 1. Topology logic

| Khối | Thiết bị | Image dự kiến |
|---|---|---|
| Mỗi site (HQ, HN, DN) | `TVI-<S>-DIST01/02` (collapsed core L3), `ACC01/02`, `EDGE01/02` | IOSvL2 cho DIST/ACC, IOSv cho EDGE |
| HQ services | `TVI-HQ-SRV01/02` (Linux, VLAN 70), `TVI-HQ-AUTO01` (host Python, VLAN 99) | Linux |
| HQ Data Center | `TVI-HQ-SPINE01/02`, `TVI-HQ-LEAF01/02`, `TVI-HQ-DCHOST01/02` | vEOS-lab |
| Transport | `TVI-ISPA-R01` (AS65100), `TVI-ISPB-R01` (AS65200), `TVI-INET-SRV01` (Internet giả lập) | IOSv (ISP-A cần ≥5 adapter) |

- **Mã site:** `HQ`, `HN`, `DN`.
- **Endpoint đại diện:** `TVI-<S>-PC10/PC20/PC40` nối ACC01, `PC30/IOT50/PHONE60` nối ACC02.
- **Port chuẩn:**
  - DIST: Gi0/0–0/1 = Po1 tới DIST còn lại; Gi0/2 = routed DIST–DIST; Gi0/3 → ACC01; Gi1/0 → ACC02; Gi1/1 → EDGE01; Gi1/2 → EDGE02; Gi1/3 (HQ) → LEAF.
  - EDGE: Gi0/0 → ISP; Gi0/1 → DIST01; Gi0/2 → DIST02; Gi0/3 → EDGE còn lại.
  - ACC: Gi0/0 → DIST01; Gi0/1 → DIST02; Gi1/x là cổng endpoint; Gi2/x dành cho quản trị theo link-map, các cổng bỏ trống thuộc VLAN 999 và shutdown.
- **Không cắm thêm link ngoài `link-map.csv`.** Cần thêm link thì báo Người 1 để thêm vào script.

## 2. Quy tắc địa chỉ

| Vùng | IPv4 | IPv6 |
|---|---|---|
| MANAGEMENT VLAN 99 (ghim) | `10.S.1.0/25` | `2001:db8:S:99::/64` |
| SERVERS VLAN 70 (ghim, chỉ HQ) | `10.10.2.0/25` | `2001:db8:10:70::/64` |
| Loopback0 (router-id, mgmt EDGE) | `10.S.0.0/27`: DIST01 .1, DIST02 .2, EDGE01 .3, EDGE02 .4 | `2001:db8:S:ffff::N/128` |
| Link L3 nội bộ site | `10.S.0.32/27`, chia /30 (L3-01…06) | `2001:db8:S:f00N::/64`, đầu A ::1, đầu B ::2 |
| VLAN user/voice | VLSM trong `10.S.4.0`–`10.S.63.255`, cấp khối lớn trước | `2001:db8:S:<VLAN>::/64`, ví dụ VLAN 150 → `2001:db8:20:150::/64` |
| IoT | Pool riêng `10.S.64.0/18`, mỗi zone một /21 (≤1.000 thiết bị/broadcast domain) | như trên |
| Data Center (chỉ HQ) | `10.10.200.0/21`: Lo0 `.200.0/27`, VTEP Lo1 `.200.32/27`, fabric /31 `.201.0/28`, boundary `.201.16/30` & `.201.20/30`, tenant `.204.0/22` | `2001:db8:10:d0ff::/64` (lo), `d001/d002` (boundary), `d110/d120` (tenant); underlay chỉ IPv4 |
| Dự trữ | `10.S.128.0/17` (loại trừ `10.10.200.0/21` tại HQ) cho tăng trưởng/site mới | — |
| Tunnel overlay | `10.255.1.0/30`, `.4`, `.8`, `.12` | `2001:db8:ff:1..4::/64` |
| Edge–ISP | ISP-A `192.0.2.0/30·4·8`, ISP-B `198.51.100.0/30·4·8`; ISP luôn là .1, edge .2 | `2001:db8:a:N::/64`, `2001:db8:b:N::/64` |
| Inter-ISP / Internet giả lập | `203.0.113.0/30` / `203.0.113.16/28` (server .20) | `2001:db8:a:ff::/64` / `2001:db8:a:100::/64` |

S = 10 (HQ), 20 (HN), 30 (DN).

**Trong mỗi subnet VLAN** (`.N` nghĩa là địa chỉ mạng + N; ví dụ VLAN 70 HQ `10.10.2.0/25` thì VIP là `.1`, SRV01 là `.11`):
- `.1` là VIP HSRP, `.2` là DIST01, `.3` là DIST02. Các địa chỉ `.4–.20` để dành cho static.
- DHCP cấp từ `.21` tới usable cuối. VLAN 70 (SERVERS) và 99 (MANAGEMENT) chỉ dùng static, không có DHCP.
- **Static trong VLAN 99:** ACC01 .11, ACC02 .12; tại HQ thêm SPINE01–LEAF02 .13–.16 (Management1) và AUTO01 .20.
- **Static trong VLAN 70 (HQ):** SRV01 .11, SRV02 .12.
- **IPv6:** gateway là VIP link-local `fe80::1` (HSRPv2/VRRPv3). DIST01 dùng `::2`, DIST02 dùng `::3`. Client dùng SLAAC; DNS qua stateless DHCPv6/RDNSS do Người 4 chốt.
- **Cỡ subnet:** lấy `ceil(host × 1,3) + 20` (30% tăng trưởng cộng 20 địa chỉ hạ tầng), làm tròn lên lũy thừa 2.

**Ánh xạ IoT:** VLAN 50 = `IOT` (zone 1), các zone tiếp theo là VLAN 150 = `IOT_Z2`, 151 = `IOT_Z3`, 152 = `IOT_Z4`. Phân bổ theo giả định: HQ 2 zone, HN 4 zone, DN 4 zone, tổng 10.000 thiết bị. VLAN 153 dự kiến bổ sung cho từng site khi mở rộng.

## 3. Quản trị (management)

- **Switch:** quản trị qua SVI VLAN 99.
- **EDGE và DIST:** inventory dùng **Loopback0** (có route qua OSPF), không dùng VIP.
- **DC:** quản trị qua Management1, nối vào HQ-ACC02 Gi2/0–2/3 thuộc VLAN 99 (OOB), nên không phụ thuộc route trong VRF tenant.
- **ISP:** không nằm trong inventory automation.
- **Chi nhánh:** AUTO01 (HQ) chỉ quản trị được thiết bị chi nhánh sau khi overlay WAN thông (mốc 4). Trước thời điểm đó, test automation tại HQ.

## 4. Routing

**OSPF (Người 1):**
- Mỗi site chạy một process riêng với area 0, router-id = Loopback0.
- Tham gia OSPF: DIST01/02, EDGE01/02.
- `passive-interface default`. Chỉ các link L3-01…06 active, kiểu `point-to-point`. SVI được quảng bá nhưng ở trạng thái passive.
- OSPFv3 dùng cùng thiết kế cho IPv6.
- **Không chạy OSPF qua tunnel hoặc link ISP.**

**BGP/WAN (Người 3, thống nhất với Người 1):**
- EDGE01 ↔ ISP-A và EDGE02 ↔ ISP-B qua eBGP.
- IPsec overlay: HQ↔HN và HQ↔DN, mỗi cặp có tunnel A (primary) và tunnel B (backup). Chạy eBGP qua tunnel giữa AS site.
- EDGE01–EDGE02 chạy iBGP qua Loopback0.
- Mô hình hub–spoke: HN↔DN đi qua HQ.

**Prefix list (bản nháp để Người 1 và Người 3 chốt trong N1.4):**

| Prefix list | Nội dung | Dùng ở đâu |
|---|---|---|
| `PL-TVI-ALL-V4` | 10.10.0.0/16, 10.20.0.0/16, 10.30.0.0/16 (chính xác /16) | Lọc nhận/gửi trên tunnel |
| `PL-TVI-ALL-V6` | 2001:db8:10::/48, 2001:db8:20::/48, 2001:db8:30::/48 | Lọc nhận/gửi trên tunnel |
| `PL-SITE-OWN-V4/V6` | Aggregate của chính site | Outbound qua tunnel |
| BGP → OSPF | Chỉ aggregate site khác theo `PL-TVI-ALL` | Redistribute có route-map, một chiều; không đẩy bảng ISP vào OSPF |
| Internet | EDGE `default-information originate` có điều kiện (chỉ khi route từ ISP còn sống) | Local breakout; NAT do Người 4 |

- Giữa các site chỉ trao đổi aggregate /16 và /48 (đã bao gồm server, management, loopback). Không quảng bá riêng lẻ subnet con, 10.255/16 hay link ISP.
- Chỉ quảng bá aggregate /16 khi site còn ít nhất một đường nội bộ tới DIST, tránh blackhole. Người 3 chọn cơ chế (conditional advertisement hoặc static Null0 + tracking) và ghi lại.

**DC (Người 1 underlay, Người 3 EVPN):**
- **Underlay:** OSPF process riêng (IPv4) chỉ trong fabric, không tràn sang campus.
- **Overlay:** iBGP EVPN AS65040, hai spine làm route reflector. VTEP là Lo1. L2VNI 10110/10120, VRF `TENANT1` với L3VNI 50001, anycast gateway `.1`.
- **Biên HQ–DC:** link routed DIST01–LEAF01 và DIST02–LEAF02, phía leaf nằm trong VRF TENANT1. Chỉ trao đổi tenant `10.10.204.0/22` và default/aggregate campus, giao thức (OSPF area riêng hoặc eBGP 65010–65040) chốt trong N1.4.

## 5. L2 / FHRP (mặc định theo kế hoạch, Người 2 cấu hình)

- Rapid-PVST+. DIST01 là root primary cho mọi VLAN và HSRP active; DIST02 là root secondary và standby.
- HSRP version 2, group = VLAN ID, priority 110/100, `preempt delay minimum 60`, tracking uplink EDGE.
- **Trunk:** native VLAN 999 và không nằm trong danh sách allowed. Chỉ cho phép đúng các VLAN của site như trong `link-map.csv`.
- Po1 giữa DIST01–DIST02 dùng LACP 2 member. Mỗi ACC có hai uplink riêng tới hai DIST (không ghép port-channel qua hai switch).

## 6. Checklist review — trả lời trước khi khóa design-v1

- [ ] **Người 2:** VLAN/gateway/port map, số cổng IOSvL2 đủ dùng, HSRPv2 group = VLAN ID, IPv6 FHRP chạy được trên image.
- [ ] **Người 3:** địa chỉ ISP/tunnel, port EDGE/ISP (ISP-A cần ≥5 adapter), DC addressing/port vEOS, MTU tunnel.
- [ ] **Người 4:** IP SRV01/02, VLAN 70/99 static, phạm vi DHCP (`.11` → cuối), relay = SVI DIST, cách cấp DNS IPv6.
- [ ] **Người 5:** IP quản trị cho inventory (Loopback0 router, VLAN 99 switch, Management1 DC), VLAN IoT 150–152.
- [ ] **Cả nhóm:** gửi số host thật từ PDF cho Người 1 để thay dữ liệu giả định.
