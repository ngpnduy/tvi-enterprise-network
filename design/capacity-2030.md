# Phương án địa chỉ cho 4.000+ người dùng, 10.000+ IoT và 10.000+ người dùng năm 2030 — Người 1

Sinh bởi `design/tools/n1_plan.py` từ `design/ip-plan.csv`. Không sửa tay.

**Nguyên tắc:** giữ nguyên mọi subnet đang chạy trong lab (đã có cấu hình switch, DHCP, ACL). Phần tăng thêm đến 2030 lấy từ khối dự trữ `10.S.128.0/17` của từng site (D08). Nhờ vậy aggregate /16 và /48 quảng bá qua WAN không đổi, BGP và prefix-list của Người 3 không phải sửa.

**Giả định:** đề chỉ cho tổng số. Chia theo site như bảng dưới theo vai trò site; mỗi người dùng một điện thoại IP; khách bằng 25% người dùng; IoT 2030 gấp đôi. Dự phòng 30% (D10) áp lên nhu cầu; .1–.10 mỗi subnet dành cho hạ tầng.

## 1. Nhu cầu và sức chứa hiện tại (2026)

| Site | Người dùng | Cần (+30%) | Sức chứa VLAN 10/20/30 | Điện thoại cần | Sức chứa VLAN 60 | Khách cần | Sức chứa VLAN 40 | IoT | Sức chứa IoT |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| HQ | 1.700 | 2.210 | 1.756 | 2.210 | 2.036 | 553 | 1.012 | 2.000 | 4.072 |
| HN | 1.100 | 1.430 | 1.116 | 1.430 | 1.012 | 358 | 500 | 4.000 | 8.144 |
| DN | 1.200 | 1.560 | 1.372 | 1.560 | 1.012 | 390 | 500 | 4.000 | 8.144 |
| **Tổng** | **4.000** | **5.200** | **4.244** | **5.200** | **4.060** | **1.301** | **2.012** | **10.000** | **20.360** |

Tổng: 4.000 người dùng trên 4.244 địa chỉ; 10.000 IoT trên 20.360 địa chỉ của 10 zone /21, mỗi zone tối đa 1.000 thiết bị (D09). Chỗ chưa đạt:

- HQ: người dùng đủ hiện tại (1.700/1.756) nhưng chưa đủ dự phòng 30%
- HQ: điện thoại đủ hiện tại (1.700/2.036) nhưng chưa đủ dự phòng 30%
- HN: người dùng đủ hiện tại (1.100/1.116) nhưng chưa đủ dự phòng 30%
- HN: điện thoại cần 1.100, subnet hiện có 1.012 — **thiếu ngay**
- DN: người dùng đủ hiện tại (1.200/1.372) nhưng chưa đủ dự phòng 30%
- DN: điện thoại cần 1.200, subnet hiện có 1.012 — **thiếu ngay**

Cách xử lý: bật VLAN mở rộng ở mục 2 cho đúng nhóm đó (thoại thiếu ngay thì bật VLAN 61 trước khi triển khai đủ điện thoại). Không nới subnet đang chạy.

## 2. Mở rộng đến 2030 (10.000+ người dùng)

Mỗi site thêm cùng một bộ VLAN, cấp từ `10.S.128.0/17`. IPv6 theo quy tắc sẵn có `2001:db8:S:<VLAN>::/64`. VLAN 98 `AP_MGMT` là VLAN quản trị AP còn thiếu trong thiết kế wireless (`docs/advanced-design.md`).

| VLAN | Tên | HQ | Hanoi | Da Nang | Địa chỉ dùng được mỗi site |
|---:|---|---|---|---|---:|
| 11 | EXEC_FINANCE_2 | 10.10.128.0/21 | 10.20.128.0/21 | 10.30.128.0/21 | 2.036 |
| 21 | RND_ENGINEERING_2 | 10.10.136.0/21 | 10.20.136.0/21 | 10.30.136.0/21 | 2.036 |
| 31 | LOGISTICS_OPS_2 | 10.10.144.0/21 | 10.20.144.0/21 | 10.30.144.0/21 | 2.036 |
| 61 | VOICE_2 | 10.10.160.0/20 | 10.20.160.0/20 | 10.30.160.0/20 | 4.084 |
| 41 | GUEST_2 | 10.10.152.0/21 | 10.20.152.0/21 | 10.30.152.0/21 | 2.036 |
| 98 | AP_MGMT | 10.10.176.0/24 | 10.20.176.0/24 | 10.30.176.0/24 | 244 |

| Site | Người dùng 2030 | Cần (+30%) | Sức chứa 2026 + mở rộng | Điện thoại cần | Sức chứa thoại | IoT 2030 | Sức chứa IoT (/18) | Còn trống trong /17 |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| HQ | 4.250 | 5.525 | 7.864 | 5.525 | 6.120 | 4.000 | 16.288 | 10.10.177.0/24, 10.10.178.0/23, 10.10.180.0/22 |
| HN | 2.750 | 3.575 | 7.224 | 3.575 | 5.096 | 8.000 | 16.288 | 10.20.177.0/24, 10.20.178.0/23, 10.20.180.0/22 |
| DN | 3.000 | 3.900 | 7.480 | 3.900 | 5.096 | 8.000 | 16.288 | 10.30.177.0/24, 10.30.178.0/23, 10.30.180.0/22 |

Kết luận: đủ cho nhu cầu 2030 kể cả dự phòng 30%, chưa dùng tới các khối còn trống ở cột cuối.

**Khi bật một VLAN mở rộng:** Người 1 thêm vào `gen_design.py`; Người 2 thêm VLAN, trunk và FHRP; Người 4 chạy lại `gen_n4.py` để ACL, DHCP scope và QoS nhận subnet mới (zone CORP/VOICE/GUEST trong `gen_n4.py` đang liệt kê theo VLAN ID). Site mới sau 2030 dùng `10.40.0.0/16` trở đi, cùng quy tắc.

## 3. Kiểm tra T01

- Không có subnet chồng lấn trong `ip-plan.csv`; mọi VLAN nằm trong /16 của site.
- 58 địa chỉ SVI trên 6 DIST trong `configurations/*/TVI-*-DIST0*_startup.cfg` (export từ thiết bị ngày 16/12) khớp `ip-plan.csv`.
