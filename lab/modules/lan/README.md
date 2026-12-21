# Lab LAN mẫu (Người 2)

Lab nhỏ để thử image IOSvL2 trước khi làm LAN 3 site. Port, native VLAN 999 và IP VLAN 99 lấy theo `design-v1-draft`; VLAN 10, 20 dùng IP tạm nên đừng copy sang bản tích hợp. Lab đang chạy trong project `N2-dev` trên host của Người 4, kết quả ở `tests/evidence/lan/`.

## Sơ đồ

```text
        LAB-DIST01 ==== Po1 (2 link LACP) ==== LAB-DIST02
              \                                /
               \---------- LAB-ACC01 ---------/
                            |   |   |
                          PC1  PC2  Cloud (VLAN 99)
```

| Đầu A | Đầu B | Loại |
|---|---|---|
| LAB-DIST01 Gi0/0 | LAB-DIST02 Gi0/0 | Po1 LACP |
| LAB-DIST01 Gi0/1 | LAB-DIST02 Gi0/1 | Po1 LACP |
| LAB-DIST01 Gi0/3 | LAB-ACC01 Gi0/0 | Trunk |
| LAB-DIST02 Gi0/3 | LAB-ACC01 Gi0/1 | Trunk |
| LAB-ACC01 Gi1/0 | PC1 | Access VLAN 10 |
| LAB-ACC01 Gi1/1 | PC2 | Access VLAN 20 |
| LAB-ACC01 Gi2/0 | MGMT-CLOUD | Access VLAN 99 |

ACC01 có hai uplink lên hai DIST khác nhau nên không gộp port-channel, để STP chặn một đường.

## Địa chỉ

| VLAN | VIP | DIST01 | DIST02 | PC |
|---|---|---|---|---|
| 10 | 192.168.10.1 | .2 | .3 | PC1 192.168.10.11/24 |
| 20 | 192.168.20.1 | .2 | .3 | PC2 192.168.20.11/24 |
| 10 (IPv6) | 2001:db8:f0:10::1, fe80::1 | ::2, fe80::2 | ::3, fe80::3 | 2001:db8:f0:10::11/64 |
| 20 (IPv6) | 2001:db8:f0:20::1, fe80::1 | ::2, fe80::2 | ::3, fe80::3 | 2001:db8:f0:20::11/64 |
| 99 | 10.10.1.1 | 10.10.1.2 | 10.10.1.3 | ACC01 10.10.1.11/25 |

Trên VPCS:

```text
ip 192.168.10.11/24 192.168.10.1
ip 2001:db8:f0:10::11/64
```

## Cách dựng

1. Nối dây theo bảng trên trước khi bật switch.
2. Dán `LAB-DIST01.cfg`, `LAB-DIST02.cfg`, `LAB-ACC01.cfg` vào console từng con.
3. Dán khối IPv6 tương ứng trong `ipv6-a-vrrpv3.txt` vào hai DIST.
4. Dán `bootstrap-ssh.txt` vào cả ba switch, user và mật khẩu tự gõ, không lưu vào file.
5. `write memory` trên cả ba switch.

## Chưa làm trong lab này

- DHCP Snooping, DAI, Port Security: để sau khi Người 4 xong DHCP.
- Tracking uplink EDGE cho HSRP: lab chưa có EDGE.
- Trunk chỉ cho qua VLAN 10, 20, 99; config 3 site thật cho qua đủ VLAN của site.

## Lỗi đã gặp

- Nối dây lúc switch đang chạy thì Po1 kẹt ở `SD`, member `(s)`. `shutdown` rồi `no shutdown` hai member trên cả hai DIST là lên `SU`.
- Ping địa chỉ ảo IPv6 `2001:db8:f0:10::1` không trả lời dù VRRP đang Master; PC vẫn đi qua gateway IPv6 bình thường. Chưa tìm ra nguyên nhân.

## Tắt HTTP trên 12 switch campus (20/12/2026)

Cả 12 bản `configurations/*/TVI-*_startup.cfg` đang có `ip http server` và `ip http secure-server`. Checklist trang 23 của đề yêu cầu tắt HTTP, Telnet, SNMPv1/v2c và chỉ dùng SSHv2, HTTPS, SNMPv3. VTY đã chỉ nhận SSH, không có SNMP community, nên chỉ còn HTTP.

- `http-off.cfg`: `no ip http server`. Giữ `ip http secure-server` vì đề cho phép HTTPS.
- `http-off-rollback.cfg`: bật lại `ip http server`.

Chỉ nạp trên project nghiệm thu khi Người 5 cho phép, làm qua console từng switch:

1. Dán `http-off.cfg`.
2. `show running-config | include ^ip http`, phải chỉ còn `ip http secure-server`.
3. Thử SSH vào switch đó vẫn được, rồi `write memory`.
4. Export lại startup và thay bản trong `configurations/`, không sửa tay file export.

Ngày 21/12 đã nạp xong trên `TVI-Final-Integrated` cho cả 12 switch (bằng chứng: `tests/evidence/lan/Final_HN-HQ_2026-12-21.md`, `Final_DN-HQ_2026-12-21.md`). Bản export Final có thêm phần của Người 4 và Người 5 (ip helper, ACL, DHCPv6) chưa có trong Git, nên chưa thay cả file theo bước 4. Thay vào đó, 12 file trong `configurations/` chỉ bỏ đúng dòng `ip http server`, giữ `ip http secure-server`. Khi nhóm export lại toàn bộ thì bản export sẽ thay các file này.

## SNMPv3 và DAI sau quyết định ngày 21/12

D26 chốt triển khai SNMPv3 chỉ đọc. N2 phụ trách 12 switch campus theo từng site, N3 phụ trách 6 EDGE. ISP ngoài phạm vi. Đây là kế hoạch, chưa có kết quả triển khai.

- NMS TVI-HQ-AUTO01 dùng địa chỉ nguồn 10.10.1.20 trên VLAN 99. Chỉ cho phép IP này qua TVI-SNMP-NMS. Nếu máy chạy công cụ dùng IP khác, dừng để xử lý đường quản trị.
- User tvi-nms, group TVI-NMS, view TVI-RO, authPriv SHA và AES-128 theo mẫu IOS. Không cấp quyền ghi. Giữ SNMPv1/v2c tắt.
- Với snmpv3.cfg, thay SITE và hai mật khẩu khác nhau ngay tại console riêng, tắt ghi log phiên. Không ghi bí mật vào Git, chat, ảnh hay bằng chứng. Chạy thử trên một switch HQ trước khi nhân rộng. Chỉ lưu khi đọc được sysName.0 từ NMS và nguồn khác bị từ chối. snmpv3-rollback.cfg dành cho trạng thái ban đầu chưa có SNMP.
- D27 áp dụng riêng cho HN-ACC01 và HN-ACC02. Nếu TVI-STATIC chỉ chứa ngoại lệ cũ, gỡ liên kết filter VLAN 10,20 rồi xóa ARP ACL rỗng. Nếu có thêm ngoại lệ, chỉ xóa dòng cũ. Giữ DAI và DHCP snooping trên các VLAN. Không ghim lease động của PC20.
