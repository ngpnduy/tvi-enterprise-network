# Môi trường lab — Người 4 quản lý host

**Cập nhật 21/12:** xem [chốt phiên Member4](../docs/member4-session-2026-12-21.md). Hai probe QoS đã nối, đo A/B/C thật nhưng T10 FAIL do baseline loss; NTP/Syslog đã có traffic trên SRV01, NTP chưa đồng bộ. Host dùng override runtime max6 GiB/high5.5 GiB/swap1 GiB/CPU800%; chưa chạy DC cùng module HN/services. Sửa ACL DHCP peer-DIST đang dở và chưa lưu, cần đọc lại running-config trước retest.

**Snapshot 19/12:** bản post-T12 **`N2-T14-post-T12-20261219-1627`** đã có evidence Mac SSH/Netmiko 12/12 và host startup-config 12/12. Đã export/import thêm **`N2-T14-post-T12-T09-20261219-2002`**, UUID `f6f3a0ac-9ec1-4555-8372-2c86280f5703`, chứa T09 mới; khớp 32 node/47 link và startup 19 Cisco (12 campus). Bản mới để đóng, chưa runtime test; sáu ACC thay đổi cần kiểm tra lại. [Biên bản, checksum và backup riêng](../docs/t14-export-import-evidence-2026-12-19.md).

## Bàn giao ngày 10/12/2026

GNS3 **2.2.61** trên Ubuntu WSL2 KVM, Tailscale **`100.119.42.5:80`**. Client dùng cùng bản 2.2.61 và đúng remote controller để thấy template host. Credential gửi riêng. Lịch owner chốt **24/7** khi có điện, mạng, Windows login và không sleep.

| Thành phần | Đã ghi nhận |
|---|---|
| Host | Windows, Intel i5-12450H, 16 GB RAM; WSL 7792 MiB |
| Phần mềm | GNS3 2.2.61, QEMU 10.2.1, uBridge 1.3.3, VPCS 0.8.3, Tailscale 1.106.3 |
| Backend | QEMU UID tvi-gns3, KVM thật; VM VirtualBox cũ tắt |
| Management | Bridge/TAP riêng, IPv4 `10.10.1.20/25`; advertise `10.10.1.0/25` |
| Capacity | Chạy campus/OSPF/services/WAN/DC theo lượt; không bật mọi module cùng lúc |

[Snapshot khôi phục](../tests/evidence/host/host-restored-2026-12-10.json) ghi **27/27 node N2-dev**, cùng PID GNS3 và không có OOM mới trong hai phút quan sát; SSH HQ trả banner. Đây là số đo tại timestamp trong snapshot, không phải kiểm thử lại toàn bộ protocol.

Setup mặc định cap 4 GiB RAM/1 GiB swap. Phiên vận hành tăng **tạm** lên max 6 GiB, high 5 GiB, swap 1536 MiB, CPUQuota600% trong `/run`; reboot làm mất override. Chạm cap cũ đã gây OOM, bật thêm nhiều module gây API/console timeout. Owner kiểm tra giới hạn có hiệu lực trước module lớn.

## Image/template

| Loại | Image / template | Mỗi node | Bằng chứng |
|---|---|---|---|
| **IOSv router** | `vios-adventerprisek9-m.spa.159-3.m6.qcow2`; **Cisco IOSv 15.9(3)M6 - 6 ports - 768 MiB** | 768 MiB, 1 vCPU, 6 e1000 Gi0/0–Gi0/5 | [Template/hash](../tests/evidence/host/iosv-template-check-2026-12-10.json), [boot 3 router WAN](../tests/evidence/host/wan-host-readiness-2026-12-10.json) |
| IOSvL2 2020 | `vios_l2-adventerprisek9-m.ssa.high_iron_20200929.qcow2`; Cisco IOSvL2 2020 - 16 ports - 1 GiB | 1024 MiB, 1 vCPU, 16 e1000 | [Image](../tests/evidence/host/iosvl2-image-2026-12-04.json), [boot](../tests/evidence/host/lab-acc01-boot-2026-12-04.json) |
| Linux | `ubuntu-noble-20261017.qcow2`, Ubuntu 24.04.5 LTS | 1024 MiB, 1 vCPU, 1 virtio NIC | [Console, dig/dhclient và cài gói offline](../tests/evidence/host/services-host-readiness-2026-12-10.json) |
| vEOS/Aboot | Nhãn nguồn vEOS 4.29.2F; Aboot 8.0.1 xuất hiện trên console | 2048 MiB, 2 vCPU, 6 e1000, IDE | [Bị dừng do RAM](../tests/evidence/host/dc-2leaf-host-readiness-2026-12-10.json); [F7 và F8 đạt với hai Leaf ngày 20/12](../tests/evidence/dc/F8_two_leaf_2026-12-20.txt), chưa chạy bốn vEOS |
| VPCS | 0.8.3 | Nhẹ, không cấp RAM QEMU | [Tạo/save/export/reimport/ping](../tests/evidence/host/wsl-recovery-2026-12-04.json) |

