# Người 3 — Image, tài nguyên và kiểm tra khả năng WAN/DC (đầu ra Mốc 1, N3.1)

**Trạng thái:** kế hoạch kiểm tra và cấu hình đã sẵn sàng; **chưa chạy trên host của Người 4**. Mọi kết quả trong bảng §3 đang `NOT_RUN`. Không đổi sang PASS khi chưa có output CLI lưu trong `tests/evidence/`.

Quyết định EVPN theo `task_assignment.md` phần 2 lẽ ra chốt trước cuối 03/12; `lab/environment.md` vẫn ghi `PENDING_TECHNICAL_CHECK`. F7 và F8 đạt ngày 20/12/2026. Theo §5, chuyển sang chuẩn bị fabric khi đủ RAM (D04/D15 đang CONDITIONAL vì điểm này).

## 1. Danh sách image/phiên bản đề xuất

| Vai trò | Image | Phiên bản đề xuất | RAM / vCPU mỗi node | Số node | Ghi chú |
|---|---|---|---|---|---|
| WAN edge (6) + ISP mô phỏng (2) | Cisco IOSv `vios-adventerprisek9-m` | **15.9(3)M** (ưu tiên); 15.2(4)M3 theo đề vẫn dùng được nếu chỉnh cú pháp ở R3 | 512 MB tối thiểu (đề trang 20), nên đặt 768 MB / 1 vCPU | 8 | GNS3: tăng adapters lên **6** (ISP-A cần Gi0/0–Gi0/4; IOSv đặt tên cổng thứ 5 là Gi0/4, không phải Gi1/0) |
| DC spine (2) + leaf (2) | Arista **vEOS-lab** + `Aboot-veos-serial-8.0.x.iso` | EOS **4.23 trở lên** (để có cú pháp `peer group`, `vrf instance`); ưu tiên bản 4.2x/4.3x nhóm tải được | 2048 MB / 2 vCPU (mặc định appliance) | 4 (PoC: 2) | Disk IDE, Aboot gắn như CD-ROM, NIC e1000 |
| Host thử DC + client WAN | GNS3 VPCS | có sẵn | ~0 | 3–5 | Ping/trace; không cần image |
| TVI-INET-SRV01 (Internet giả lập) | Alpine/Ubuntu Docker | — | 128–256 MB | 1 | Gắn ISP-A Gi0/4, 203.0.113.20/28 (`lab/modules/wan/TVI-INET-SRV01_setup.sh`) |
| Dự phòng DC #1 | Arista **cEOS-lab** (Docker) | cùng dòng EOS | ~1–1.5 GB | 2–4 | Cùng cú pháp EOS → giữ được cấu hình `configurations/dc/` (đổi tên interface `Ethernet1` giữ nguyên) |
| Dự phòng DC #2 | FRRouting + Linux VXLAN (Docker) | FRR 8.x/9.x | ~128–256 MB | 2–4 | Phải viết lại cấu hình theo cú pháp FRR; chỉ dùng nếu cả vEOS lẫn cEOS hỏng |

Nguồn image: tài khoản Cisco/CML hợp lệ của nhóm (IOSv) và tài khoản Arista miễn phí (vEOS-lab/cEOS-lab). Người 4 ghi nguồn và quyền sử dụng vào `lab/environment.md`; không commit file image.

## 2. Ước lượng tài nguyên (cần đo lại)

| Module | Node | RAM ước lượng | Ghi chú |
|---|---|---|---|
| WAN độc lập (N3.2) | 6 edge + 2 ISP IOSv + 2 VPCS | ≈ 4–6 GB | Chạy cùng campus một site được |
| DC đầy đủ (N3.4) | 2 spine + 2 leaf vEOS + 2 DCHOST (VPCS) | ≈ 8 GB | Chạy **riêng**, không đồng thời toàn campus |
| DC PoC (N3.1) | 2 leaf vEOS + 2 DCHOST (VPCS) | ≈ 4 GB | Mục tiêu chốt quyết định EVPN 03/12 |

Host 16 GB, GNS3 VM khoảng 10–12 GB khả dụng ⇒ **không** chạy đồng thời WAN + DC + campus 3 site. Chạy module theo lượt (đúng phần 2 của kế hoạch). vEOS boot chậm (vài phút) và ngốn CPU lúc khởi động: bật lần lượt từng node, cách nhau ≥ 30 giây (đề trang 21).

