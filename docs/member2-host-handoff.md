# Bàn giao host cho Người 2 — 04/12/2026

**Xem [bổ sung 19/12](member2-followup-2026-12-19.md):** peer console lịch sử đã đối chiếu; có Wireless, T09/restore canary và N2 backup/reimport; RA Guard còn giới hạn image. Các ghi chú 04/12 bên dưới là lịch sử, không dùng thay trạng thái mới.

**Cập nhật 10/12/2026:** xem [bàn giao module mới](host-modules-handoff-2026-12-10.md): đã có IOSv router, Linux/client, bộ image vEOS/Aboot và console riêng. API vẫn `100.119.42.5:80`, GNS3 2.2.61; password API đã đổi, nhận riêng. Lịch host 24/7 khi cắm điện. Phần 04/12 bên dưới là lịch sử. Không Start All `N2-dev` cùng các module khác trên laptop 16 GiB.

**Đã có IOSvL2 và cả ba switch đã boot bằng KVM. Người 2 có thể vào cấu hình/test LAN.** GNS3 2.2.61 chạy WSL2; endpoint và API credentials giữ nguyên. Các phép thử dưới đây là trên host, chưa phải xác nhận đăng nhập/console từ máy Người 2.

| Thông tin | Giá trị |
|---|---|
| GNS3 main server | **HTTP `100.119.42.5:80`**, qua Tailscale |
| GNS3 client/server | **2.2.61** |
| User API | `member4`; password nhận riêng, không phải password SSH thiết bị |
| Project | **`N2-dev`** |
| LAB-DIST01 telnet console | **`100.119.42.5:5005`** |
| LAB-DIST02 telnet console | **`100.119.42.5:5007`** |
| LAB-ACC01 telnet console | **`100.119.42.5:5009`** |
| PC1 / PC2 telnet console | **`100.119.42.5:5000` / `100.119.42.5:5002`** |
| Image | `vios_l2-adventerprisek9-m.ssa.high_iron_20200929.qcow2`, IOS 15.2(20200924:215240) |
| Template đã import | `Cisco IOSvL2 2020 - 16 ports - 1 GiB`: **16 e1000**, 1 vCPU, 1024 MiB mỗi switch, virtio disk, KVM |
| Cloud quản trị | **MGMT-CLOUD → LAB-ACC01 Gi2/0**, adapter 8, đã đối chiếu tên interface trong IOS |

File image 90,409,984 byte được tải từ mirror cộng đồng; MD5 `99ecab32de12410c533e6abd4e9710aa` khớp registry GNS3, SHA-256 `24c79d9cc59a40d44bca3bb47f9ecc3020429fc20f6950011d9cf045882c5deb`. [Nguồn/checksum/template](../tests/evidence/host/iosvl2-image-2026-12-04.json). Kiểm tra hash xác nhận file identity, không phải xác nhận quyền phân phối của mirror.

## Người 2 vào làm

1. Cài GNS3 client 2.2.61, bật Tailscale và chọn remote main server HTTP `100.119.42.5:80`; dùng API credentials host owner đã gửi riêng. Mở **N2-dev**.
2. Mở console một switch, chạy `show version`. Cả ba switch đã kiểm tra ra 16 GigabitEthernet interfaces. Hostname trong IOS vẫn là **Switch** mặc định; tên LAB-* là nhãn node GNS3, Người 2 đặt hostname khi cấu hình.
3. Nối các uplink giữa ba switch và PC theo link map/phương án lab mẫu của Người 2; hiện chỉ có link Cloud→Gi2/0 được nối theo yêu cầu đã nhận. Các VLAN, trunk, LACP, STP, FHRP và device SSH chưa được host owner cấu hình.
4. Cấu hình **Gi2/0 vào VLAN 99** theo thiết kế. Cloud dùng TAP `tvi-mgmt-tap` vào bridge cô lập `tvi-mgmt0`, không nối NIC vật lý. Bridge chưa có IPv4/global IPv6 cho lab và chưa advertise management route.

AUTO01 `10.10.1.20/25` vẫn giữ chỗ, chưa gán vì chưa rõ máy sở hữu trong D18. Người 1 chốt thiết bị và địa chỉ dành cho đầu subnet-router trước khi triển khai đường Mac→management IP. Việc này không chặn lab VLAN/STP/FHRP độc lập của Người 2.

## Đã kiểm tra / còn chờ

- **Đạt trên host:** checksum image; boot thật cả ba switch bằng QEMU/KVM; `show version`, 16 interface; Cloud đúng Gi2/0; lưu default startup-config; export/reimport LAB-ACC01 boot và startup-config khớp; template còn sau restart GNS3.
- **Chờ Người 2:** đăng nhập/project/console từ máy họ, cấu hình và evidence VLAN/trunk/LACP/STP/FHRP IPv4/IPv6, SSH trên switch. Boot PASS không phải feature PASS.
- **Chờ Người 5:** SSH/Netmiko thật từ Mac khi có management path; inventory chuẩn duy nhất do Người 5 giữ.

[Boot ACC01](../tests/evidence/host/lab-acc01-boot-2026-12-04.json), [DIST01](../tests/evidence/host/lab-dist01-boot-2026-12-04.json), [DIST02](../tests/evidence/host/lab-dist02-boot-2026-12-04.json), [Cloud](../tests/evidence/host/management-cloud-2026-12-04.json), [khôi phục switch](../tests/evidence/host/iosvl2-recovery-2026-12-04.json).

API/console chỉ nhận loopback/Tailscale TCP 80 và 5000–5099. GNS3 2.x shared server không có project isolation; dùng N2-dev cho Người 2, bản tích hợp do Người 4 quản lý. Host cần Windows bật/đăng nhập và không sleep; lịch cụ thể chờ owner chốt. Password API giữ trong file local private `lab/runtime/canary/member2-api-access-private.txt`, không vào Git/bundle. [Runbook host](../lab/wsl-host-runbook.md).

