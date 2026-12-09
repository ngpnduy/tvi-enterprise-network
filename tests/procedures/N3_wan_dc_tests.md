# Thủ tục kiểm thử WAN/DC — Người 3

Áp dụng cho T06, T07 (phần WAN; NAT/traceroute Internet do Người 4 xác nhận), T11, T16 (phần SD-WAN/MPLS). Lưu output nguyên văn (đã bỏ secret) vào `tests/evidence/<wan|dc>/Txx_<mô tả>_<YYYY-MM-DD>.txt`. Chỉ ghi PASS/FAIL vào `tests/test-matrix.csv` khi đã có file evidence.

Trước mỗi phiên: `python3 configurations/generator/gen_wan_dc.py --check` báo OK, và cấu hình trên thiết bị phải là bản render từ cùng commit.

## T06 — BGP/IPsec

| Bước | Lệnh (thiết bị) | Kỳ vọng |
|---|---|---|
| 1 | `show bgp ipv4 unicast summary`, `show bgp ipv6 unicast summary` (6 edge) | ISP, tunnel (hub 2, spoke 1), iBGP đều có số prefix, không Idle/Active |
| 2 | `show crypto ikev2 sa` (HQ-EDGE01, HQ-EDGE02) | 2 SA READY mỗi hub edge |
| 3 | `show crypto ipsec sa interface Tunnel1` trước/sau `ping 10.20.250.1 source Loopback250 repeat 100` (module) hoặc ping client–client (tích hợp) | `#pkts encaps/decaps` tăng ≈ số gói |
| 4 | Trên HQ-EDGE01: `show bgp ipv4 unicast 10.20.0.0/16`, `show bgp ipv6 unicast 2001:DB8:20::/48` | Best path next-hop 10.255.1.2 / 2001:DB8:FF:1::2, LP 200 |
| 5 | Trên HQ-EDGE02: cùng lệnh | Best path iBGP (next-hop 10.10.0.3, LP 200); đường qua 10.255.1.6 (LP 150) là dự phòng |
| 6 | `show bgp ipv4 unicast neighbors 192.0.2.1 advertised-routes` và `... routes` | Không quảng bá prefix 10.x ra ISP; chỉ nhận 0.0.0.0/0 |
| 7 | HQ-EDGE01: `show bgp ipv4 unicast neighbors 10.255.1.2 advertised-routes` | Chỉ 10.10.0.0/16 và 10.30.0.0/16 (không subnet con, không default) |
| 8 | HQ-DIST01: `show ip route 10.20.0.0`, `show ip route 0.0.0.0` | O E2 metric 10 qua EDGE01 cho cả hai |
| 9 | Ping IPv4/IPv6 client HN → SRV01 HQ (10.10.2.11), client DN → client HN; `traceroute` HN→DN | Thành công; HN→DN đi qua HQ-EDGE01 |
| 10 | `ping 10.255.1.2 size 1400 df-bit` và `size 1401 df-bit` | 1400 qua, 1401 không qua |

PASS khi mọi bước đạt cho cả IPv4 và IPv6. "BGP Established" một mình không đủ.

## T07 — WAN failure / local breakout (Người 3 + Người 4)

Đo thời gian bằng ping liên tục **có timestamp** trước khi gây lỗi: host Linux `ping -D -i 0.2 <đích>`; nếu chỉ có IOS, `ping <đích> source <if> repeat 3000 timeout 1` rồi đếm dấu `.`. Ghi `show clock` trên thiết bị bị tác động lúc gây lỗi và lúc khôi phục.

| Kịch bản | Thao tác | Kỳ vọng |
|---|---|---|
| A. Mất ISP-A ở HQ | HQ-EDGE01 `interface Gi0/0` → `shutdown` | HQ↔HN/DN qua TUN-*-B; `show ip route 0.0.0.0` và `10.20.0.0` trên HQ-DIST01 chuyển sang EDGE02 (metric 20); HQ ra Internet qua EDGE02 |
| B. Khôi phục | `no shutdown` | Quay về tunnel A (LP 200), metric 10 |
| C. Mất một tunnel | Trên ISP-A chặn ESP/UDP 500/4500 giữa 192.0.2.2 và 192.0.2.6, hoặc `shutdown` Tunnel1 trên HN-EDGE01 | Chỉ HN chuyển sang TUN-HQHN-B; DN không ảnh hưởng |
| D. Mất edge chi nhánh | Tắt TVI-DN-EDGE01 | DN-DIST theo EDGE02; HQ thấy DN qua TUN-HQDN-B |
| E. Local breakout | `traceroute 203.0.113.20` từ client HN và DN | Đi ra edge của chính site, không qua HQ; Người 4 xác nhận `show ip nat translations` trên edge đó |
| F. Fail-closed | Tắt cả Tunnel1 trên DN-EDGE01 và DN-EDGE02 | DN vẫn ra Internet; ping HQ→DN thất bại và không xuất hiện trong NAT translations của HQ |
| G. Aggregate có điều kiện | Module: gỡ Loopback250 + tắt Gi0/1, Gi0/2, Gi0/3 trên HN-EDGE01 | HQ-EDGE01 không còn nhận 10.20.0.0/16 từ Tunnel1, dùng đường qua EDGE02 |

## T11 — EVPN/VXLAN

Điều kiện: F7/F8 (`docs/wan-dc/N3_image_feasibility.md`) đạt và quyết định là triển khai. Nếu nhánh thiết kế-only: `NOT_IMPLEMENTED`, dẫn tới lý do trong `lab/environment.md`, không chạy bảng dưới.

| Bước | Lệnh | Kỳ vọng |
|---|---|---|
| 1 | `show ip ospf neighbor` (4 node); LEAF01 `ping 10.10.200.34 source Loopback1` | Underlay FULL; VTEP–VTEP thông |
| 2 | `show bgp evpn summary` | Mỗi leaf 2 phiên tới 2 spine và ngược lại |
| 3 | `show bgp evpn route-type imet` | Thấy IMET của leaf kia cho VNI 10110 và 10120 |
| 4 | DCHOST01 `ping 10.10.204.12`; `show bgp evpn route-type mac-ip`, `show vxlan address-table` | Ping đạt; MAC DCHOST02 học qua VTEP 10.10.200.34 |
| 5 | Wireshark trên link LEAF01–SPINE01 | UDP 4789, VNI 10110 |
| 6 | Ping liên tục DCHOST01→02, `shutdown` Ethernet1 trên LEAF01 (hoặc tắt SPINE01) | Vẫn thông qua spine còn lại; ghi gián đoạn |
| 7 | (Tích hợp) HQ-DIST01/02 `show ip route 10.10.204.0`; client HQ `ping 10.10.204.11` | Route summary /22 (O E2/N2 qua ABR); ping đạt |
| 8 | (Tích hợp) `shutdown` Ethernet3 trên LEAF01, lặp bước 7 | Vẫn thông qua LEAF02 → L3VNI 50001 → LEAF01 |
| 9 | (Nếu có DCHOST03 VLAN 120) DCHOST01 `ping 10.10.205.11` | Định tuyến khác VNI qua L3VNI |

## T16 — Review thiết kế SD-WAN/MPLS (phần Người 3)

Review tài liệu, không phải test thiết bị. Người 1 kiểm tra `docs/advanced-design.md`: có transport, policy theo lớp ứng dụng, local breakout, dự phòng, vị trí MPLS, và câu khẳng định lab không có controller/MPLS. Ghi ĐẠT/CẦN SỬA + nhận xét vào cột notes.
