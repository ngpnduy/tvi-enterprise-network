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
| D10 | Subnet = ceil(host×1,3)+10; .1 VIP, .2 DIST01, .3 DIST02, .4–.10 static, DHCP từ .11; VLAN 70/99 chỉ static | DRAFT |
| D11 | IPv6 gateway VIP link-local fe80::1; client SLAAC, DNS qua stateless DHCPv6/RDNSS (Người 4 chốt) | DRAFT; giữ VRRPv3. IOSvL2 chạy VRRPv3 nhưng MASTER không định tuyến gói tới MAC ảo, ghi nhận là giới hạn lab ([T03](../tests/evidence/lan/T03_FHRP_2026-12-15.md)) |
| D12 | Management: switch qua SVI VLAN 99; router dùng Loopback0; DC qua Management1 vào HQ-ACC02 VLAN 99; AUTO01 = VLAN 99 HQ .20 | DRAFT; Người 5 review |
| D13 | OSPF: process riêng mỗi site, area 0, passive mặc định, P2P link point-to-point; không OSPF qua tunnel/ISP | DRAFT |
| D14 | WAN: EDGE01→ISP-A, EDGE02→ISP-B; IPsec hub–spoke HQ↔HN, HQ↔DN mỗi cặp tunnel A/B; eBGP qua tunnel; iBGP EDGE01–02; chỉ trao đổi aggregate /16 & /48 theo prefix list | DRAFT; Người 3 review |
| D15 | DC: underlay OSPF riêng IPv4-only, iBGP EVPN AS65040 (spine RR), L2VNI 10110/10120, VRF TENANT1 L3VNI 50001; biên DIST–LEAF routed, giao thức chốt ở N1.4 | CONDITIONAL theo kết quả image 03/12 |
| D16 | Trunk: native VLAN 999 không nằm trong allowed list; cổng thừa VLAN 999 shutdown | DRAFT; Người 2 review |
| D18 | Ghim VLAN 99 = 10.S.1.0/25, VLAN 70 (HQ) = 10.10.2.0/25; SRV01 10.10.2.11, SRV02 10.10.2.12 — không đổi khi cập nhật số host | Chốt 03/12 cho Người 4/Người 5 |
| D17 | Nguồn dữ liệu IP/link duy nhất: design/tools/gen_design.py; không sửa tay CSV | Đã áp dụng |
| D19 | Aggregate /16, /48 có điều kiện theo Loopback0 của DIST; Null0 AD 254 cho 10/8 và /48 site khác trên edge (đề xuất N3_handoff §1) | Chấp nhận 21/12 (Người 1) |
| D20 | OSPF PID 10/20/30 theo site, 200 underlay DC, 210 VRF biên; biên HQ–DC là OSPF area 1 NSSA, DIST làm ABR `no-summary` và tóm tắt tenant thành 10.10.204.0/22 | Chấp nhận 21/12; cú pháp trên IOSvL2 kiểm bằng N1-U02 |
| D21 | IOSv dùng Gi0/4 cho cổng thứ 5 của ISP-A (link-map ghi Gi1/0) | Chấp nhận; sửa gen_design.py sau khi nộp để không đổi file đang dùng |
| D22 | Nhu cầu theo đề (4.000 người dùng, 10.000 IoT, 10.000 người dùng 2030): giữ nguyên subnet đang chạy, mở rộng 2030 bằng VLAN 11/21/31/41/61/98 trong 10.S.128.0/17. Chi tiết `capacity-2030.md` | Chốt 21/12; chia theo site là giả định |
| D23 | Thiết kế thật: backbone 10/40 Gbps, `auto-cost reference-bandwidth 100000`. Lab giữ cost mặc định vì mọi cổng là Gigabit. Chi tiết `backbone-availability.md` | Thiết kế-only |
| D24 | Underlay DC kiểm trên IOSv (`configurations/dc-underlay-iosv`) vì vEOS thiếu RAM; EVPN/VXLAN vẫn chờ vEOS | Chốt 21/12 |

## Nhật ký thay đổi

| Ngày | Thay đổi và lý do | Người phụ trách | File/test bị ảnh hưởng |
|---|---|---|---|
| 30/11/2026 | Khởi tạo phạm vi và cấu trúc dự án | Nhóm | task_assignment.md |
| 02/12/2026 | Giao cài đặt/vận hành host, snapshot/export và bàn giao truy cập cho Người 4; Người 2 giữ LAN/SSH; Người 5 làm automation trên macOS | Người 4 + Người 5 | task_assignment.md, README.md, lab/, automation/README.md, tests/test-matrix.csv |
| 02/12/2026 | Phát hành design-v1 DRAFT: ip-plan, link-map, sơ đồ logic, requirement matrix, D08–D17. Số host giả định, chờ đối chiếu PDF và review Người 2–5 | Người 1 | ip-plan.csv, link-map.csv, diagrams/, requirements.md, design-v1.md; T01, T05 |
| 03/12/2026 | D18: ghim subnet SERVERS/MANAGEMENT để IP server và quản trị không đổi khi cập nhật số host | Người 1 | ip-plan.csv, design-v1.md; Người 4 (policy/NTP/Syslog), Người 5 (inventory) |
| 21/12/2026 | D19–D24: chốt N1.4, phương án địa chỉ 2030, backbone/availability, underlay DC trên IOSv | Người 1 | capacity-2030.md, backbone-availability.md, configurations/dc-underlay-iosv; T01, T11, N1-U01/U02 |
| 16/12/2026 | D11: giữ VRRPv3 cho IPv6. Trên IOSvL2, MASTER không định tuyến gói IPv6 tới MAC ảo nên IPv6 phụ thuộc DIST02; nhóm ghi nhận giới hạn lab, không đổi sang RA ưu tiên | Người 2 + Người 5 | design/decisions.md, tests/evidence/lan/T03_FHRP_2026-12-15.md; T03 |
