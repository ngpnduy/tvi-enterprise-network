# Quy trình test Người 4 — T07 (NAT), T08, T10, T15, T14 (restore), T16

Lưu output nguyên văn, đã bỏ secret, vào `tests/evidence/<security|qos|services|wan>/Txx_<mô tả>_<ngày>.txt`. Chỉ đổi trạng thái trong `tests/test-matrix.csv` khi đã có file. Cách nạp và rollback: [configurations/n4/README.md](../../configurations/n4/README.md).

**Thứ tự nên làm:** T15 → T08 tại HQ → T07 phần NAT → T10 → T08 tại HN/DN → T14. T15 và T08 HQ không cần WAN.

## Chuẩn bị chung

- SRV01 và SRV02 đã `install.sh apply`.
- `TVI-INET-SRV01`: dùng một node Linux nối ISP-A Gi0/4, địa chỉ theo `lab/modules/wan/TVI-INET-SRV01_setup.sh`, chạy `sudo python3 -m http.server 80`.
- VPCS phải là 0.8.5. Sau khi nạp relay, chạy `ip dhcp -r` trên PC10, PC20, PC30, PC40, IOT50, PHONE60.
- VPCS không nhận DNS IPv6 qua DHCPv6. Muốn thử mục này phải dùng client Linux.

## T15 — Dự phòng DHCP/DNS

| Bước | Thao tác | Kỳ vọng |
|---|---|---|
| 1 | Cả hai máy: `sudo journalctl -u kea-dhcp4-server -b \| grep HA_STATE` | Dòng cuối là HOT-STANDBY |
| 2 | PC10 `ip dhcp -r`; cả hai máy `sudo cat /var/lib/kea/kea-leases4.csv` | Cùng một lease trên hai máy |
| 3 | `dig @10.10.2.12 lab.tvi.test SOA` từ SRV01 | Serial 2026121901 như primary |
| 4 | SRV01: `date; sudo systemctl stop kea-dhcp4-server named` | SRV02 ghi PARTNER-DOWN; ghi lại số giây |
| 5 | PC20 `ip dhcp -r`, `show ip`; rồi PC10 `ip dhcp -r` | PC20 có IP, DHCP SERVER là 10.10.2.12; PC10 giữ IP cũ |
| 6 | PC20: `ip dns 10.10.2.12`, `ping tvi-hq-srv02.lab.tvi.test` | Phân giải được khi SRV01 đã dừng |
| 7 | SRV01: `sudo systemctl start kea-dhcp4-server named` | Cả hai về HOT-STANDBY |
| 8 | PC30 `ip dhcp -r`; so hai file lease | Không có IP nào thuộc hai MAC |

PASS khi đủ 8 bước. Giới hạn cần ghi: hai máy cùng một host vật lý; `max-unacked-clients` = 0 nên nếu chỉ đứt liên lạc giữa hai server thì cả hai cùng cấp IP.

## T08 — Guest/IoT/Management

Chụp `show ip access-lists` và `show ipv6 access-list` trên DIST01 **và** DIST02 trước và sau. Dòng deny tương ứng phải tăng. Cú pháp VPCS cho TCP: `ping <ip> -P 6 -p <port>`.

| # | Từ | Lệnh | Kỳ vọng |
|---|---|---|---|
| 1 | PC40 | `ip dhcp -r` | Có IP VLAN 40 |
| 2 | PC40 | `ping tvi-hq-srv01.lab.tvi.test` | **Tên phân giải ra 10.10.2.11** (DNS được phép) nhưng ping timeout (ICMP bị chặn) |
| 3 | PC40 | ping PC10; `ping 10.10.1.2 -P 6 -p 22` | Bị chặn |
| 4 | PC40 | `ping 203.0.113.20 -P 6 -p 80` và `ping 203.0.113.20` | Thông (cần WAN và NAT) |
| 5 | IOT50 | `ip dhcp -r`; `ping tvi-hq-srv01.lab.tvi.test`; ping PC10; ping 203.0.113.20 | Có IP, tên phân giải được, mọi ping bị chặn |
| 6 | PC10 | ping PC20; `ping 10.10.1.2 -P 6 -p 22` | Thông / bị chặn |
| 7 | PC10 | `ping 10.10.20.2 -P 6 -p 22` | Bị VTY từ chối, dù cùng subnet |
| 8 | Mac hoặc ACC01 | SSH tới 10.10.1.2 | Vào được |
| 9 | DIST01 | `ping <IP PC40> source Vlan99` | Thông (quản trị chẩn đoán) |
| 10 | PC40, IPv6 | `ip auto`; ping IPv6 của PC10; ping 2001:db8:10:99::2 | Bị chặn |
| 11 | PC10, IPv6 | ping IPv6 của PC20 | Thông |
| 12 | DIST01/02 | `show standby brief`, `show vrrp brief` | Vai trò không đổi so với trước |