Cách đo (Người 4 hoặc Người 3 khi có phiên host): trên GNS3 VM chạy `free -h` và `top -o %MEM` trước/sau khi bật từng nhóm node; ghi số vào §3, dòng F9.

## 3. Kiểm tra khả năng — thủ tục và kết quả

Chạy trên lab riêng `lab/modules/wan` hoặc `lab/modules/dc`, không phải bản tích hợp. Lưu output vào `tests/evidence/wan/` hoặc `tests/evidence/dc/` theo tên `F0x_<mô tả>_<ngày>.txt`.

| ID | Khả năng | Thao tác tối thiểu | Điều kiện đạt | Kết quả | Evidence |
|---|---|---|---|---|---|
| F1 | IOSv boot, đủ interface | Tạo 1 IOSv adapters=6, `show version`, `show ip interface brief` | Boot < 5 phút; thấy Gi0/0–Gi0/5 | NOT_RUN | |
| F2 | eBGP IPv4 + IPv6 edge–ISP | Nạp TVI-HQ-EDGE01 + TVI-ISPA-R01 (chỉ phần interface + BGP); `show bgp ipv4 unicast summary`, `show bgp ipv6 unicast summary` | Cả hai session Established, nhận đúng 1 prefix default mỗi họ | PASS tích hợp | [B11](../../tests/evidence/wan/T06_T07_HQ_HN_2026-12-20.md) |
| F3 | IKEv2 + GRE/IPsec | Thêm HN-EDGE01, dán khối crypto + Tunnel1 (rendered); `show crypto ikev2 sa`, `show crypto ipsec sa peer 192.0.2.6` | IKEv2 READY; `#pkts encaps/decaps` tăng khi ping 10.255.1.2 | PASS tích hợp | [B11](../../tests/evidence/wan/T06_T07_HQ_HN_2026-12-20.md) |
| F4 | IPv6 qua tunnel | `ping 2001:DB8:FF:1::2 source Tunnel1`; BGP IPv6 qua tunnel | Ping thành công; session IPv6 qua tunnel Established | PASS tích hợp | [B11](../../tests/evidence/wan/T06_T07_HQ_HN_2026-12-20.md) |
| F5 | MTU tunnel | `ping 10.255.1.2 size 1400 df-bit` (đạt) và `size 1401 df-bit` (phải lỗi/ fragmentation needed) | Hành vi đúng như mô tả | PASS tích hợp | [B11](../../tests/evidence/wan/T06_T07_HQ_HN_2026-12-20.md) |
| F6 | Gắn QoS lên WAN (cho Người 4) | Policy thử `policy-map TEST-SHAPE / class class-default / shape average 2000000` gắn `service-policy output` lên Gi0/0; rồi thử trên Tunnel1 | IOSv chấp nhận ở vị trí nào; `show policy-map interface` có counters | NOT_RUN | |
| F7 | vEOS boot | 1 vEOS: `zerotouch cancel` (lần đầu), `show version`, `show interfaces status` | Boot ổn định 2 lần liên tiếp; đủ Ethernet1–5 | PASS (2/2 lần boot) | [LEAF01 EOS 4.29.2F](../../tests/evidence/dc/F7_LEAF01_2026-12-20.txt) · [Giới hạn host trước đây](../../tests/evidence/host/dc-2leaf-host-readiness-2026-12-10.json) |
| F8 | EVPN PoC 2 node | Nạp `lab/modules/dc/poc-2node/*`, `write memory`, `reload` (do lệnh multi-agent); TVI-HQ-DCHOST01/02 (VPCS) 10.10.204.11/.12 cùng VLAN 110 | `show bgp evpn summary` Established; `show bgp evpn route-type mac-ip` thấy MAC host bên kia; `show vxlan address-table` có entry remote; DCHOST01 ping DCHOST02 | PASS · MAC hai chiều, ping host 20/20 | [OSPF, EVPN, VTEP](../../tests/evidence/dc/F8_two_leaf_2026-12-20.txt) |
| F9 | Tài nguyên thực | Đo như §2 | Ghi RAM/CPU thực của 1 IOSv, 1 vEOS, cả module | NOT_RUN | |
| F10 | VXLAN với frame lớn | Từ DCHOST01 ping DCHOST02 kích thước 1400 rồi 1472 | Biết ngưỡng MTU thực của link GNS3 để chọn MTU host | NOT_RUN | |

