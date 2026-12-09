# Bàn giao của Người 3 cho các thành viên khác

Người 3 không tự sửa file chuẩn của người khác (`design/*`, `automation/inventory.yaml`, cấu hình DIST/ACC, NAT/ACL/QoS). Dưới đây là những gì cần người sở hữu làm hoặc duyệt.

## 1. Người 1 — trả lời checklist review design-v1 §6 (phần Người 3)

| Mục checklist | Kết quả review của Người 3 | Cần Người 1 làm |
|---|---|---|
| Địa chỉ ISP/tunnel | Dùng nguyên design-v1, không đổi | — |
| Port EDGE/ISP | EDGE Gi0/0–0/3 đúng. **ISP-A `Gi1/0` sai với IOSv**: router IOSv đặt tên mọi cổng là `GigabitEthernet0/N`, cổng thứ 5 là `Gi0/4` (`Gi1/0` chỉ có trên IOSvL2) | Sửa `ISP-02` port_a và dòng ip-plan ISP-A thành `Gi0/4` trong `gen_design.py`, chạy lại. Generator của Người 3 tạm ánh xạ Gi1/0→Gi0/4 và in CẢNH BÁO tới khi sửa |
| DC addressing / port vEOS | Đúng; Ethernet1–2 fabric, Ethernet3 biên, Ethernet4 host | Đề nghị thêm `DC-ACC-03`: TVI-HQ-LEAF02 Ethernet5 ↔ TVI-HQ-DCHOST03 eth0, VLAN 120, 10.10.205.11/24 – để thử định tuyến khác VNI trong DC (T11) |
| MTU tunnel | IPv4 1400 / MSS 1360, IPv6 1380 / MSS 1340 | Ghi vào design-v1 nếu muốn |

**Chốt N1.4 (đề xuất):**
- Cơ chế chống blackhole aggregate: **conditional aggregate** – edge chỉ redistribute Loopback0 của DIST01/02 vào BGP; aggregate /16, /48 chỉ tồn tại khi còn thấy DIST (chi tiết `N3_wan_design.md` §3).
- BGP→OSPF: đúng bảng design-v1 §4 – chỉ aggregate site khác, E2 metric 10 (EDGE01) / 20 (EDGE02), một chiều; default có điều kiện.
- OSPF process ID theo site: **10 (HQ), 20 (HN), 30 (DN)**; DC underlay 200; OSPF VRF biên DC 210. DIST phải dùng cùng số với edge của site (số process chỉ cục bộ nhưng nên thống nhất cho dễ đọc).
- Biên HQ–DC: **OSPF area 1 NSSA totally-stubby** trên DIST01/02 (`area 0.0.0.1 nssa no-summary`, `summary-address 10.10.204.0 255.255.252.0`). Snippet phía DIST: `N3_dist_side_snippets.cfg`.

**Quyết định đề xuất ghi vào `design/decisions.md`** (nếu Người 1 đồng ý):
- D19: Conditional aggregate theo Loopback0 DIST; fail-closed Null0 AD 254 cho 10.0.0.0/8 và /48 site khác trên edge.
- D20: OSPF PID 10/20/30 theo site, 200 cho DC underlay; biên DC = OSPF area 1 NSSA totally-stubby.
- D21: IOSv dùng Gi0/4 cho cổng thứ 5 của ISP-A.

## 2. Người 2 — cấu hình DIST

Gi1/1, Gi1/2 (tới edge) và Gi1/3 (HQ, tới leaf) đang `shutdown` trong `configurations/*/TVI-*-DIST0*_startup.cfg`. Khi Người 1 chốt OSPF, bật theo `docs/wan-dc/N3_dist_side_snippets.cfg` (routed port, IP đúng ip-plan, OSPF point-to-point). Gợi ý: track uplink EDGE trong HSRP (design-v1 §5) nên track route default thay vì một interface, vì một DIST có hai đường lên hai edge.

## 3. Người 4 — NAT, ACL, QoS, host

| Mục | Thông tin |
|---|---|
| NAT outside / QoS output | `GigabitEthernet0/0` trên cả 6 edge |
| NAT inside | Gi0/1, Gi0/2 (tới DIST) và Gi0/3 (L3-06) |
| NAT ACL | **Phải loại trừ** đích 10.0.0.0/8 (lưu lượng giữa site đi tunnel, không NAT) |
| IP PAT | EDGE01: 192.0.2.2/.6/.10; EDGE02: 198.51.100.2/.6/.10 (HQ/HN/DN) |
| ACL inbound Gi0/0 phải cho phép | UDP 500, UDP 4500, ESP (IP 50) từ IP WAN edge đầu xa; TCP 179 + ICMP từ ISP next-hop; ICMPv6 ND; phản hồi NAT |
| QoS | DSCP gói gốc được chép ra header ngoài khi đóng GRE/IPsec ⇒ policy trên Gi0/0 match được EF/AF31. `qos pre-classify` trên Tunnel chỉ cần nếu match theo ACL/port của gói trong. Cần shaper để có nghẽn kiểm soát; F6 cho biết IOSv nhận policy ở đâu |
| Internet giả lập | TVI-INET-SRV01 203.0.113.20 / 2001:db8:a:100::20; lệnh dựng trong `lab/modules/wan/TVI-INET-SRV01_setup.sh` |
| Lab | WAN ≈ 4–6 GB, DC ≈ 8 GB (PoC ≈ 4 GB); IOSv adapters = 6; vEOS cần Aboot + disk IDE (`N3_image_feasibility.md`). Ghi kết quả EVPN vào `lab/environment.md` |

## 4. Người 5 — inventory và test

- Inventory theo design-v1 §3: edge qua Loopback0 (10.S.0.3/.4, `cisco_ios`, role `wan_edge`); spine/leaf qua Management1 10.10.1.13–.16 (`arista_eos`, role `dc_spine`/`dc_leaf`). ISP không đưa vào.
- Edge chi nhánh chỉ SSH được từ AUTO01 sau khi overlay thông (T06 PASS).
- Role `wan_edge`, `dc_*` không nhận VLAN campus; EOS cần adapter/lệnh riêng (`write memory`, không có `vlan`/`name` kiểu IOS trên spine).
- Test matrix: Người 3 đã điền prerequisites/procedure/evidence cho T06, T07, T11, T16 (trạng thái vẫn NOT_RUN).
