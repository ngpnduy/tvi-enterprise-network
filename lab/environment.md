# Môi trường lab — Người 4 quản lý host

## Hiện tại — 10/12/2026, giờ Việt Nam

**IOSv router — đã kiểm tra lại trên server:** template `Cisco IOSv 15.9(3)M6 - 6 ports - 768 MiB`, ID `a5d0232e-2650-4be6-a1b8-faa07b2b40d6`. Image `vios-adventerprisek9-m.spa.159-3.m6.qcow2` đã có trên compute của host, khớp MD5/size registry. Mỗi node: **768 MiB RAM, 1 vCPU, 6 e1000, Gi0/0–Gi0/5**, console Telnet. Thành viên dùng GNS3 **2.2.61**, kết nối remote server **100.119.42.5:80** rồi chọn đúng template này. [Kiểm tra image/template hiện tại](../tests/evidence/host/iosv-template-check-2026-12-10.json); [boot/show version trước đó trên ba router WAN](../tests/evidence/host/wan-host-readiness-2026-12-10.json). Lượt kiểm tra này không bật thêm node. IOSvL2 2020 giữ nguyên.

Lịch host **24/7**, không sleep khi cắm điện. GNS3 **2.2.61**, Tailscale **100.119.42.5:80**, API 401 khi chưa đăng nhập và 200 với credential mới. Password API đã đổi; nhận lại từ file private. Management bridge hiện có `10.10.1.20/25`, quảng bá `10.10.1.0/25` qua Tailscale; không đổi đường quản trị hiện có trong lượt chuẩn bị module.

Đã thêm template **IOSv 15.9(3)M6 (6 e1000/768 MiB)**, **Ubuntu 24.04 (1 virtio/1024 MiB)** và **vEOS 4.29.2F + Aboot 8.0.1 (6 e1000/2048 MiB)**. Hai router OSPF, ba router WAN và hai Linux node đã boot/console thật. Linux có kho gói offline và đã kiểm tra cài gói. **DC hai leaf vẫn BLOCKED CAP-RAM**: lượt thử phải dừng khi RAM Windows trống dưới 1400 MiB; chưa có nghiệm thu hai leaf cùng hoạt động hoặc EVPN.

Project mới tách khỏi `N2-dev` và `M2-OSPF-Test`. Các module dừng sau đo, GNS3/Tailscale vẫn chạy. [Bàn giao hiện tại, console, image và RAM từng module](../docs/host-modules-handoff-2026-12-10.md), [snapshot](../tests/evidence/host/host-modules-final-2026-12-10.json). SSH từ Mac tới một switch campus đã có [evidence Người 5](../tests/evidence/automation/M2_backup_TVI-HQ-DIST01_2026-12-10.md); các nhận xét NOT_RUN ở snapshot cũ dưới đây là lịch sử.

## Snapshot — 04/12/2026, giờ Việt Nam

**Cập nhật IOSvL2:** image 2020 đã tải từ mirror cộng đồng, MD5/size khớp registry; template 16 e1000/1024 MiB/1 vCPU và ba switch đã import, boot KVM với console IOS thật. LAB-DIST01:5005, LAB-DIST02:5007, LAB-ACC01:5009; PC1:5000, PC2:5002. Cloud TAP nối đúng ACC01 Gi2/0, chưa cấu hình VLAN99 hoặc IP management. Đã lưu default startup-config, export/reimport switch và xác nhận template còn sau restart. [Image](../tests/evidence/host/iosvl2-image-2026-12-04.json), [boot](../tests/evidence/host/lab-acc01-boot-2026-12-04.json), [recovery](../tests/evidence/host/iosvl2-recovery-2026-12-04.json), [Cloud](../tests/evidence/host/management-cloud-2026-12-04.json).

Toàn service GNS3 khi ba switch idle trước recovery dùng khoảng 1.5 GiB, cap4 GiB/CPUQuota400%; đây không phải đo traffic/failover. Chưa có IOS feature PASS, peer console hay Mac→device SSH. Các nhận xét image chưa có trong snapshot trước chỉ là lịch sử.

**Đã triển khai GNS3 2.2.61 trên Ubuntu WSL2 có KVM**, giữ Tailscale `100.119.42.5:80` và API credentials. VirtualBox cũ poweroff, tailscaled cũ disable; ổ đĩa và backup private giữ để khôi phục. Không thay Windows security/boot hoặc global WSL settings. [Runbook đang dùng](wsl-host-runbook.md), [bàn giao Người 2](../docs/member2-host-handoff.md).

