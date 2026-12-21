# Quyết định thiết kế

Nguồn chuẩn: [task_assignment.md](../task_assignment.md), phần 2–3. Người 1 cập nhật khi có thay đổi; không có thay đổi nào mặc định được xem là đã triển khai.

| ID | Quyết định | Trạng thái |
|---|---|---|
| D01 | GNS3 VM trên host Windows 16 GB RAM do Người 4 cài/vận hành; Người 5 chạy Python/Netmiko trực tiếp trên macOS | Đã chọn; môi trường chưa kiểm tra |
| D02 | Python + Netmiko + PyYAML; inventory duy nhất ở automation/inventory.yaml | Đã chọn; chưa triển khai |
| D03 | Campus dual-stack, STP/LACP/FHRP, OSPF, WAN BGP/IPsec, NAT/ACL/QoS | Triển khai trong lab |
| D04 | EVPN-VXLAN fabric nhỏ; kiểm tra khả thi trước cuối 03/12 | Ưu tiên triển khai; nhánh giới hạn theo kế hoạch |
| D05 | SD-WAN/MPLS, ZTNA/SASE/NGFW, wireless/WLC/CAPWAP/dynamic VLAN | Thiết kế-only; không triển khai sản phẩm/controller/RF |
| D06 | Segmentation theo VLAN/ACL, không agent theo workload | Triển khai phần mạng, ghi giới hạn micro-segmentation |
| D07 | Client–server trang 5 là nội dung Assignment 1 | Ngoài phạm vi; người dùng xác nhận |
| D08 | Địa chỉ: 10.S.0.0/22 hạ tầng (Lo0, P2P /30), VLSM user 10.S.4.0–63.255, IoT pool 10.S.64.0/18 (zone /21), DC 10.10.200.0/21, dự trữ 10.S.128.0/17; IPv6 2001:db8:S:<VLAN>::/64 | DRAFT design-v1; số host giả định |
| D09 | IoT chia zone: VLAN 50 (IOT), 150 IOT_Z2, 151 IOT_Z3, 152 IOT_Z4; ≤1.000 thiết bị/zone | DRAFT; Người 5 cập nhật vlans.yaml |
| D10 | Subnet = ceil(host×1,3)+20; .1 VIP, .2 DIST01, .3 DIST02, .4–.20 static, DHCP từ .21; VLAN 70/99 chỉ static | DRAFT |
| D11 | IPv6 gateway VIP link-local fe80::1; client SLAAC, DNS qua stateless DHCPv6/RDNSS (Người 4 chốt) | Chốt 21/12/2026. Giữ VRRPv3 và HSRP IPv4, không chuyển sang standby use-bia. T03 IPv6 FAIL ở cả ba site. IOSvL2 chạy VRRPv3 nhưng MASTER không định tuyến gói tới MAC ảo, ghi nhận là giới hạn lab ([T03](../tests/evidence/lan/T03_FHRP_2026-12-15.md)) |
| D12 | Management: switch qua SVI VLAN 99; router dùng Loopback0; DC qua Management1 vào HQ-ACC02 VLAN 99; AUTO01 = VLAN 99 HQ .20 | DRAFT; Người 5 review |
| D13 | OSPF: process riêng mỗi site, area 0, passive mặc định, P2P link point-to-point; không OSPF qua tunnel/ISP | DRAFT |
| D14 | WAN: EDGE01→ISP-A, EDGE02→ISP-B; IPsec hub–spoke HQ↔HN, HQ↔DN mỗi cặp tunnel A/B; eBGP qua tunnel; iBGP EDGE01–02; chỉ trao đổi aggregate /16 & /48 theo prefix list | DRAFT; Người 3 review |
| D15 | DC: underlay OSPF riêng IPv4-only, iBGP EVPN AS65040 (spine RR), L2VNI 10110/10120, VRF TENANT1 L3VNI 50001; biên DIST–LEAF routed, giao thức chốt ở N1.4 | CONDITIONAL theo kết quả image 03/12 |
| D16 | Trunk: native VLAN 999 không nằm trong allowed list; cổng thừa VLAN 999 shutdown | DRAFT; Người 2 review |
| D18 | Ghim VLAN 99 = 10.S.1.0/25, VLAN 70 (HQ) = 10.10.2.0/25; SRV01 10.10.2.11, SRV02 10.10.2.12 — không đổi khi cập nhật số host | Chốt 03/12 cho Người 4/Người 5 |
| D17 | Nguồn dữ liệu IP/link duy nhất: design/tools/gen_design.py; không sửa tay CSV | Đã áp dụng |

