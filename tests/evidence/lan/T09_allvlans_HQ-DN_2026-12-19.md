# T09 mở rộng ở HQ và Đà Nẵng: ACC01 + ACC02 (Người 2, 19/12/2026)

Làm trên `N2-dev` lúc 17:01–17:16, sau khi Duy làm xong và không còn project nào mở. Mỗi lần chỉ chạy một site, bật theo đợt 2–3 node cách nhau 30 giây. Cách làm giống [HN](T09_allvlans_HN_2026-12-19.md). Output gốc ở `hq/` và `danang/` (`t09all_before.txt`, `t09all_push.txt`, `t09all_test.txt`).

Trước khi đổi, em so cấu hình đang chạy với repo. Cả 8 switch có running-config trùng startup-config. Ở HQ (DIST02, ACC01, ACC02) và cả 4 switch ĐN có thêm `logging host`, `ntp server` 10.10.2.11/12 và banner, do Duy thêm chiều 19/12. Em giữ nguyên các dòng này. File ACC xuất ra đã có chúng, còn file DIST thì Duy tự cập nhật.

## Cấu hình sau khi đổi (đã `write memory`)

| | HQ | ĐN |
|---|---|---|
| DHCP snooping | 10, 20, 30, 40, 50, 60, 150 | 10, 20, 30, 40, 50, 60, 150, 151, 152 |
| DAI | 10 | 10 |
| Port security (2 MAC, `restrict`) | ACC01 và ACC02, Gi1/0–1/2 | ACC01 và ACC02, Gi1/0–1/2 |
| ARP ACL cho IP tĩnh | Không có (chưa có máy tĩnh nào được duyệt) | Không có |

## Phép thử

| Site | Bước | Kết quả |
|---|---|---|
| HQ | PC10 (VLAN 10) xin DHCP | Nhận `10.10.20.21`, ping gateway 5/5, ping SRV01 5/5. Binding đúng Gi1/0, DAI forward 9, drop 0 |
| HQ | PC10 tự đặt `10.10.20.50` | Không tới gateway, DAI drop 6 |
| HQ | PC10 xin lại DHCP | Ping gateway 3/3 |
| HQ | PC20 (VLAN 20) và PC30 (VLAN 30) thử xin DHCP | `Can't find dhcp server`. Hai máy giữ IP tĩnh cũ, ping gateway 3/3 |
| ĐN | PC20 (VLAN 20, chỉ có snooping) | Ping gateway 5/5 |
| ĐN | PC10 (VLAN 10) tự đặt `10.30.15.50` | Không tới gateway, DAI drop 6 |
| Cả hai | Port security | Không có vi phạm |

## Vì sao VLAN 20, 30 chưa xin được DHCP

Trên DIST của cả ba site, chỉ `interface Vlan10` có `ip helper-address 10.10.2.11`. Các SVI user khác chưa có relay, nên DHCPDISCOVER từ VLAN 20 hay 30 không tới được SRV01. Lỗi này không do snooping: ở HQ-ACC01, mọi bộ đếm drop của `show ip dhcp snooping statistics detail` đều bằng 0.

Tại HQ và ĐN, chưa VLAN nào ngoài VLAN 10 đạt điều kiện bật DAI. Muốn bật thêm cần:
1. Người 4 tạo scope trên SRV01 cho từng VLAN.
2. Thêm `ip helper-address` trên SVI của DIST01/DIST02 (phần gateway của Người 2), sau khi Người 4 xác nhận scope.
3. Xin lease thật, kiểm tra binding, rồi mới bật DAI cho VLAN đó.

PC20 và PC30 ở HQ vẫn để IP tĩnh `.11` như cũ. Lần thử DHCP không được lưu lại.

## Giới hạn

- ĐN không bật WAN nên PC10 ở ĐN không có lease. Phía cho phép ở ĐN dựa vào kết quả ngày 14/12.
- Port security mới thấy học MAC, chưa thử vượt quá 2 MAC.
