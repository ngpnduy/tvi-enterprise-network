# Bàn giao host và module — 10/12/2026

**Cập nhật sau khôi phục:** [snapshot](../tests/evidence/host/host-restored-2026-12-10.json) ghi 27/27 node `N2-dev`, API và SSH HQ phản hồi. Các module mới dừng để chạy theo lượt. Phiên host dùng cap tạm max 6 GiB/high 5 GiB/swap 1536 MiB/CPUQuota600% trong `/run`; reboot mất override. Bảng số đo và các đoạn mô tả chuẩn bị dưới đây là snapshot rạng sáng cùng ngày, khi cap còn 4 GiB.

Đã pull `main` đến `c9529d6`, giữ các thay đổi local và sao lưu project trước khi dựng module mới. Không sửa `N2-dev` hoặc project `M2-OSPF-Test` của thành viên khác. Lịch host: **24/7** theo xác nhận của owner; đã đặt không sleep khi cắm điện. Laptop cần cắm điện, có mạng và đăng nhập Windows.

## Vào host

- Tailscale: **`100.119.42.5`**, GNS3 server **HTTP port 80**, client **2.2.61**.
- Tắt local server trong client, chọn remote server trên, nhập tài khoản/mật khẩu nhận riêng. Mật khẩu API đã đổi ngày 10/12; cập nhật lại credential cũ.
- Mở đúng project dưới đây, Start node rồi bấm **Console**. Console mới dùng TCP **5060–5080**, cùng IP Tailscale. Có thể dùng `telnet 100.119.42.5 <port>` nếu máy đã cài Telnet client.
- Dùng một module mỗi lượt. Lưu config rồi Stop/Close module trước khi mở module khác. `24/7` là lịch host, không có nghĩa bật mọi node cùng lúc.
- Linux đăng nhập `labadmin`, mật khẩu gửi riêng. Chỉ xác minh console cho các node mới; chưa có nghiệm thu SSH từ Mac tới các node này.

## Project và console

| Project | Node | Port console |
|---|---|---:|
| `M4-OSPF-ready` | `LAB-OSPF-R01`, `LAB-OSPF-R02` | 5060, 5062 |
| `M4-WAN-ready` | `TVI-ISPA-R01`, `TVI-HQ-EDGE01`, `TVI-HN-EDGE01` | 5064, 5066, 5068 |
| `M4-services-ready` | `TVI-HQ-SRV01`, `LAB-DHCP-DNS-CLIENT` | 5070, 5072 |
| `M4-DC-2leaf-ready` | `TVI-HQ-LEAF01`, `TVI-HQ-LEAF02` | 5074, 5076 |
| `M4-DC-2leaf-ready` | `TVI-HQ-DCHOST01`, `TVI-HQ-DCHOST02` | 5078, 5080 |

OSPF: hai router nối Gi0/0. WAN: ISP Gi0/0 nối HQ EDGE Gi0/0; ISP Gi0/1 nối HN EDGE Gi0/0. DC: leaf nối Ethernet1, mỗi DCHOST nối Ethernet4 của leaf tương ứng, đúng PoC trong `lab/modules/dc/README.md`. Management1 của leaf để trống khi chạy độc lập.

Linux server và client có một NIC `lab0`, đang nối trực tiếp và chưa gán IP. Thành viên cấu hình tiếp địa chỉ, DHCP/DNS và topology/relay đúng design. VLAN 70 là subnet server tĩnh, không lấy làm DHCP pool cho client doanh nghiệp. Bộ địa chỉ SRV01/SRV02 vẫn theo D18 và IP plan canonical; host prep không thay allocation hoặc inventory của Người 5.

## Image và kết quả

| Loại | Image / template | Tài nguyên mỗi node | Đã kiểm tra |
|---|---|---|---|
| Router IOSv | `vios-adventerprisek9-m.spa.159-3.m6.qcow2`, IOS **15.9(3)M6** | 768 MiB, 1 vCPU, 6 e1000 | 5 router boot/console, `show version`, Gi0/0–Gi0/5 |
| Linux | `ubuntu-noble-20261017.qcow2`, guest **Ubuntu 24.04.5 LTS** | 1024 MiB, 1 vCPU, 1 virtio NIC | Cả server/client login console; cloud-init done; `dig`, `dhclient`, nâng cấp `jq` từ ISO offline |
| DC | `veos-4.29.2F-community.qcow2` (phiên bản theo nhãn nguồn) + `Aboot-veos-community.iso` (**Aboot 8.0.1**) | 2048 MiB, 2 vCPU, 6 e1000, disk IDE | Đã vào Aboot/kernel. Chưa có lượt nghiệm thu hai leaf hoàn tất: **BLOCKED CAP-RAM** |
| Switch hiện có | IOSvL2 2020, template 16 e1000 | 1024 MiB, 1 vCPU | Giữ nguyên image/template đang dùng; không chạy lại campus trong lượt này |