## Đề xuất N1/N3 ngày 20/12/2026

| ID | Phạm vi | Trạng thái |
|---|---|---|
| D19 | Aggregate phụ thuộc Loopback0 DIST học qua OSPF. Null0 AD 254 chặn rò lưu lượng nội bộ khi mất tuyến. Loopback250 chỉ dùng ở WAN độc lập. | Thiết kế, chờ T07 |
| D20 | OSPF HQ/HN/DN 10/20/30, DC underlay 200, biên VRF 210 area 1 NSSA no-summary | Phần DC chờ T11 |
| D21 | ISP-A Gi0/4 nối INET-SRV01 eth0 theo IOSv | Đồng bộ generator và bảng cổng |
| D22 | VLAN 98 quản trị AP có tag, 10.S.3.0/24, 2001:db8:S:98::/64. Mở rộng theo capacity-plan.csv | Đề xuất, chờ nhóm duyệt |
| D23 | Backbone 10/40 Gbps, lab giữ cost mặc định. Xem backbone-availability.md | Thiết kế |
| D24 | Underlay DC trên IOSv (N1-U01/02) tách khỏi PoC EVPN hai Leaf vEOS | Chờ đo với spine |
| D25 | capacity-2030.md là phương án tính riêng của N1 với VLAN 11/21/31/41/61/98 và 10 IP dự trữ. Lab dùng 20 IP dự trữ và phương án capacity-plan.csv theo D22. Không ghép hai phương án hoặc cấp VLAN 98 hai lần. | Chưa triển khai |
| D26 | SNMPv3 chỉ đọc authPriv, NMS TVI-HQ-AUTO01 10.10.1.20/32 VLAN 99. N2 phụ trách 12 switch, N3 phụ trách 6 EDGE. Không bao gồm ISP. | Chốt thiết kế 21/12, chưa triển khai |
| D27 | Gỡ ngoại lệ ARP 10.20.8.4 / 0050.7966.6805 trên HN-ACC01/02. PC20 dùng DHCP snooping với MAC 0050.7966.6804. Giữ DAI và DHCP snooping. | Chờ N2 áp dụng và xuất thay đổi |

## Nhật ký thay đổi

| Ngày | Thay đổi và lý do | Người phụ trách | File/test bị ảnh hưởng |
|---|---|---|---|
| 30/11/2026 | Khởi tạo phạm vi và cấu trúc dự án | Nhóm | task_assignment.md |
| 02/12/2026 | Giao cài đặt/vận hành host, snapshot/export và bàn giao truy cập cho Người 4; Người 2 giữ LAN/SSH; Người 5 làm automation trên macOS | Người 4 + Người 5 | task_assignment.md, README.md, lab/, automation/README.md, tests/test-matrix.csv |
| 02/12/2026 | Phát hành design-v1 DRAFT: ip-plan, link-map, sơ đồ logic, requirement matrix, D08–D17. Số host giả định, chờ đối chiếu PDF và review Người 2–5 | Người 1 | ip-plan.csv, link-map.csv, diagrams/, requirements.md, design-v1.md; T01, T05 |
| 03/12/2026 | D18: ghim subnet SERVERS/MANAGEMENT để IP server và quản trị không đổi khi cập nhật số host | Người 1 | ip-plan.csv, design-v1.md; Người 4 (policy/NTP/Syslog), Người 5 (inventory) |
| 21/12/2026 | D23–D25: N1.4, phương án địa chỉ 2030, backbone/availability, underlay DC trên IOSv | Người 1 | capacity-2030.md, backbone-availability.md, configurations/dc-underlay-iosv; T01, T11, N1-U01/U02 |
| 16/12/2026 | D11: giữ VRRPv3 cho IPv6. Trên IOSvL2, MASTER không định tuyến gói IPv6 tới MAC ảo nên IPv6 phụ thuộc DIST02; nhóm ghi nhận giới hạn lab, không đổi sang RA ưu tiên | Người 2 + Người 5 | design/decisions.md, tests/evidence/lan/T03_FHRP_2026-12-15.md; T03 |
