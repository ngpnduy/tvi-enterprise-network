# Lab

- `projects/`: thư mục làm việc GNS3 cục bộ, mặc định không commit dữ liệu sinh ra.
- `exports/`: file topology/export nhẹ đã kiểm tra, không kèm vendor image.
- `modules/wan/`, `modules/dc/`: topology thử riêng của Người 3; không ảnh hưởng bản tích hợp.
- `environment.md`: phiên bản, tài nguyên, kết quả khả thi thực tế do Người 4 ghi và bàn giao cho Người 5.
- `host-runbook.md`: kết quả/local endpoints canary, cài full host, Tailscale management path, vận hành và khôi phục; tách rõ procedure và evidence.
- `scripts/host-preflight.ps1`: đọc thông số host/disk/install, xuất JSON; không cài đặt hoặc xóa dữ liệu.
- `scripts/stage-host-assets.ps1`: full-lab gate 30 GiB; `-CanaryAssessment` cho download-only với gate 10 GiB. Tải đúng installer/VM 2.2.61 và đối chiếu SHA-256; không install/import/reboot. `installers/` và `runtime/` được Git ignore.
- `validate_member4.py`: kiểm tra CSV/YAML và báo blocker của bàn giao Người 4; `--require-ready` không cho báo sẵn sàng khi thiếu đầu vào/evidence.

**Host hiện tại 04/12:** GNS3 2.2.61 chạy trên WSL2 có KVM, Tailscale `100.119.42.5:80`. [Runbook WSL](wsl-host-runbook.md), [bàn giao Người 2](../docs/member2-host-handoff.md). Ba IOSvL2 2020 đã boot KVM đủ 16 e1000, 1024 MiB mỗi node; Cloud vào ACC01 Gi2/0 và actual switch export/reimport đã đạt. Feature tests và kiểm tra từ máy thành viên vẫn chờ. VirtualBox cũ poweroff, không dùng đồng thời identity Tailscale. Export VPCS lịch sử vẫn giữ; không coi VPCS là switch acceptance PASS.

Người 4 phụ trách host Windows, VMware/GNS3 VM, image, bật/tắt, snapshot/export và đường truy cập. Người 2 cấu hình switch/SSH. Người 5 làm Python/Netmiko trực tiếp trên macOS và điều phối kiểm thử.

Bản bàn giao v1 và blocker: [docs/member4-handoff.md](../docs/member4-handoff.md). Kế hoạch dịch vụ HQ: [configurations/services/README.md](../configurations/services/README.md).