Ping gateway từ Guest/IoT bị chặn là đúng chính sách, không phải lỗi. IPv6 trên VPCS có thể mất 1–2 gói mỗi 39 giây (T03); với phép thử "phải thông", lặp lại 10 gói. Với phép thử "phải chặn", chỉ tính khi deny counter tăng, vì timeout một mình có thể do lỗi đường đi.

## T07 — Phần NAT và local breakout

Bước định tuyến/failover theo `N3_wan_dc_tests.md#t07`. Người 4 xác nhận thêm:

| # | Thao tác | Kỳ vọng |
|---|---|---|
| 1 | Sau khối 2a và sau 2b: `show crypto ikev2 sa`, `show bgp ipv4 unicast summary`, `show bgp ipv6 unicast summary` | Tunnel READY, BGP Established. Chờ quá 60 giây rồi xem lại |
| 2 | HN-PC10: `trace 203.0.113.20 -P 1` | Đi qua HN-EDGE01, không qua HQ |
| 3 | HN-EDGE01: `show ip nat translations` | 10.20.14.x → 192.0.2.6 |
| 4 | HN-PC10 ping 10.10.2.11, xem lại bảng NAT | Không có dòng nào cho đích 10.x |
| 5 | INET-SRV01: ping và TCP 22 tới 192.0.2.6 | Bị chặn, counter `deny ip any any` tăng |
| 6 | PC10 IPv6 tới 2001:db8:a:100::20, rồi chiều ngược lại | Chiều ra thông, chiều vào tự khởi tạo bị chặn |

Nếu tunnel rớt sau khối 2b: gỡ `ip access-group TVI-WAN-IN-V4 in` trước, lưu `show ip access-lists TVI-WAN-IN-V4`, rồi mới sửa.

## T10 — QoS khi nghẽn

Cần hai node Linux ở VLAN 60: HQ-QOS01 tại HQ-ACC02 Gi3/0, địa chỉ 10.10.8.5/21; HN-QOS01 tại HN-ACC02 Gi2/1, địa chỉ 10.20.4.5/22. Gateway là địa chỉ .1 của từng subnet. Dùng cổng riêng, giữ PHONE60 và bốn kết nối quản trị DC ở HQ Gi2/0–Gi2/3. Xem [module QoS](../../lab/modules/qos/README.md). Chép công cụ: `python3 configurations/generator/gen_n4.py --bundle traffic | pbcopy`.

Nút thắt là shaper 2 Mbps trên HN-EDGE01 Gi0/0. Đây là mức chọn cho lab, không phải băng thông thật. Tải phát ra khoảng 3,8 Mbps: 3 cuộc gọi voice, 1 luồng video, 1 luồng bulk.

| Lượt | Cấu hình HN-EDGE01 Gi0/0 | Lệnh máy gửi (HN) |
|---|---|---|
| A. Không nghẽn | `TVI-WAN-SHAPE` | `python3 tvi_traffic.py send <IP HQ> --no-bulk` |
| B. Nghẽn, chưa ưu tiên | gỡ `TVI-WAN-SHAPE`, gắn `service-policy output TVI-WAN-SHAPE-FIFO` | `python3 tvi_traffic.py send <IP HQ>` |
| C. Nghẽn, có LLQ | gắn lại `TVI-WAN-SHAPE` | như B |

Máy nhận (HQ) chạy `python3 tvi_traffic.py recv` suốt ba lượt. Lưu `show policy-map interface Gi0/0` trước, trong và sau từng lượt; dùng chênh lệch counter thay vì xóa counter đang dùng chung. Công cụ nhận ghi DSCP thực tế từ ancillary data của socket Linux, throughput UDP payload theo cửa sổ nhận, jitter RFC3550 và độ trễ tăng thêm của từng luồng. Đây không phải throughput ở lớp đường truyền hay độ trễ một chiều tuyệt đối.

PASS khi: lượt C lớp EF và AF31 có packets tăng; bulk bị drop; mất gói và độ trễ của voice ở C thấp hơn B rõ rệt và gần A. `show policy-map interface Gi0/1 input` phải cho thấy EF/AF31 được đánh dấu.

Kiểm tra thêm `show crypto ipsec sa | include replay|errors` trên HQ-EDGE01 sau lượt C. LLQ đổi thứ tự gói sau khi mã hóa, nên gói bulk đến muộn có thể bị bộ chống phát lại loại bỏ. Nếu số này tăng, đề nghị Người 3 đặt `crypto ipsec security-association replay window-size 1024`.

## T14 — Restore (phần Người 4)

Reload 12 switch đã được Người 2 thử ngày 19/12. Còn lại: export `N2-dev` (đã tắt node), import thành project **mới**, bật một site, so `show running-config` với file trong repo, chạy lại T08 bước 1–3 và T15 bước 1–2. Không ghi đè project gốc.

## T16 — Review thiết kế

Người 2 hoặc Người 1 đọc phần ZTNA và Wireless trong `docs/advanced-design.md`. Kiểm: có luồng xác thực, điểm enforcement, bảng SSID–VLAN khớp ip-plan, và câu nói rõ lab không triển khai. Ghi người review và ngày vào cột notes.