| Hạng mục | Kết quả hiện tại |
|---|---|
| Backend | Ubuntu 26.04 WSL2, kernel 6.18.33.1-microsoft-standard-WSL2 |
| Phần mềm | GNS3 2.2.61, QEMU 10.2.1, uBridge 1.3.3, VPCS 0.8.3, Tailscale 1.106.3 |
| KVM | QEMU thật chạy UID tvi-gns3/group kvm, 16 e1000/768 MiB, nhận serial marker; kvm-vm/vCPU fds được xác nhận |
| Giới hạn GNS3 | Cgroup riêng CPUQuota 400%, RAM max 4 GiB, swap max 1 GiB; không giới hạn toàn distro |
| RAM thực khi chốt test | WSL 7792 MiB total, 7107 MiB available; QEMU bootsector test RSS khoảng 57 MiB, không suy ra footprint IOSvL2 thật |
| Project Người 2 | N2-dev có ba IOSvL2, PC1/PC2 và Cloud→ACC01 Gi2/0; uplink/PC links và switching config do Người 2 thực hiện |
| Management | TAP tvi-mgmt-tap → bridge tvi-mgmt0 cô lập; chưa có IPv4/global IPv6 lab; AUTO01 .20 chưa gán, chưa advertise subnet route |
| API/console | Self-test API 401/200, PC1/PC2 show ip qua Tailscale PASS; Người 2 cần kiểm tra lại từ máy họ |
| Recovery | VPCS import/export/reimport với IP đã lưu và ping 3/3 PASS; restart GNS3/Tailscale giữ endpoint/project |
| Boot 3 switch | Đã có IOSvL2 2020, ba switch boot KVM đủ 16 cổng; feature review Người 2 còn chờ |
| Chưa nghiệm thu | Switch feature tests, remote peer console, Mac→device SSH và recovery qua SSH, lịch host và full-lab capacity |

Ubuntu ext4.vhdx nằm trên C:, dữ liệu GNS3 ở `/var/lib/tvi-gns3`. Phải tính free vật lý Windows, không lấy con số virtual capacity trong df làm dung lượng có sẵn. [Snapshot Windows mới](../tests/evidence/host/host-preflight-2026-12-04.json). Ngân sách full lab 30 GiB chưa đạt; giữ scope lab nhỏ và đo thêm khi nhận image.

Evidence: [QEMU/API/console](../tests/evidence/host/wsl-gns3-host-2026-12-04.json), [recovery](../tests/evidence/host/wsl-recovery-2026-12-04.json), [service restart](../tests/evidence/host/wsl-service-restart-2026-12-04.json). Host tự lên sau Windows login bằng shortcut Startup riêng; launcher idempotent và đang giữ WSL chạy. Chưa thử Windows logout/reboot; không cam kết host online khi máy sleep.

## Lịch sử trước khi chuyển sang WSL2

Các đoạn dưới là snapshot cũ; trạng thái VM, KVM, login và dung lượng trong đó không đại diện cho host hiện tại.

**Trạng thái: local GNS3/VPCS canary đã chạy; shared host BLOCKED.** Snapshot mới nhất lúc **12:00:26 ngày 03/12/2026, giờ Việt Nam**, sau khi tắt canary an toàn: [JSON evidence](../tests/evidence/host/host-preflight-2026-12-03.json). Snapshot ngày 02/12 được giữ làm lịch sử. Dung lượng là số đo tại thời điểm đó.

