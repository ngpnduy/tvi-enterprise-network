# TVI-Final-Integrated: tắt HTTP ở 6 switch còn lại, T03 IPv6 tại ĐN, rà hardening (Người 2, 21/12/2026)

Làm lúc 12:40–13:10 trên `TVI-Final-Integrated`, nối tiếp [Final_HN-HQ](Final_HN-HQ_2026-12-21.md). Chỉ bật cụm ĐN (DIST01–02, ACC01–02, PC10, PC20, PC30) và 4 switch HQ. Output gốc ở `danang/final_*.txt` và `hq/final_*.txt`.

## Tắt HTTP không mã hóa: đủ 12/12

Làm theo [http-off.cfg](../../../lab/modules/lan/http-off.cfg). Chỉ `write memory` khi `ip http` chỉ còn `ip http secure-server` và `show ip ssh` báo `SSH Enabled - version 2.0`.

| Switch | Sau `no ip http server` | SSH | Đã lưu |
|---|---|---|---|
| HQ-DIST02, HQ-ACC02 | chỉ còn `ip http secure-server` | v2 bật | `[OK]` |
| DN-DIST01, DN-DIST02, DN-ACC01, DN-ACC02 | chỉ còn `ip http secure-server` | v2 bật | `[OK]` |

Cộng với 6 switch ở lượt sáng, cả 12 switch campus đã tắt HTTP.

## Rà hardening theo tr. 23 (8 switch HQ, ĐN)

| Mục | Kết quả |
|---|---|
| Telnet | `line vty 0 4` chỉ có `transport input ssh` ở cả 8 switch |
| HTTP / HTTPS | chỉ còn `ip http secure-server` |
| SSH | `ip ssh version 2` |
| SNMPv1/v2c | Không có dòng `snmp-server` nào, nên không có community v1/v2c |
| SNMPv3 | Chưa cấu hình, vẫn chờ thiết kế của Người 5 |
| Cổng thừa VLAN 999 | 70 cổng ở VLAN 999, tất cả `disabled` |

Còn thiếu trong checklist: chỉ SNMPv3.

## T03 IPv6 tại ĐN: lỗi lặp lại giống HQ và HN

| Bước | IPv6 PC10 → PC20 (`2001:db8:30:20::11`) |
|---|---|
| Đủ hai DIST | 10/10. DIST01 forwarded 0, DIST02 forwarded +19 |
| Tắt SVI 10, 20 trên DIST02 | 0/10. DIST01 vẫn MASTER VRRP, forwarded vẫn 0 |
| Thử `vrrp 10 address-family ipv6` shutdown/no shutdown trên DIST01 | 0/8, không đổi |
| Bật lại SVI trên DIST02 | Ping thông lại |

Trong lúc DIST02 tắt, ACL `TVI-CORP-IN-V6` trên SVI Vlan10 của DIST01 có dòng permit `2001:DB8:30:20::/64` không tăng match nào, nên gói ping không vào được L3 của DIST01. Lỗi không do ACL. Kết quả khớp với [T03 ngày 15/12](T03_FHRP_2026-12-15.md): trên IOSvL2, MASTER không định tuyến gói IPv6 gửi tới MAC ảo, cả ba site đều vậy. Không sửa cấu hình. Running config đã trở về như trước khi thử.

Muốn có IPv6 dự phòng thật thì phải đổi thiết kế D11: dùng `standby use-bia` (đã thử ngày 15/12, mất khoảng 26 gói khi chuyển) hoặc RA `router-preference`. Việc này chờ nhóm quyết định.
