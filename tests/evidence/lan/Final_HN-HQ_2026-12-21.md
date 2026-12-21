# TVI-Final-Integrated: HN-ACC01 SSH, HN-PC20 DAI, tắt HTTP (Người 2, 21/12/2026)

Làm trên `TVI-Final-Integrated` lúc 10:01–10:10, sau khi Người 5 cho phép vào lab. Không bật hay tắt node nào: chỉ làm trên các node đang chạy (cụm HN, HQ-DIST01, HQ-ACC01). Output gốc ở `hanoi/final_*.txt` và `hq/final_*.txt`.

## HN-PC20 và DAI: không cần sửa ACL

Đọc trước khi đổi (`hanoi/final_pc20_read.txt`): PC20 không còn dùng IP tĩnh `10.20.8.4` mà đã nhận DHCP `10.20.8.24/23` từ SRV01 (10.10.2.11), MAC `0050.7966.6804`. Vì MAC và IP đều khác dự kiến nên script dừng, không sửa ARP ACL.

| Kiểm tra | Kết quả |
|---|---|
| PC20 ping gateway 10.20.8.1 | 5/5 |
| PC20 ping SRV01 10.10.2.11 | 3/3 |
| Binding trên HN-ACC01 | `0050.7966.6804 10.20.8.24 VLAN 20 Gi1/1`, loại dhcp-snooping |
| DAI VLAN 20 | Active, DHCP permits 1, ACL permits 0. Bộ đếm drop 28 có từ trước lượt này |
| Port security Gi1/1 | Secure-up, 1 MAC, violation 0 |

PC20 qua DAI nhờ bảng binding DHCP, không cần ngoại lệ tĩnh. Dòng `permit ip host 10.20.8.4 mac host 0050.7966.6805` trong `TVI-STATIC` trên ACC01, ACC02 không còn máy nào dùng. Em giữ nguyên, chờ nhóm quyết định gỡ hay giữ cho máy tĩnh sau này.

## HN-ACC01: tạo lại khóa RSA

Trước: `SSH Disabled`, không có khóa `TVI-HN-ACC01.tvi.lab` mà `ip ssh rsa keypair-name` trỏ tới (chỉ còn khóa `TP-self-signed`).

Đã chạy `crypto key generate rsa general-keys label TVI-HN-ACC01.tvi.lab modulus 2048`. Sau đó `SSH Enabled - version 2.0`. Từ HN-DIST01 `telnet 10.20.1.11 22` nhận banner `SSH-2.0-Cisco-1.25`. Đã `write memory`.

Chưa thử đăng nhập SSH bằng tài khoản vì cần người có mật khẩu gõ trực tiếp.

## Tắt HTTP không mã hóa

Theo [http-off.cfg](../../../lab/modules/lan/http-off.cfg), trên 6/12 switch đang chạy:

| Switch | Sau `no ip http server` | SSH (banner cổng 22) | Đã lưu |
|---|---|---|---|
| HN-DIST01, HN-DIST02, HN-ACC01, HN-ACC02 | chỉ còn `ip http secure-server` | 4/4 `SSH-2.0-Cisco-1.25` | `[OK]`, startup đã kiểm tra |
| HQ-DIST01, HQ-ACC01 | chỉ còn `ip http secure-server` | 2/2 `SSH-2.0-Cisco-1.25` | `[OK]` |

Thử từ DIST01 tới ACC01: cổng 80 `Connection refused` ở cả HN và HQ, cổng 443 ở HN vẫn `Open`.

## Chưa làm

- HTTP trên HQ-DIST02, HQ-ACC02 và 4 switch ĐN: các node này đang tắt.
- T03 IPv6 tại ĐN: cụm ĐN đang tắt.
- Repo chưa cập nhật `configurations/*_startup.cfg`. Bản xuất từ Final có thêm relay, ACL và DHCPv6 của Người 4/Người 5 chưa có trên Git, nên Người 2 không ghi đè. Bản xuất (đã bỏ secret) lưu ở máy Bảo, gửi khi nhóm chốt đợt xuất cấu hình.
- SNMPv3 theo tr. 23: chưa có thiết kế, chờ Người 5.