| Hạng mục | Giá trị/kết quả thực tế |
|---|---|
| CPU | Intel Core i5-12450H, 8 cores / 12 logical processors |
| RAM | 15.71 GiB physical; 4.53 GiB available sau khi tắt canary; 3.12 GiB khi VM chạy, hai VPCS đã dừng |
| OS | Windows 11 Home Single Language |
| Virtualization | VirtualBox NEM: không bật được nested VT-x/AMD-V. Trong guest không có `/dev/kvm`; QEMU `-accel kvm` FAIL. Không thay đổi Windows security/BIOS |
| Ứng viên KVM khác, kiểm tra tối 03/12 | Ubuntu WSL2 có `/dev/kvm`; phép thử root đã tạo VM/vCPU và thực thi guest x86 5 byte, I/O exit trả 42 rồi HLT: PASS. Chưa có GNS3/QEMU compute trên WSL2; server hiện tại vẫn là VirtualBox |
| C: trống | 17.21 GiB; chứa runtime canary khoảng 3.10 GiB thực tế |
| E: trống, volume lab đã chọn | 18.34 GiB sau staging; allowance full lab 30 GiB → BLOCKED M4-B02 |
| Hypervisor đã có | VirtualBox 7.2.6; chỉ còn `TVI-GNS3-Canary`. Owner đã duyệt xóa hai VM cũ cùng guest data |
| GNS3 / VMware / Tailscale | Guest GNS3 server 2.2.61 và Tailscale 1.106.3 đã cài; đã vào tailnet `100.119.42.5` trong đợt bàn giao Người 2 buổi tối 03/12. Windows GUI/VMware chưa cài |
| Phiên bản GNS3 mục tiêu | GUI/server/VM 2.2.61; API guest xác nhận đúng 2.2.61 |
| VM canary hiện có | VirtualBox; Ubuntu 26.04 LTS; 4 vCPU / 2048 MiB; NAT, NIC2 disabled, forwards chỉ loopback; đã khởi động lại để chuẩn bị truy cập Người 2, hiện running |
| VM full host dự kiến | VMware Workstation Pro; 4 vCPU / 4096 MiB; cần owner download/login + administrator install và kiểm tra acceleration lại |
| Image IOSv / IOSvL2 / vEOS | BLOCKED M4-B03: chưa có path/version/hash do owner bàn giao |
| Một thiết bị boot/SSH | Hai VPCS boot/ping/console local PASS; switch được duyệt và SSH/Netmiko từ Mac vẫn BLOCKED |
| RAM/CPU khi chạy topology | Guest trước VPCS: 1961 MiB total, 504 MiB used; sample compute CPU 0.4%. Không phải sizing cho campus/WAN/DC |
| EVPN image/control/data-plane proof-of-concept | NOT_RUN; Người 3 kiểm tra, Người 4 hỗ trợ host |
| Quyết định EVPN trước cuối 03/12 | PENDING_TECHNICAL_CHECK; không đổi thành design-only chỉ từ phép đo host này |

## Storage và quyết định triển khai

Các đoạn dọn package bên dưới là lịch sử trước khi owner duyệt xóa VM. Trạng thái hiện tại và kết quả canary nằm ở bảng trên và phần cuối tài liệu.

Trước đợt dọn package ngày 03/12, đã kiểm tra cache npm và Temp thông thường: tổng dung lượng biểu kiến khoảng **0.40 GiB trên C:**, không đủ đạt ngân sách 30 GiB cho một volume lab. File media trong Downloads không được xem là disposable. Tại thời điểm kiểm tra ban đầu chưa xóa file/cache, di chuyển VM, cài hypervisor hoặc tải VM/image vào ổ gần đầy. Sau đợt dọn package bên dưới vẫn thiếu dung lượng để đạt storage gate. Host owner cần cung cấp thêm dung lượng hoặc xác định dữ liệu có thể bỏ trước khi tiếp tục cài.

Kiểm tra bổ sung `E:\TEMP` không tìm thấy file để thu hồi. Thư mục download trên E: chứa cả dữ liệu nghiên cứu và recovery media; không xóa theo đuôi file hoặc xóa cả thư mục. Không tìm thấy appliance IOSv/IOSvL2/vEOS trong các project/download/document locations đã dò; chưa thể bỏ M4-B03.

Giữ phần cài đặt ở BLOCKED, đồng thời hoàn thành draft tài liệu, baseline contract và kiểm tra cấu trúc. [Runbook](host-runbook.md) và [download manifest](host-downloads.json) là chuẩn bị, không phải kết quả đã triển khai. Không thay đổi BGP/OSPF/trunk hoặc Windows security/BIOS để xử lý các blocker này.

### Tiếp tục ngày 03/12

Host owner chọn volume E: và đã cho phép agent xóa package có thể cài lại, giữ nguyên dữ liệu. Kiểm tra thêm tìm thấy khoảng 0.57 GiB cache build/bytecode có thể tái tạo trên E: và khoảng 6.97 GiB trong Recycle Bin; riêng từng nguồn không đủ ngân sách và không xóa theo danh sách cache/Recycle Bin này. Cache shader/download của Steam trống. Docker daemon không chạy nên không có kết quả kiểm tra build cache Docker; không khởi động hoặc xóa VHDX/container/volume để thử thu hồi dung lượng.

Đã chuẩn bị `scripts/stage-host-assets.ps1`: kiểm tra 30 GiB trước khi tạo staging directory, tải đúng hai artifact GNS3 từ manifest và xác minh SHA-256. Lần thử ngày 03/12 trả `BLOCKED_STORAGE`, 0 file tải. VMware/GNS3 VM vẫn chưa cài. Validator chọn snapshot ngày mới nhất và chặn dữ liệu quá 24 giờ; 10 regression tests đã đạt.

