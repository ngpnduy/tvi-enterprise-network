# Bảo mật L2 trên ACC (Người 2)

**Cập nhật 19/12:** [canary riêng](../../tests/evidence/host/l2-acceptance-2026-12-19.json) đã kiểm chứng DHCPOFFER giả/hợp lệ, DAI với DHCP + static ARP ACL, port security và kiểm tra lại sau reimport. Đây không phải rollout vào VLAN khác/ACC02. Image IOSvL2 hiện tại tạo được RA Guard policy nhưng từ chối gắn lên cổng L2 (kể cả cổng đơn/legacy); IPv6 traffic-filter tại cổng cũng bị từ chối. Gate IPv6 vẫn BLOCKED, không coi global CLI là PASS. [Quy trình và rollout gates](../../tests/procedures/M4_l2_recovery.md), [bàn giao](../../docs/member2-followup-2026-12-19.md).

[Triển khai Hà Nội ngày 19/12](../../tests/evidence/lan/T09_allvlans_HN_2026-12-19.md) trên ACC01 và ACC02 bật snooping cho 9 VLAN, DAI chỉ trên VLAN 10 và 20. Đối chiếu hai startup-config trong [hanoi](../hanoi/) trước khi áp dụng mẫu. HQ và Đà Nẵng đã mở rộng snooping và port security trên cả hai ACC, DAI giới hạn ở VLAN 10.

Mỗi file là config cho các ACC của một site: `hq_l2_security.txt`, `hanoi_l2_security.txt`, `danang_l2_security.txt`. Không dán toàn bộ khi các VLAN còn dùng IP tĩnh. Dùng [quy trình VLAN 10](ACC01-VLAN10.md) để thử riêng PC10.

| Tính năng | Áp dụng |
|---|---|
| DHCP Snooping | Các VLAN user (bỏ VLAN 70 server và 99 quản trị vì dùng IP tĩnh). Uplink lên DIST và cổng server là trust |
| `no ip dhcp snooping information option` | Tắt option 82 trên ACC, vì DHCP relay nằm ở DIST sẽ bỏ gói có option 82 mà giaddr = 0 |
| DAI | Chỉ VLAN đã có binding DHCP hoặc ngoại lệ tĩnh được duyệt. Uplink và cổng server là trust |
| Port Security | Cổng PC/IoT/phone: tối đa 2 MAC, vi phạm thì `restrict` (chỉ chặn MAC lạ, không shutdown cổng) |

## Điều kiện trước khi bật

1. Người 4 xác nhận DHCP từ server HQ cấp được IP cho VLAN user của site đó (qua relay trên DIST).
2. PC test phải lấy IP bằng DHCP. Máy IP tĩnh (dải `.4–.10` theo D10) chỉ qua DAI khi có đúng cặp IP–MAC trong [static-hosts.csv](static-hosts.csv) và ARP ACL `TVI-STATIC`. Không mở cả dải với MAC bất kỳ, không dùng tùy chọn `static` khi VLAN còn máy DHCP.
3. Chỉ bật DAI cho VLAN đã có lease DHCP thật hoặc máy tĩnh đã duyệt. Snooping và port security bật được trước.
4. Bật xong kiểm tra `show ip dhcp snooping binding`, `show ip arp inspection statistics`, `show port-security`.

## Phạm vi triển khai và giới hạn

- VLAN 10 đã bật trên ACC01 ở cả ba site ([kết quả 14/12](../../tests/evidence/lan/T09_ACC01_2026-12-14.md)).
- Hà Nội (19/12): ACC01 và ACC02 bật snooping cho 9 VLAN user, port security cho mọi cổng access user, DAI chỉ trên VLAN 10 và 20 ([kết quả](../../tests/evidence/lan/T09_allvlans_HN_2026-12-19.md)). Các VLAN khác chờ có lease DHCP thật qua WAN.
- HQ và ĐN (19/12): ACC01 và ACC02 bật snooping cho mọi VLAN user và port security; DAI chỉ VLAN 10 ([kết quả](../../tests/evidence/lan/T09_allvlans_HQ-DN_2026-12-19.md)).
- Cả ba site: chỉ `Vlan10` trên DIST có `ip helper-address`. VLAN 20 Hà Nội dùng ngoại lệ IP–MAC tĩnh. Với các VLAN dùng DHCP, Người 4 kiểm tra scope trên server, Người 2 kiểm tra relay rồi xác minh binding trước khi mở rộng DAI.
- RA guard không gắn được trên IOSvL2 của lab (`Hardware failure`), xem [kết quả 18/12](../../tests/evidence/lan/RA_guard_2026-12-18.md). DHCPv6 guard chưa thử tác dụng.