IOSv template ID `a5d0232e-2650-4be6-a1b8-faa07b2b40d6`. IOSv/IOSvL2 từ mirror cộng đồng khớp MD5/size registry; Ubuntu khớp SHA256 chính thức. vEOS/Aboot chỉ có hash/provenance riêng, chưa đối chiếu checksum vendor. [Recipe/metadata](templates/README.md) không chứa image.

## Tài nguyên từng module

| Module độc lập | Guest RAM | Peak toàn GNS3 service | Kết quả |
|---|---:|---:|---|
| OSPF: 2 IOSv | 1536 MiB | 880.9 MiB | Boot/console PASS |
| WAN: 3 IOSv | 2304 MiB | 1145.7 MiB | Boot/console PASS |
| Services: 2 Linux | 2048 MiB | 1615.9 MiB | Console/cài gói offline PASS |
| DC: 2 Leaf + 2 VPCS | 4096 MiB + VPCS | Chưa đo peak ngày 20/12 | [F8 PASS và 20 cặp ICMP qua VXLAN](../tests/evidence/dc/F8_two_leaf_2026-12-20.txt) |

Các số đo peak trên là khi boot/idle hoặc cài gói. Chưa đo peak khi truyền tải. Linux có ISO 131 gói Ubuntu Noble, không có NAT Internet riêng. Full service HA chưa triển khai. [Project/node/console và cài offline](../docs/host-modules-handoff-2026-12-10.md).

## Bàn giao và recovery

- Người 4 giữ host/image/tài nguyên; Người 2 switching/SSH; Người 3 WAN/DC; Người 5 inventory duy nhất và automation.
- [Mac SSH/Netmiko một switch](../tests/evidence/automation/M2_backup_TVI-HQ-DIST01_2026-12-10.md) đã PASS; không suy ra mọi node/provision/recovery.
- [IOSvL2 saved-config export/reimport](../tests/evidence/host/iosvl2-recovery-2026-12-04.json) đạt phạm vi host; recovery qua SSH từ Mac còn chờ.
- [Đối chiếu backup trước module](../tests/evidence/host/existing-project-preservation-2026-12-10.json) xác nhận 115 file cũ giữ nguyên tại lúc đo. Base image giữ riêng.
- [Runbook](wsl-host-runbook.md), [bàn giao Người 2](../docs/member2-host-handoff.md), [bốn deliverable Người 4](../docs/member4-handoff.md).
- Snapshot storage gần nhất lưu trong repo là [04/12](../tests/evidence/host/host-preflight-2026-12-04.json); không dùng số đo cũ làm capacity hiện tại. Ngân sách 30 GiB chưa xác nhận đạt.

## Máy automation — snapshot Người 5 ngày 02/12

macOS 26.6.2 arm64, Python 3.14.0, Netmiko 4.8.0, PyYAML 6.0.4; import và pip check PASS. SSH/Netmiko lúc đo 02/12 là NOT_RUN; kết quả một thiết bị cập nhật trong [milestone 10/12](../tests/evidence/automation/M2_backup_TVI-HQ-DIST01_2026-12-10.md).