## Bàn giao cho Người 5

| Hạng mục | Thông tin/kết quả |
|---|---|
| Host owner | Người 4 |
| Lịch bật host/VM | PENDING_OWNER_CONFIRMATION — M4-B09 |
| Server/management addressing | Đã ghi hai server HQ và ba management IPv4 prefixes vào `design/ip-plan.csv`; `fe80::1` cần interface khi triển khai. Management gateways/IPv6 và link map còn thiếu — M4-B01 |
| Endpoint thiết bị hostname/IP/port/platform | Chưa có; Người 2 cung cấp switch SSH và Người 5 cập nhật inventory duy nhất |
| Đường GNS3 | Client → Tailscale → `100.119.42.5:80`, API username `member4`, password chia sẻ riêng. Self-test API/console đạt; chờ test từ máy Người 2 — M4-B05 |
| Đường automation | Mac → Tailscale subnet router trong GNS3 VM → management TAP/Cloud → VLAN 99 → IP quản trị thiết bị |
| Subnet routes | Chỉ management prefixes được Người 1 duyệt; tailnet admin cần approve route/access; chưa cấu hình |
| SSH/Netmiko từ macOS | BLOCKED M4-B06; Member 5 phải chạy lệnh chỉ đọc trên thiết bị thật |
| Snapshot/export/restore | Runbook đã soạn; test reimport/boot/SSH BLOCKED M4-B07 |
| Baseline | DRAFT, NTP/Syslog cùng dùng `10.10.2.11` và `10.10.2.12`; AAA false; chờ Người 5 review platform commands |

Người 4 cung cấp môi trường và đường truy cập; Người 5 xác minh SSH từ Mac rồi cập nhật inventory/test. Không lưu credentials trong tài liệu.

## Máy automation - Người 5
- Ngày kiểm tra: 02/12/2026
- Hệ điều hành macOS: 26.6.2
- Kiến trúc: arm64
- Python: 3.14.0
- Netmiko: 4.8.0
- PyYAML: 6.0.4
- Import thư viện: PASS
- pip check: No broken requirements found.
- SSH từ Mac tới thiết bị: NOT_RUN
- Netmiko tới thiết bị: NOT_RUN

Kế hoạch hai service node và port nằm tại [services README](../configurations/services/README.md); ma trận dependency/blocker tại [bàn giao Người 4](../docs/member4-handoff.md). Không có credentials trong các tài liệu này.

## Cập nhật evidence

Đợt bàn giao Người 2 tối 03/12: VM đã vào tailnet; API có authentication và filter input `tailscale0` cho TCP 80, TCP 5000–10000 và ICMP, cả IPv4/IPv6. API cùng console VPCS đã được self-test tại địa chỉ Tailscale. Đã phục hồi một lần VM không phản hồi; chưa có xác nhận từ máy thành viên khác. [Thông tin truy cập](../docs/member2-host-handoff.md), [evidence](../tests/evidence/host/member2-handoff-2026-12-03.json). Image IOSvL2/KVM và AUTO01 vẫn là các phần còn thiếu; không có management route được advertise.

Phản hồi tiếp theo của Người 2: đã tới API qua Tailscale và nhận HTTP 401 trong 0.35 giây. Đây là bằng chứng được Người 2 báo lại về network/API reachability, chưa phải authenticated project/console hoặc SSH thiết bị. Kiểm tra KVM độc lập trong WSL2 đã thực thi được mã guest tối giản; [evidence](../tests/evidence/host/wsl-kvm-probe-2026-12-03.json). GNS3 compute VirtualBox không được đổi, nên boot switch vẫn BLOCKED bởi image và KVM trên compute đang dùng.

Chạy lại `scripts/host-preflight.ps1` sau khi thay đổi dung lượng hoặc môi trường và lưu snapshot có timestamp. `member4-acceptance.json` do người thực hiện/reviewer cập nhật: chỉ PASS khi có timestamp và file bằng chứng thật. Ghi rõ lệnh, version, hành động và kết quả lỗi khi probe thất bại. Giữ NOT_RUN/BLOCKED cho các phép thử chưa thực hiện.

### Kết quả dọn package ngày 03/12

Đã thu hồi **4.94 GiB**, E: hiện trống **8.19 GiB**, còn thiếu **21.81 GiB** so với ngân sách 30 GiB. [Bằng chứng tổng hợp](../tests/evidence/host/package-cleanup-2026-12-03.json). Đã xóa dependency có thể dựng lại ở 4 project JavaScript, 14 package Python đã đối chiếu RECORD hash và bản giải nén Intel installer trùng nguyên ZIP (đã kiểm tra SHA-256 toàn bộ 300 file; ZIP gốc giữ nguyên).

