# Lab LAN mẫu N2.1 (Người 2)

Lab này chạy riêng, chỉ để thử image switch và bật SSH cho switch mẫu. Số port, native VLAN 999 và IP VLAN 99 lấy theo nhánh `design-v1-draft` của Người 1 (bản nháp, chưa khóa). Ngày 04/12 config đã dán lên project `N2-dev` (IOSvL2 15.2, host Người 4), không dòng nào lỗi; kết quả xem `tests/evidence/lan/`. IP của VLAN 10 và 20 là địa chỉ tạm, đừng đưa vào bản tích hợp.

## Sơ đồ và dây nối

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
| LAB-DIST01 Gi0/3 | LAB-ACC01 Gi0/0 | Trunk riêng |
| LAB-DIST02 Gi0/3 | LAB-ACC01 Gi0/1 | Trunk riêng |
| LAB-ACC01 Gi1/0 | PC1 | Access VLAN 10 |
| LAB-ACC01 Gi1/1 | PC2 | Access VLAN 20 |
| LAB-ACC01 Gi2/0 | Cloud hoặc máy quản trị do Người 4 nối | Access VLAN 99 (vị trí AUTO01 trong design) |

Đừng gộp Gi0/0 và Gi0/1 của LAB-ACC01 thành một port-channel, vì đầu bên kia là hai switch độc lập.

## Địa chỉ trong lab

| VLAN | VIP | DIST01 | DIST02 | PC |
|---|---|---|---|---|
| 10 | 192.168.10.1 | .2 | .3 | PC1 192.168.10.11/24 |
| 20 | 192.168.20.1 | .2 | .3 | PC2 192.168.20.11/24 |
| 10 (IPv6) | 2001:db8:f0:10::1, fe80::1 | ::2, fe80::2 | ::3, fe80::3 | 2001:db8:f0:10::11/64 |
| 20 (IPv6) | 2001:db8:f0:20::1, fe80::1 | ::2, fe80::2 | ::3, fe80::3 | 2001:db8:f0:20::11/64 |
| 99 (theo draft) | 10.10.1.1 | 10.10.1.2 | 10.10.1.3 | ACC01 10.10.1.11/25, máy quản trị 10.10.1.20/25 |

Trên PC1 (VPCS) gõ như sau, PC2 thì đổi 10 thành 20:

```text
ip 192.168.10.11/24 192.168.10.1
ip 2001:db8:f0:10::11/64
```

## Thứ tự chạy

1. Bật riêng LAB-DIST01, gõ `show version` rồi lưu kết quả. Xong bước này là có "switch mẫu khởi động được" cho mốc 02/12.
2. Image cần tới Gi2/0 trên ACC01 (design còn dùng tới Gi2/3 trên ACC02). Thiếu port thì ghi lại số port image có rồi báo Người 1, đừng tự đổi port map.
3. Dán `LAB-DIST01.cfg`. Dòng nào báo `% Invalid input` thì dừng lại đọc.
4. Dán khối LAB-DIST01 trong `ipv6-a-vrrpv3.txt` để biết sớm image có nhận VRRPv3 IPv6 không. Nếu bị từ chối, chạy lệnh dọn bên dưới rồi chuyển sang `ipv6-b-hsrpv2.txt`. Hai DIST phải dùng cùng một cách.
5. Bật LAB-DIST02, chờ khoảng 30 giây rồi bật LAB-ACC01. Dán config của từng con, kể cả khối IPv6 của LAB-DIST02.
6. Dán `bootstrap-ssh.txt` lần lượt vào ba switch, gõ tay user và mật khẩu. Không lưu mật khẩu vào file.
7. Gõ `write memory` trên cả ba switch. Bỏ bước này thì stop rồi start DIST01 ở phần B sẽ mất config.
8. Kiểm tra và điền kết quả vào `tests/evidence/lan/T02-T03_image-check_2026-12-02.md`.

Lệnh dọn VRRPv3 trước khi chuyển sang HSRPv2 (dòng nào báo không tồn tại thì bỏ qua):

```text
configure terminal
interface Vlan10
 no vrrp 10 address-family ipv6
interface Vlan20
 no vrrp 20 address-family ipv6
exit
no fhrp version vrrp v3
end
```

## Phần lab này chưa làm

- DHCP Snooping, DAI và Port Security để sang N2.4, sau khi Người 4 xác nhận DHCP chạy.
- Native VLAN là 999 và không nằm trong allowed list, theo draft. Trunk chỉ cho qua VLAN 10, 20 và 99, còn draft cho qua tất cả VLAN của site.
- Gi0/2 của DIST để tắt vì là link L3 của Người 1. ACC01 mới tắt Gi0/2 và Gi0/3; lên config chính thức phải shutdown mọi port thừa và đưa vào VLAN 999.
- Chưa có tracking uplink EDGE cho HSRP, vì lab không có EDGE.
- Config không có tài khoản hay mật khẩu; `bootstrap-ssh.txt` chỉ có chỗ trống để gõ tay.

## Khi lệnh chạy khác dự kiến

- Nếu VRRPv3 từ chối dòng `address 2001:...`, gõ `address ?` ngay trong khối đó và ghi lại cú pháp image nhận. Khác cú pháp thì chưa tính là FAIL.
- Nếu `show vrrp` trống, xem SVI đã up/up chưa bằng `show ip interface brief`. SVI cần ít nhất một port đang chạy trong VLAN đó.
- VPCS nhận gateway IPv6 qua RA. Nếu ping IPv6 liên VLAN không thông, ping VIP cùng VLAN trước để biết lỗi do gateway của PC hay do FHRP.
- Gõ `show ipv6` trên VPCS và xem ROUTER LINK-LAYER. PC1 phải là MAC ảo `0000.5e00.020a` (VRRPv3) hoặc `0005.73a0.03f2` (HSRPv2, group 1010); PC2 là `0000.5e00.0214` hoặc `0005.73a0.03fc` (group 1020). Nếu là MAC riêng của DIST01 thì B2 rớt là do gateway của PC, chưa kết luận FHRP lỗi.
- Nối dây trong lúc switch đang chạy thì member LACP có thể kẹt ở `(s)` (suspended), `show lacp neighbor` trống. Gõ `shutdown` rồi `no shutdown` các member trên cả hai DIST là Po1 lên `SU` (gặp ngày 04/12).
- Trong GNS3, đầu bên kia của link QEMU có thể không thấy link down. Khi đó LACP chậm mất tới 90 giây mới loại member, RSTP và HSRP phải chờ hết timer. Ghi đúng thời gian đo được.
