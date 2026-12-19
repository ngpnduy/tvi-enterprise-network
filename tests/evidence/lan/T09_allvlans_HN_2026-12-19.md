# T09 mở rộng ở Hà Nội: ACC01 + ACC02, mọi VLAN user (Người 2, 19/12/2026)

Làm trên `N2-dev`, chỉ bật 4 switch HN và PC20, theo đợt 2 node cách nhau 30 giây. WAN không chạy nên HN không xin được DHCP. Output gốc ở `hanoi/t09all_before.txt` (trước khi đổi), `hanoi/t09all_push.txt` (lệnh đã đẩy) và `hanoi/t09all_test.txt` (phép thử). Cấu hình sinh bằng `tools-bao/gen_t09_allvlans.py` từ `design/ip-plan.csv` và [static-hosts.csv](../../../configurations/l2-security/static-hosts.csv).

## Cấu hình đang chạy và đã lưu

| Tính năng | VLAN | Ghi chú |
|---|---|---|
| DHCP snooping, tắt option 82 | 10, 20, 30, 40, 50, 60, 150, 151, 152 | Uplink Gi0/0–0/1 trust; cổng access giới hạn 15 gói DHCP/giây |
| DAI | 10, 20 | Theo gate của Người 4: VLAN 10 có lease DHCP thật (14/12), VLAN 20 có máy tĩnh đã duyệt |
| ARP ACL `TVI-STATIC` | 10, 20 | Một dòng: `10.20.8.4` với MAC của PC20. Không có `static`, nên ARP không khớp ACL vẫn được so tiếp với bảng DHCP |
| Port security, tối đa 2 MAC, `restrict` | Mọi cổng access user đang dùng | ACC01 Gi1/0–1/2, ACC02 Gi1/0–1/2 |

Lúc đầu em bật DAI cho cả 9 VLAN. Sau khi đọc [ghi chú của Người 4](../../../docs/member2-followup-2026-12-19.md), em gỡ DAI khỏi 30, 40, 50, 60, 150, 151, 152 vì các VLAN này chưa có lease DHCP thật và chưa có máy tĩnh nào được duyệt. Snooping vẫn bật để ghi binding khi DHCP chạy qua WAN.

## Phép thử trên PC20 (ACC01 Gi1/1, VLAN 20)

| Bước | PC20 | ARP ACL | Kết quả |
|---|---|---|---|
| A | `10.20.8.4` | MAC cũ `0050.7966.6804` (không khớp) | Không tới gateway, DAI drop 6 |
| B | `10.20.8.4` | MAC thật `0050.7966.6805` | Ping gateway 5/5, DAI forward 3, ACL permit 1 |
| C | `10.20.8.5` (trong dải `.4–.10`, không có trong ACL) | MAC thật | Không tới gateway, DAI drop 6 |
| D | `10.20.8.50` (ngoài dải tĩnh) | MAC thật | Không tới gateway, DAI drop 6 |
| F | `10.20.8.4`, sau khi gỡ DAI 7 VLAN | MAC thật | Ping gateway 5/5 |

Port security trên Gi1/1 học 1 MAC, không có vi phạm. Sau thử, PC20 để lại `10.20.8.4` và đã `save`.

## Giới hạn

- Đã quan sát MAC VPCS thay đổi giữa hai lần chạy: tối 18/12 PC20 là `...:04`, chiều 19/12 là `...:05`. Bước A chính là trường hợp này. Khi bật lại, kiểm tra `show ip` của PC20. Nếu MAC khác, xác minh đúng máy và cổng trước khi phê duyệt lại cặp IP–MAC và cập nhật CSV cùng ACL trên cả hai ACC.
- Chưa thử DHCP ở HN trong lượt này. Các VLAN 30, 40, 50, 60, 150, 151 và 152 chỉ có snooping, chưa có DAI. [Kiểm tra tại HQ/ĐN](T09_allvlans_HQ-DN_2026-12-19.md) ghi nhận thiếu relay ngoài VLAN 10. Muốn bật thêm cần xác nhận scope và relay, chạy WAN và SRV01, xin lease thật cho từng VLAN, kiểm tra binding rồi mới bật.
- Chưa kiểm tra máy DHCP và máy tĩnh cùng lúc trên một VLAN có DAI.
- HQ và ĐN chưa áp. PC20 HQ chỉ chuyển sang DHCP sau khi Người 4 xác nhận scope và relay của VLAN 20.
