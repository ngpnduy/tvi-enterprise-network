# Host GNS3 WSL2 — 04/12/2026

**Cập nhật 10/12:** [bàn giao module](../docs/host-modules-handoff-2026-12-10.md) và [môi trường](environment.md) là trạng thái hiện hành. Host đã có IOSv router/Linux, lịch 24/7, route management và Mac SSH một thiết bị. Phiên vận hành cap tạm 6 GiB/high 5 GiB/swap 1536 MiB/CPUQuota600% trong `/run`; reboot mất override. Phần ngày 04/12 dưới đây chỉ là lịch sử, không dùng lại wiring/địa chỉ cũ để ghi đè N2-dev hiện tại.

Host đang dùng Ubuntu WSL2 sẵn có, GNS3 server **2.2.61**, QEMU **10.2.1**, uBridge **1.3.3**, VPCS **0.8.3**, Tailscale **1.106.3**. Windows GUI không cần cài để máy thành viên dùng remote client. Thay cho compute VirtualBox không có KVM và bị kernel soft-lockup; VM cũ giữ nguyên ổ đĩa, hiện poweroff. Không đổi BIOS, Hyper-V/VBS hoặc reboot Windows.

## Truy cập

- Main server: **HTTP `100.119.42.5:80`**, client GNS3 **2.2.61**, user `member4`, password nhận riêng. Identity/IP giữ sau khi chuyển; tailscaled của VM cũ đã disable, không chạy hai bản cùng identity.
- Project **`N2-dev`**: PC1 console **`100.119.42.5:5000`**, PC2 **`100.119.42.5:5002`**. Hai VPCS đang chạy, đã lưu hostname, chưa gán IP và chưa nối switch.
- **MGMT-CLOUD** đã nối **LAB-ACC01 Gi2/0**, qua TAP `tvi-mgmt-tap` vào bridge `tvi-mgmt0`; không nối NIC vật lý, chưa cấp IPv4/global IPv6 cho lab hoặc advertise management route. Người 2 cấu hình VLAN 99. AUTO01 `.20` giữ chỗ, chưa gán máy.
- Đã import IOSvL2 2020 khớp registry, boot cả ba switch: LAB-DIST01 console5005, LAB-DIST02 console5007, LAB-ACC01 console5009. Template dùng 16 e1000, **1024 MiB/1 vCPU** mỗi switch; tăng từ recipe 768 MiB theo hướng dẫn lab và đã kiểm tra thực tế. [Bàn giao hiện tại](../docs/member2-host-handoff.md).
- API/console chỉ nhận từ loopback hoặc Tailscale. Input filter riêng `inet tvi_gns3_wsl` cho TCP 80 và 5000–5099 trên tailnet, không sửa forwarding của mạng mô phỏng. Không mở SSH Linux qua tailnet. SSH thiết bị là bước riêng, chưa PASS.

## Bật / dừng

Từ thư mục repo trên Windows:

```powershell
powershell -NoProfile -File lab/scripts/start-gns3-host.ps1
```

Launcher chạy WSL ẩn và giữ một client sống vì systemd service một mình không giữ WSL hoạt động. Shortcut `TVI GNS3 Host.lnk` nằm trong Startup của tài khoản hiện tại. Đã thử launcher chạy lại không tạo phiên mới; chưa thử đăng xuất/đăng nhập Windows. Máy phải bật, đã đăng nhập và không sleep; lịch host vẫn chờ owner chốt.

Sau khi thành viên lưu config, dừng node, export và đóng project, dừng riêng dịch vụ:

```powershell
wsl -d Ubuntu -u root --exec systemctl stop tvi-gns3
```

Không `wsl --shutdown` hoặc xóa distro Ubuntu: distro này còn công việc khác. Không khởi động tailscaled trên VM cũ khi WSL đang giữ IP trên.

## Bố trí và giới hạn