## 4. Lỗi/rủi ro đã biết và phương án xử lý

| ID | Rủi ro | Dấu hiệu | Xử lý |
|---|---|---|---|
| R1 | vEOS không boot trong GNS3 | Treo ở Aboot, không thấy disk | Dùng template appliance GNS3 (Aboot là CD-ROM, disk IDE, boot order đúng); tăng RAM 2560 MB. Hỏng sau 2 lần thử ⇒ chuyển cEOS-lab; tiếp tục hỏng ⇒ FRR; cuối cùng mới design-only (§5) |
| R2 | Không đủ RAM | OOM, GNS3 VM treo | Chạy DC riêng; dùng PoC 2 node; tắt campus khi chạy DC; ghi giới hạn tích hợp |
| R3 | Cú pháp IKEv2 khác giữa 15.2 và 15.9 | `keyring local` bị từ chối | Trên 15.2(4)M3 đổi thành `keyring TVI-IKEV2-KR`; ghi phiên bản thực tế vào báo cáo |
| R4 | IOSvL2 (DIST) không hỗ trợ `area ... nssa no-summary` cho biên DC | Lỗi cú pháp trên DIST | Dùng area 1 thường + `distribute-list`/static default trên leaf, hoặc eBGP 65010–65040 (phương án khác của design-v1 §4) |
| R5 | IOSv mã hóa chậm/CPU cao | Ping qua tunnel mất gói khi tải lớn | Test QoS với shaper thấp (vài Mbps) để tạo nghẽn có kiểm soát; không tuyên bố throughput 10/40 Gbps |
| R6 | MTU/phân mảnh GRE+IPsec | TCP treo, ping lớn mất | `ip mtu 1400`, `ip tcp adjust-mss 1360`, IPv6 1380/1340 đã có sẵn; kiểm chứng bằng F5 |
| R7 | Link GNS3 không mang frame > 1500 | VXLAN ping lớn mất (F10) | Đặt MTU host DC 1400 hoặc giảm `mtu` underlay; ghi vào báo cáo như giới hạn mô phỏng |
| R8 | EOS cũ (< 4.23) | `peer group`/`vrf instance` báo lỗi | Đổi `peer-group`, `vrf definition`; hoặc dùng bản mới hơn |
| R9 | EVPN không chạy dù cấu hình đúng | `show bgp evpn` trống | `service routing protocols model multi-agent` cần `write memory` + `reload` một lần |
| R10 | Session BGP qua tunnel không lên do TTL | Idle/Active, log TTL | Gỡ `ttl-security hops 1` trên neighbor tunnel đó và ghi lại |
| R11 | OSPF không chạy trên SVI `ip address virtual` | Prefix DC không ra campus | Đã dùng `redistribute connected route-map` trong `router ospf 210 vrf TENANT1` thay cho `network` |
| R12 | Default có điều kiện không rút khi mất ISP | Lưu lượng vẫn dồn về edge mất ISP | Xác nhận iBGP không mang default (`show bgp ipv4 unicast neighbors <peer> advertised-routes`); test ở T07 |
| R13 | Kiểm tra cổng thứ 5 ISP-A | IOSv dùng Gi0/4 | Đã đồng bộ bảng cổng và generator |

## 5. Cây quyết định EVPN (chốt trước cuối 03/12)

1. F7 + F8 đạt ⇒ **triển khai**: fabric 2 spine/2 leaf theo `configurations/dc/` (N3.4), chạy riêng nếu RAM thiếu.
2. F7 đạt, F8 lỗi do cấu hình ⇒ sửa theo R8/R9 trong ngày; không chặn WAN.
3. vEOS không boot sau R1 ⇒ thử cEOS-lab (giữ cấu hình); cEOS cũng hỏng ⇒ thử FRR.
4. Không phương án nào khởi động ổn định ⇒ **thiết kế-only**: Người 3 ghi nguyên nhân + evidence vào `lab/environment.md`, Người 1 ghi quyết định vào `design/decisions.md`, T11 = `NOT_IMPLEMENTED`. WAN/campus/automation không bị ảnh hưởng.

Người 3 cập nhật bảng §3 và gửi kết quả cho Người 1/Người 4 ngay sau phiên test; không chờ đủ mọi dòng.
