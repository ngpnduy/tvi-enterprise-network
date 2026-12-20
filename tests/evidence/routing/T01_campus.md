# T01 · Địa chỉ campus và khả năng mở rộng · 20/12/2026

**BLOCKED cho nghiệm thu toàn mạng.** Đã xác minh cấu hình campus lưu trong Git và bản thu running trên project N2-T14-post-T12-T09-20261219-2002. Đã đo WAN-B trong các lượt T07. Còn thiếu đối chiếu toàn bộ địa chỉ thực tế của WAN/DC với bản cuối. HQ và HN thiếu địa chỉ nếu mọi người dùng nội bộ cùng kết nối.

Chạy từ root repo bằng Python 3.10+.

```sh
python3 design/tools/gen_design.py
python3 design/tools/check_campus.py
# Chỉ máy có bản thu riêng mới chạy được lượt sau
python3 design/tools/check_campus.py --captures
```

Generator kiểm tra 170 dòng, 81 liên kết, không phát hiện overlap, IP hoặc cổng trùng. Sáu DIST có 58/58 SVI khớp ở cả startup và fleet_before về IPv4/mask, IPv6/prefix, HSRP VIP, VRRP group, link-local và global VIP. Các run HQ, HN, DN lần lượt là 20261219T151137_307530Z, 20261219T161043_714524Z và 20261219T162751_717299Z. 25 pool Kea SRV01 trong repo khớp dải +21 tới broadcast −1. Kết quả này không đo forwarding, xem T03.

## Sức chứa theo địa chỉ

Giả định một lease nội bộ mỗi người, tối đa một điện thoại riêng mỗi người. Chỉ cộng VLAN 10/20/30 một lần mỗi site. Chia mục tiêu 10.000 người năm 2030 theo tỷ trọng 2.000/1.500/500 của đề. Đây là giả định thiết kế, chưa có cơ cấu phòng ban thực.

| Site | Mốc hiện tại | Lease nội bộ hiện có | Mục tiêu 2030 | Sau mở rộng | Voice hiện có → dự kiến |
|---|---:|---:|---:|---:|---:|
| HQ | 2.000+ | 1.726 | 5.000 | 5.734 | 2.026 → 5.032 |
| HN | 1.500+ | 1.086 | 3.750 | 4.092 | 1.002 → 4.008 |
| DN | 500+ | 1.342 | 1.250 | 2.344 | 1.002 → 2.004 |

[21 dải dự kiến](../../../design/capacity-plan.csv) gồm 15 VLAN /22 cho người dùng và voice với 1.002 lease mỗi dải, 3 VLAN 98 quản trị AP và 3 VLAN 153 mở rộng IoT. Mỗi zone IoT giới hạn theo thiết kế 1.000 thiết bị dù /21 còn địa chỉ. Từ 10 zone lên 13 zone tương ứng 13.000 thiết bị. Không cộng Guest, IoT và AP vào số người dùng nội bộ. Mỗi VLAN mới có /64, DIST dùng +2/+3, VIP +1 và fe80::1. policy_vlan là vai trò gốc cần kế thừa. Phải duyệt phân bổ theo phòng ban, mở rộng ACL, trunk, FHRP, relay, DHCP, giám sát và kiểm thử trước triển khai. Chưa áp dụng các dải này vào lab.
