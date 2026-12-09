# Thiết kế Data Center EVPN-VXLAN — Người 3 (N3.1, N3.4)

**Trạng thái:** cấu hình dự kiến cho fabric 2 spine + 2 leaf và PoC 2 node đã sinh từ design-v1; **chưa boot vEOS, chưa có evidence**. D04/D15 vẫn CONDITIONAL cho tới khi chạy F7–F8 (`N3_image_feasibility.md` §5). Underlay (OSPF, địa chỉ) và biên HQ–DC thuộc Người 1; EVPN/VXLAN thuộc Người 3.

## 1. Kiến trúc

```mermaid
flowchart TB
  S1[TVI-HQ-SPINE01<br/>RR 10.10.200.1] --- L1[TVI-HQ-LEAF01<br/>VTEP 10.10.200.33]
  S1 --- L2[TVI-HQ-LEAF02<br/>VTEP 10.10.200.34]
  S2[TVI-HQ-SPINE02<br/>RR 10.10.200.2] --- L1
  S2 --- L2
  L1 -- "DC-BND-01 Eth3 (VRF TENANT1)" --- D1[TVI-HQ-DIST01 Gi1/3]
  L2 -- "DC-BND-02 Eth3 (VRF TENANT1)" --- D2[TVI-HQ-DIST02 Gi1/3]
  L1 --- H1[TVI-HQ-DCHOST01 10.10.204.11]
  L2 --- H2[TVI-HQ-DCHOST02 10.10.204.12]
```

| Lớp | Lựa chọn | Lý do gắn với TVI |
|---|---|---|
| Underlay | OSPF process 200, chỉ IPv4, /31 point-to-point (10.10.201.0/28), MTU 9214; Lo0 router-id, Lo1 VTEP | Đề yêu cầu OSPF underlay; ECMP qua 2 spine; không tràn sang campus (D15) |
| Control plane | MP-BGP EVPN, iBGP AS65040, hai spine là route reflector | Học MAC/IP bằng BGP thay vì flood ⇒ giảm broadcast (vấn đề broadcast storm của TVI); thêm leaf cho AI/compute không phải sửa leaf cũ |
| Data plane | VXLAN UDP 4789; VLAN110→VNI 10110, VLAN120→VNI 10120 | Mở rộng L2 cho workload qua fabric L3, không kéo VLAN campus |
| Routing tenant | VRF `TENANT1`, L3VNI 50001, symmetric IRB, anycast gateway `.1`, vMAC `00:1c:73:00:dc:01` | Gateway ở leaf gần nhất; mất một leaf không mất gateway |
| Quản trị | Management1 trong VRF `MGMT`, VLAN 99 qua HQ-ACC02 (10.10.1.13–.16) | Không phụ thuộc route tenant (design-v1 §3) |
| Biên HQ | **Đề xuất N1.4:** OSPF area 1 NSSA totally-stubby. Leaf: `router ospf 210 vrf TENANT1`, chỉ redistribute 10.10.204.0/22; DIST01/02 (ABR, `nssa no-summary`) chỉ gửi default vào DC và tóm tắt tenant thành 1 route /22 | Đúng yêu cầu design-v1 §4 "chỉ trao đổi tenant /22 và default"; không cần BGP trên DIST (tránh đụng iBGP AS65010 của edge) |

Mỗi leaf có biên riêng tới một DIST ⇒ không có border đơn lẻ. Leaf đưa default học từ campus vào EVPN (type-5) để khi một link biên chết, leaf đó vẫn ra campus qua leaf kia. Prefix DC đi tới chi nhánh nằm trong aggregate 10.10.0.0/16 của HQ edge.

## 2. RD/RT

RD = `<Loopback0>:<VNI>`; RT = `65040:10110`, `65040:10120` (L2) và `65040:50001` (L3).

## 3. Thứ tự dựng

1. **PoC (N3.1):** `lab/modules/dc/poc-2node/` – LEAF01 Eth1 ↔ LEAF02 Eth1 (10.10.201.14/31, ngoài dải fabric đang dùng), iBGP EVPN trực tiếp, VLAN 110, DCHOST01/02. Đạt F8 ⇒ triển khai fabric.
2. Underlay: interface + `router ospf 200` trên 4 node; `show ip ospf neighbor`, ping Lo1↔Lo1.
3. EVPN: `router bgp 65040`; `write memory` + `reload` một lần (`service routing protocols model multi-agent`).
4. VXLAN + VLAN + VRF + SVI; DCHOST01 `ip 10.10.204.11/24 10.10.204.1`, DCHOST02 `ip 10.10.204.12/24 10.10.204.1`.
5. Biên: sau khi Người 1 chốt N1.4 và cấu hình DIST theo `N3_dist_side_snippets.cfg`.

## 4. Kiểm chứng (T11, chi tiết `tests/procedures/N3_wan_dc_tests.md`)

`show bgp evpn summary`, `show bgp evpn route-type imet`, `show bgp evpn route-type mac-ip`, `show vxlan vtep`, `show vxlan address-table`, ping DCHOST01↔02 (L2VNI), client campus HQ → DCHOST01 qua biên (đi L3VNI khi vào từ DIST02/LEAF02), mất một spine, bắt gói UDP 4789.

**Thiếu host VLAN 120** trong link-map ⇒ chưa thử được định tuyến khác VNI giữa hai host trong DC. Đã đề nghị Người 1 thêm `DC-ACC-03` (N3_handoff.md §1); trong lúc chờ, L3VNI được kiểm bằng lưu lượng campus → DCHOST01 vào từ LEAF02.

## 5. Giới hạn

- vEOS-lab không đại diện hiệu năng ASIC; không MLAG/ESI cho host (host một NIC ⇒ access link là single point of failure).
- IPv6 overlay và IPv6 biên là **STAGE2** (dòng chú thích sẵn trong cấu hình leaf); underlay chỉ IPv4 theo D15.
