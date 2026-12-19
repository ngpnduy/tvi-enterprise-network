# Cấu hình Người 4 — services, security, QoS

**Trạng thái: DRAFT, chưa nạp trên thiết bị lab.** Đã kiểm tra offline ([kết quả](../../tests/evidence/offline/N4_2026-12-19.md)); T07/T08/T10/T15 vẫn phải chạy thật theo [quy trình](../../tests/procedures/N4_services_security_qos_tests.md).

Mọi file trong thư mục này do `configurations/generator/gen_n4.py` sinh từ `design/ip-plan.csv` và `design/access-policy.csv`. Không sửa tay: sửa nguồn rồi chạy lại.

| File | Nội dung |
|---|---|
| `<site>/TVI-*-DIST0x_1_prepare.cfg` | ACL từng zone IPv4/IPv6, relay về SRV01/SRV02, DNS IPv6 (stateless DHCPv6). Chưa lọc gì |
| `<site>/TVI-*-DIST0x_2_apply.cfg` | Gắn ACL vào từng SVI, cuối cùng là VTY |
| `<site>/TVI-*-EDGE0x_1_prepare.cfg` | NAT list, ACL WAN, class/policy QoS. Chưa gắn interface |
| `<site>/TVI-*-EDGE0x_2_apply.cfg` | 2a NAT, 2b ACL WAN, 2c QoS, 2d VTY |
| `<site>/*_rollback.cfg` | Gỡ toàn bộ phần trên |
| `srv01/`, `srv02/` | Kea HA, BIND9 primary/secondary, chrony, rsyslog, nftables và `install.sh` |

## Nạp DIST và EDGE

1. `show users` trên thiết bị: IP đang SSH vào phải thuộc VLAN 99 của một site. Nếu không, bỏ khối VTY ở cuối `2_apply`.
2. `copy running-config flash:pre-n4.cfg`, rồi `reload in 20`. Nếu mất kết nối, thiết bị tự về startup-config cũ.
3. `configure terminal`, dán `1_prepare`. Lần đầu, các dòng `no ... access-list` có thể báo không tìm thấy; bỏ qua. Mọi dòng `% Invalid input` khác phải ghi lại và dừng.
4. Dán `2_apply` **từng khối**, kiểm tra xong mới sang khối sau. DIST: làm VLAN 40 trước.
5. Đạt thì `reload cancel` và `write memory`. Lỗi thì dán `rollback`.

Làm DIST01 và DIST02 của cùng site trong một lượt. IPv6 trên IOSvL2 đi qua DIST02 (xem T03), nên chỉ gắn ACL ở DIST01 thì IPv6 sẽ lọt.

Sau DIST, kiểm tra ngay `show standby brief` và `show vrrp brief`: vai trò Active/Standby phải giữ nguyên.

## Cài SRV01 và SRV02

Trên máy có repo, tạo đoạn dán rồi dán vào console Ubuntu (chạy ở shell thường, không phải root):

```sh
python3 configurations/generator/gen_n4.py --bundle srv01 | pbcopy     # đổi srv02 cho máy kia
```

SRV02 là node mới: Ubuntu 1 vCPU/1024 MiB, hostname `tvi-hq-srv02`, NIC `lab0` nối HQ-ACC02 Gi1/3, địa chỉ `10.10.2.12/25`. Cài gói từ ISO offline như SRV01: `kea-dhcp4-server bind9 chrony rsyslog`; kiểm tra có `nft`.

```sh
cd ~/tvi-n4/srv01 && sudo ./install.sh secrets    # chỉ SRV01
# chép /root/tvi-n4-secrets sang SRV02 (chủ root, thư mục quyền 700), không qua Git
sudo ./install.sh apply                           # SRV01 trước, rồi SRV02
```

`apply` sao lưu file cũ, kiểm tra cú pháp, khởi động lại dịch vụ và tự khôi phục nếu lỗi. Ba điểm cần biết:

- **Lease cũ bị làm mới ở lần cài đầu** vì subnet ID đổi theo quy ước `<octet><VLAN>` (HQ VLAN 10 = 10010). Khi chuyển đổi lần đầu, script dừng Kea và sao lưu cả CSV chính lẫn các tệp phụ vào `leases/` trước khi xóa. Nếu có lỗi khi cài, kiểm tra lại bản sao, trạng thái dịch vụ và lease ở cả hai máy trước khi cấp IP tiếp. Bản sao này không thay thế snapshot toàn máy. Chạy `dhcp -r` lại trên các PC.
- Khi SRV02 chưa chạy, SRV01 chờ khoảng 15 giây rồi tự phục vụ một mình.
- Cấu hình Kea đang chạy trên SRV01 chưa có trong repo. Lưu lại trước khi cài: `sudo cat /etc/kea/kea-dhcp4.conf`.

## Nạp bằng script (khuyên dùng)

`lab/tools/n4_lab.py` bật node, nạp từng file qua console GNS3, dừng ở lỗi CLI đầu tiên, chạy T08 và lưu evidence. Chạy trên máy có Tailscale; mật khẩu API được hỏi lúc chạy và không lưu. Script đi qua console nên không cần `reload in`.

```sh
python3 lab/tools/n4_lab.py status
python3 lab/tools/n4_lab.py push TVI-HQ-DIST01 prepare
python3 lab/tools/n4_lab.py push TVI-HQ-DIST01 apply --only Vlan40
```

Running-config trước khi nạp nằm ở `automation/backups/n4/` (không commit, có hash mật khẩu). Script mới thử với GNS3 giả lập, chưa chạy trên host thật.