- User dịch vụ `tvi-gns3` (không login), thuộc group `kvm`. Python venv riêng `/opt/tvi-gns3/venv`; không cài GNS3 vào Python nghiên cứu.
- Data `/var/lib/tvi-gns3/{projects,images}` nằm trong ext4.vhdx của Ubuntu trên C:. Dung lượng bên trong WSL là dung lượng ảo; theo dõi **free vật lý C:** trước khi thêm image.
- Service `tvi-gns3`: CPUQuota 400%, MemoryMax 4 GiB, MemorySwapMax 1 GiB. Đây là giới hạn cho GNS3 và các emulator con, không phải chỉnh giới hạn toàn WSL.
- Chạy module theo lượt. KVM canary 768 MiB/16 e1000 đã boot, nhưng không dùng mức RSS của bootsector 512 byte để suy ra RAM/CPU của IOSvL2 thật. Ba switch được cấp tổng 3 GiB RAM; số đo thực tế idle của toàn GNS3 service khoảng 1.5 GiB trước recovery, không phải benchmark khi chạy traffic. Ngân sách full lab 30 GiB chưa đạt.
- API config `/etc/tvi-gns3/server.conf` mode 0640, root:service; controller state `/etc/tvi-gns3/gns3_controller.conf` mode 0640, service-owned để lưu template, được tạo trước khi GNS3 khởi động. Password và bản backup identity ở local private runtime; không đưa vào Git/bundle. File chia sẻ riêng cho Người 2 chỉ chứa API credentials: `lab/runtime/canary/member2-api-access-private.txt`.

## Bằng chứng đã chạy

1. [KVM/QEMU, API, console](../tests/evidence/host/wsl-gns3-host-2026-12-04.json): QEMU do UID dịch vụ chạy, mở `/dev/kvm`, `anon_inode:kvm-vm`/vCPU; serial nhận `TVI_KVM_QEMU_READY`. GNS3 2.2.61, API 401/200 và `show ip` PC1/PC2 qua IP Tailscale đạt self-test.
2. [Recovery](../tests/evidence/host/wsl-recovery-2026-12-04.json): import export VPCS cũ, đúng hai IP đã lưu, ping 3/3; export mới rồi reimport lại, ping 3/3. Hai recovery project đã đóng. Export `N2-dev-preimage` chỉ có VPCS/Cloud/chú thích chờ image.
3. [Restart dịch vụ](../tests/evidence/host/wsl-service-restart-2026-12-04.json): restart GNS3 và Tailscale, project/cấu hình và `100.119.42.5` được giữ. Không phải test reboot Windows.

Đây là self-test trên host. Người 2 vẫn cần mở project/console từ máy họ; Người 5 cần SSH/Netmiko thật sau khi có switch và đường management. Cả ba IOSvL2 đã boot và switch export/reimport đã kiểm tra thêm ở phần sau. Switching features và remote device SSH chưa được nghiệm thu.

## Tiếp tục cấu hình với image đã import

1. Image IOSvL2 2020 đã tải, khớp MD5/size registry và được cài read-only; template và ba node có thật. [Image provenance](../tests/evidence/host/iosvl2-image-2026-12-04.json). Vendor base image và export chứa disk overlay chỉ lưu private runtime, không vào Git/bundle.
2. Cả ba node đã boot KVM và có 16 interface. Cloud TAP đã nối đúng Gi2/0. Người 2 nối uplink/PC theo lab map và cấu hình VLAN99/switching/SSH. Hostname IOS vẫn mặc định Switch, không phải tên node GUI.
3. Chốt máy sở hữu AUTO01 và IP dành cho bridge/subnet-router trước khi gán địa chỉ hoặc advertise management route; không tự dùng `.20` làm gateway hoặc gán cho host.
4. [Actual switch recovery](../tests/evidence/host/iosvl2-recovery-2026-12-04.json): export `lab/runtime/image-acquisition/N2-dev-IOSvL2-2026-12-04.gns3project` không kèm base image; reimport `N2-restore-check`, boot LAB-ACC01 và so khớp startup-config đã lưu. Recovery project đóng; N2-dev được bật lại. Khi restore cần đúng base image SHA-256 nêu trong evidence.
5. Người 2 xác nhận console từ máy họ; Người 5 chạy read-only Netmiko từ Mac sau khi management/SSH sẵn sàng. Full remote-device recovery vẫn pending.

## Khôi phục VM cũ nếu cần

Backup private `lab/runtime/canary/wsl-migration-private.tar.gz` và state record còn giữ; các VDI cũ không bị xóa. Dừng `tvi-gns3` và `tailscaled` trên WSL **trước** khi bật VM cũ. Sau đó dùng maintenance SSH localhost18022, bật lại `gns3` và enable/start `tailscaled`. VM cũ không có KVM và từng soft-lockup nên chỉ là phương án phục hồi cấu hình/endpoint, không phải host switch đạt yêu cầu.

Nguồn cài đặt: [GNS3 Linux](https://docs.gns3.com/docs/getting-started/installation/linux), [cấu hình server](https://docs.gns3.com/docs/using-gns3/administration/gns3-server-configuration-file), [uBridge v1.3.3](https://github.com/GNS3/ubridge/releases/tag/v1.3.3). Public scripts không chứa credentials; activation yêu cầu config và state private đã được chuẩn bị.