Hai bản NumPy có file bị sửa, dependency được Git track và thư mục có nội dung chưa xác định được giữ nguyên. Source/config, dataset, model/checkpoint, VM và file Python ngoài RECORD không bị xóa. Metadata, lockfile backup và hướng dẫn phục hồi lưu local tại `lab/runtime/cleanup/RESTORE.md`, được Git ignore; không đưa inventory riêng của các project khác vào bundle. Cần cài lại dependency đã dọn trước khi chạy các project đó. Host GNS3 vẫn BLOCKED_STORAGE, chưa cài.

### Dọn package C: ngày 03/12

Đã dọn 17 bản cài package Python không có file bị sửa trong các phần đã audit, giữ interpreter/stdlib/pip/PyYAML, dependency mạng, runtime Codex, model/dataset/checkpoint và file ngoài RECORD. Các replacement wheel đã được xác minh đúng version/tag/hash, gồm Torch 2.6.0+cu124 từ index CUDA chính thức. [Bằng chứng tổng hợp](../tests/evidence/host/package-cleanup-c-2026-12-03.json).

Dung lượng C: tăng ròng **3.82 GiB** tại lúc chốt báo cáo; snapshot kế tiếp ghi **16.37 GiB trống**. Dung lượng vật lý biến động nên không đồng nhất tổng kích thước file logic với số GiB thực tế thu hồi. Hướng dẫn phục hồi private: `lab/runtime/cleanup-c/RESTORE.md`; không đưa inventory/metadata của các project khác vào bundle. Cả hai VM cũ vẫn đăng ký.

Tại thời điểm kết thúc dọn package, chưa ổ nào đạt ngân sách ban đầu 30 GiB và chưa cài/tải VM. Target 30 GiB là ngân sách vận hành ban đầu, không phải yêu cầu dung lượng cứng của installer GUI. Đợt tiếp theo bên dưới đo footprint và giữ headroom từng ổ cho canary nhỏ.

### Xóa VM đã được duyệt và chạy canary ngày 03/12

Owner xác nhận cả `Ubuntu` và `NetApp-EndHost` đều disposable, bao gồm guest data. Đã unregister/delete, kiểm tra cả hai thư mục không còn; thu hồi E: 13.59 GiB và C: 0.43 GiB. Chỉ có bản ghi cấu hình private, không có backup guest data. [Evidence](../tests/evidence/host/old-vm-removal-2026-12-03.json).

Đã tải installer Windows cùng VMware/VirtualBox VM package GNS3 2.2.61 từ release chính thức và đối chiếu SHA-256. Windows installer có Authenticode hợp lệ; chưa chạy installer. Tận dụng VirtualBox có sẵn để import một VM mới vào C:, giữ staging ở E:. Resource guard khi import: C: ít nhất 18 GiB trước import, 12 GiB sau import; E: dự trữ ít nhất 8 GiB. Không coi phép thử này là bỏ storage allowance cho full lab.

[Canary evidence](../tests/evidence/host/gns3-canary-2026-12-03.json): API local HTTP 200/version 2.2.61, console loopback, hai VPCS link `192.0.2.0/30` ping 3/3, save startup config, export 1486 bytes, import sang project khác rồi kiểm tra lại địa chỉ và ping 3/3. Cả hai project đã close. VM đã shutdown sạch. Virtual disks 100/1024 GiB là thin capacity, không phải dung lượng ổ thật được cấp sẵn; phải theo dõi tăng trưởng.

KVM thực tế FAIL. VirtualBox log báo không bật được nested virtualization trong NEM; QEMU không truy cập được KVM module. Chưa có image switch do Người 2 duyệt nên không có kết quả boot switch. Tailscale 1.106.3 đã cài trong VM từ signed official repository, daemon active lúc đo nhưng NeedsLogin, không có tailnet IP hay advertised route. Không có bằng chứng remote console/Mac→device SSH; M4-B04/B05/B06/B07 vẫn mở. VMware download/login + Windows administrator install vẫn cần owner; cài VMware cũng phải kiểm tra acceleration lại.

Factory Linux password đã thay; GNS3 API authentication đã bật. Test Linux SSH với password mới PASS; API không credentials trả 401, có credentials trả 200. Credentials chỉ lưu trong runtime private được ignore, không có trong bundle/Git.