IOSv tải từ mirror cộng đồng, MD5/size khớp [registry GNS3](https://raw.githubusercontent.com/GNS3/gns3-registry/master/appliances/cisco-iosv.gns3a). Ubuntu khớp SHA256 từ [Ubuntu cloud images](https://cloud-images.ubuntu.com/noble/current/SHA256SUMS). vEOS/Aboot từ [danh sách mirror cộng đồng](https://github.com/hegdepavankumar/Cisco-Images-for-GNS3-and-EVE-NG), lưu hash riêng; không có đối chiếu checksum vendor cho bộ chuyển đổi này. Chi tiết file/hash/template ID: [image và project](../tests/evidence/host/host-modules-prepared-2026-12-10.json).

Chưa áp OSPF/BGP/IPsec/EVPN hoặc cấu hình dịch vụ HA. Boot image không thay cho các kiểm thử F2–F8/T06/T07/T11 của Người 3.

## Cài phần mềm Linux

Hai Linux node có ISO chứa **131 gói Ubuntu Noble** và dependency, tải bằng APT kiểm tra chữ ký kho Ubuntu. Đã cài công cụ DHCP/DNS, curl, OpenSSH và thử nâng cấp `jq` thật. Kho còn có Kea DHCP4/control agent, BIND9, chrony và rsyslog để người cấu hình cài tiếp. Các dịch vụ này chưa được triển khai/nghiệm thu.

Trong console Linux:

```sh
sudo mkdir -p /mnt/tvi-media
mountpoint -q /mnt/tvi-media || sudo mount -o ro /dev/sr0 /mnt/tvi-media
sudo apt-get -o Dir::Etc::sourcelist=/etc/apt/tvi-offline.list -o Dir::Etc::sourceparts=- update
sudo apt-get -o Dir::Etc::sourcelist=/etc/apt/tvi-offline.list -o Dir::Etc::sourceparts=- install <ten-goi-trong-ISO>
```

Node chưa có Internet hoặc đường NAT cài gói. Auto-review đã từ chối tạo NAT và DHCP/DNS host chạy persistent vì thay đổi mạng lâu dài chưa được phê duyệt cụ thể. Phương án offline hoàn thành kiểm tra cài gói mà không thay đổi mạng host. Việc DHCP/DNS hoạt động qua mạng lab vẫn do thành viên cấu hình và test sau.

## RAM và lịch chạy

| Module đo riêng | RAM guest cấu hình | Peak toàn GNS3 service đo được | Kết quả |
|---|---:|---:|---|
| OSPF, 2 IOSv | 1536 MiB | 880.9 MiB | PASS boot/console |
| WAN, 3 IOSv | 2304 MiB | 1145.7 MiB | PASS boot/console |
| Services, 2 Linux | 2048 MiB | 1615.9 MiB | PASS console/cài gói offline |
| DC, 2 vEOS + 2 VPCS | 4096 MiB + VPCS | Lượt đầu 2884.4 MiB mới có 1 leaf | BLOCKED CAP-RAM |

Đây là số đo boot/idle và cài gói, chưa phải tải protocol hoặc traffic. Cap service hiện tại 4 GiB RAM, 1 GiB swap, CPUQuota400%. Một vEOS từng đạt khoảng 2 GiB RSS, cộng file cache khiến Windows chỉ còn khoảng 1.3 GiB. Bộ theo dõi đã dừng riêng module DC khi RAM trống dưới 1400 MiB. Thu hồi file cache riêng của cgroup giảm cache nhưng chưa giải quyết đủ bộ nhớ cho cặp leaf.

**CAP-RAM — owner host:** cần giải phóng thêm khoảng 3–4 GiB RAM Windows rồi mới thử cặp leaf. Cần đo lại trước khi tạm nâng cap GNS3 cho DC; không bật cùng campus/WAN/services. Không tự đóng ứng dụng có công việc của owner. Chưa có evidence hai leaf cùng boot hoàn tất hoặc EVPN F8.

## Backup, trạng thái và evidence

Backup trước mọi module: `lab/runtime/host-prep-2026-12-10/gns3-projects-before-modules.tar.gz`, gồm project/config/disk overlay khi 6 project cũ đã đóng; base image giữ riêng trên host. Đã kiểm tra lại hash và danh sách 180 member. SHA256: `a89f6f064b645015d313fdc047b0507b1bdaefae93569d596b02f727f3c6be20`. Archive private có thể chứa cấu hình thiết bị, không đưa vào Git.

Các module được dừng sau đo để giải phóng RAM; GNS3 và Tailscale vẫn chạy. Không bật lại toàn campus. Port của các node mới nằm ngoài dải campus 5000–5051.

- [Snapshot host/API/Tailscale và backup](../tests/evidence/host/host-modules-final-2026-12-10.json), [115 file project cũ giữ nguyên](../tests/evidence/host/existing-project-preservation-2026-12-10.json)
- [OSPF host test](../tests/evidence/host/ospf-host-readiness-2026-12-10.json), [WAN host test](../tests/evidence/host/wan-host-readiness-2026-12-10.json)
- [Linux server/client và cài gói](../tests/evidence/host/services-host-readiness-2026-12-10.json), [kho offline](../tests/evidence/host/offline-packages-2026-12-10.json)
- [DC host test](../tests/evidence/host/dc-2leaf-host-readiness-2026-12-10.json), [RAM Windows khi thử DC](../tests/evidence/host/windows-dc-memory-2026-12-10.json)
- [SSH từ Mac đã có của Người 5](../tests/evidence/automation/M2_backup_TVI-HQ-DIST01_2026-12-10.md): PASS cho một switch campus, không suy ra SSH các node mới hoặc recovery.

Credential riêng nằm tại `lab/runtime/canary/member2-api-access-private.txt` và `lab/runtime/host-prep-2026-12-10/linux-console-access-private.txt`; chỉ gửi riêng, không đưa vào bundle public. Người 5 tiếp tục quản lý một inventory chuẩn.
