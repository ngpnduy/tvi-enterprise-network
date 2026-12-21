# Requirement matrix — Người 1

**Trạng thái:** DRAFT. Ma trận dựng từ `task_assignment.md` (phần 2, 8). **Cột "Mục PDF" phải được đối chiếu với PDF đề** (bảng 10 bước trang 3–4, rubric trang 6–8, checklist trang 23–25) trước khi khóa. Thêm dòng nếu PDF có yêu cầu chưa có ở đây.

Trạng thái triển khai: `IMPLEMENT` = làm trong lab, cần test PASS; `DESIGN_ONLY` = chỉ tài liệu, kiểm qua review T16; `CONDITIONAL` = phụ thuộc kiểm tra image/tài nguyên.

| ID | Yêu cầu | Mục PDF | Đáp ứng trong thiết kế | Phạm vi | Owner | Test | File liên quan |
|---|---|---|---|---|---|---|---|
| R01 | Ba site HQ/Hanoi/Da Nang, kiến trúc phân lớp có dự phòng | TBD | Collapsed core: 2 DIST + 2 ACC + 2 EDGE mỗi site | IMPLEMENT | N1 | T01, T05 | design-v1 §1, link-map |
| R02 | IP plan IPv4 VLSM, không overlap, đủ capacity + tăng trưởng | TBD | VLSM tự động, +30% tăng trưởng, script kiểm tra overlap; nhu cầu 4.000/10.000 và mở rộng 2030 | IMPLEMENT | N1 | T01 | ip-plan, gen_design.py, capacity-2030.md |
| R03 | Dual-stack IPv6 | TBD | /48 mỗi site, /64 mỗi VLAN, OSPFv3, IPv6 qua tunnel | IMPLEMENT | N1, N3 | T01, T05, T06 | design-v1 §2 |
| R04 | Phân đoạn VLAN theo phòng ban (Exec/Finance, R&D, Logistics, Guest, IoT, Voice, Servers, Mgmt) | TBD | VLAN 10–99 + 999 blackhole; IoT chia zone 50/150–152 | IMPLEMENT | N2 (N1 IP) | T02 | ip-plan, vlans.yaml |
| R05 | ~10.000 thiết bị IoT không chung một broadcast domain | TBD | Pool /18 mỗi site, zone /21 ≤1.000 thiết bị | IMPLEMENT (zone đại diện) | N1, N2 | T01, T02 | design-v1 §2 |
| R06 | Dự phòng L2: STP, LACP | TBD | Rapid-PVST+, Po1 LACP DIST–DIST, dual uplink ACC | IMPLEMENT | N2 | T02 | link-map |
| R07 | Dự phòng gateway (FHRP) IPv4/IPv6 | TBD | HSRPv2 v4; HSRPv2/VRRPv3 v6 VIP fe80::1 | IMPLEMENT | N2 | T03 | design-v1 §5 |
| R08 | Định tuyến nội bộ động | TBD | OSPFv2/v3 area 0 mỗi site, passive mặc định | IMPLEMENT | N1 | T05 | design-v1 §4 |
| R09 | Kết nối WAN giữa ba site, dự phòng | TBD | Dual ISP, IPsec hub–spoke A/B, eBGP qua tunnel | IMPLEMENT | N3 | T06, T07 | link-map TUN-* |
| R10 | Internet local breakout + NAT | TBD | Default theo ISP từng site, PAT trên EDGE | IMPLEMENT | N3, N4 | T07 | design-v1 §4 |
| R11 | Data Center Spine–Leaf EVPN-VXLAN | TBD | 2 spine + 2 leaf vEOS, AS65040, VNI 10110/10120 | CONDITIONAL (chốt cuối 03/12) | N3, N1 | T11 | design-v1 §4 |
| R12 | DHCP/DNS tập trung, có dự phòng; NTP, Syslog | TBD | SRV01/02 VLAN 70 HQ, relay trên SVI DIST | IMPLEMENT | N4 | T04, T15 | ip-plan VLAN 70 |
| R13 | Chính sách truy cập Corp/Guest/IoT/Management | TBD | ACL theo access-policy.csv, v4+v6 | IMPLEMENT | N4, N2 | T08 | access-policy.csv |
| R14 | Bảo mật L2: DHCP Snooping, DAI, Port Security, SSH | TBD | Bật sau khi DHCP đạt; cổng thừa VLAN 999 shutdown | IMPLEMENT | N2 | T09 | — |
| R15 | QoS voice EF / video AF31, LLQ trên WAN | TBD | Policy trên interface/tunnel WAN | IMPLEMENT | N4 | T10 | — |
| R16 | Automation Python (Netmiko): provision, backup, log, xử lý lỗi | TBD | inventory.yaml + payload, AUTO01 tại VLAN 99 HQ | IMPLEMENT | N5 | T12, T13 | automation/ |
| R17 | Sao lưu/khôi phục cấu hình | TBD | startup-config + GNS3 export | IMPLEMENT | N5 + owners | T14 | lab/ |
| R18 | SD-WAN, MPLS | TBD | Thiết kế transport/policy; lab chỉ có BGP/IPsec | DESIGN_ONLY | N3 | T16 | docs/advanced-design.md |
| R19 | ZTNA/SASE/NGFW | TBD | Thiết kế luồng identity/enforcement | DESIGN_ONLY | N4 | T16 | docs/advanced-design.md |
| R20 | Wireless WLC/CAPWAP, SSID–VLAN, 802.1X | TBD | Thiết kế; ánh xạ SSID vào VLAN 10–50 | DESIGN_ONLY | N4, N2 | T16 | docs/advanced-design.md |
| R21 | Micro-segmentation | TBD | Segmentation theo VLAN/ACL (không theo workload) | IMPLEMENT (giới hạn) | N2, N4 | T08 | decisions D06 |
| R22 | Failover demo < 3 phút, có đo packet loss/thời gian | TBD | Đo trước/trong/sau cho FHRP, LACP, WAN | IMPLEMENT | N2, N3 | T03, T07 | tests/evidence |
| R24 | Backbone 10/40 Gbps, sẵn sàng 99,99% | TBD | Băng thông theo lớp, tính MTBF/MTTR, thời gian hội tụ đo được | DESIGN_ONLY (lab đo hội tụ) | N1 | T02, T03, N1-U01 | backbone-availability.md |
| R23 | Sơ đồ topology logic/vật lý, báo cáo tiếng Anh | TBD | drawio sinh từ link-map; report N1 điều phối | IMPLEMENT | N1 + tất cả | — | design/diagrams |

**Giới hạn phải ghi trong report:** endpoint một NIC vẫn có điểm lỗi ở access link; không dùng một lần ping để chứng minh uptime 99,99% hay băng thông 10/40 Gbps; các mục DESIGN_ONLY không tính là test PASS.
