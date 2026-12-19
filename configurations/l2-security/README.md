# Bảo mật L2 trên ACC (Người 2)

**Cập nhật 19/12:** [canary riêng](../../tests/evidence/host/l2-acceptance-2026-12-19.json) đã kiểm chứng DHCPOFFER giả/hợp lệ, DAI với DHCP + static ARP ACL, port security và kiểm tra lại sau reimport. Đây không phải rollout vào VLAN khác/ACC02. Image IOSvL2 hiện tại tạo được RA Guard policy nhưng từ chối gắn lên cổng L2 (kể cả cổng đơn/legacy); IPv6 traffic-filter tại cổng cũng bị từ chối. Gate IPv6 vẫn BLOCKED, không coi global CLI là PASS. [Quy trình và rollout gates](../../tests/procedures/M4_l2_recovery.md), [bàn giao](../../docs/member2-followup-2026-12-19.md).

Mỗi file là config cho các ACC của một site: `hq_l2_security.txt`, `hanoi_l2_security.txt`, `danang_l2_security.txt`. Không dán toàn bộ khi các VLAN còn dùng IP tĩnh. Dùng [quy trình VLAN 10](ACC01-VLAN10.md) để thử riêng PC10.

| Tính năng | Áp dụng |
|---|---|
| DHCP Snooping | Các VLAN user (bỏ VLAN 70 server và 99 quản trị vì dùng IP tĩnh). Uplink lên DIST và cổng server là trust |
| `no ip dhcp snooping information option` | Tắt option 82 trên ACC, vì DHCP relay nằm ở DIST sẽ bỏ gói có option 82 mà giaddr = 0 |
| DAI | Cùng VLAN với snooping, uplink và cổng server là trust |
| Port Security | Cổng PC/IoT/phone: tối đa 2 MAC, vi phạm thì `restrict` (chỉ chặn MAC lạ, không shutdown cổng) |

## Điều kiện trước khi bật

1. Người 4 xác nhận DHCP từ server HQ cấp được IP cho VLAN user của site đó (qua relay trên DIST).
2. PC test phải lấy IP bằng DHCP. PC đặt IP tĩnh như lúc test LAN sẽ bị DAI chặn ARP vì không có trong bảng binding.
3. Bật xong kiểm tra `show ip dhcp snooping binding`, `show ip arp inspection statistics`, `show port-security`.

## Chưa làm

- VLAN 10 đã bật trên ACC01 ở cả ba site ([kết quả 14/12](../../tests/evidence/lan/T09_ACC01_2026-12-14.md)). Các VLAN khác và ACC02 chưa bật.
- RA guard không gắn được trên IOSvL2 của lab (`Hardware failure`), xem [kết quả 18/12](../../tests/evidence/lan/RA_guard_2026-12-18.md). DHCPv6 guard chưa thử tác dụng.
