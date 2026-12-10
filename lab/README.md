# Lab — Người 4 quản lý host

Host hiện tại: **GNS3 2.2.61 trên WSL2 KVM**, Tailscale `100.119.42.5:80`. [Môi trường](environment.md), [runbook](wsl-host-runbook.md), [module/console](../docs/host-modules-handoff-2026-12-10.md).

- `templates/`: recipe/metadata và filter host, không có vendor image.
- `scripts/`: dành cho host owner; setup/import/verify có thể tạo hoặc dừng node, không chạy lại khi thành viên đang cấu hình.
- `exports/`: export VPCS nhỏ đã thử, không thay switch/service recovery.
- `modules/wan/`, `modules/dc/`: config/procedure Người 3; host prep không thay cấu hình intended.
- `validate_member4.py`: kiểm tra CSV/YAML, tách validation khỏi approval/runtime readiness.

IOSv 15.9(3)M6 có template 6 cổng/768 MiB; IOSvL2 2020 giữ 16 cổng/1024 MiB. Linux có console/kho gói offline. vEOS/Aboot có file nhưng cặp leaf chưa boot hoàn tất do RAM. Chạy module theo lượt.

Người 4 quản lý host/image/backup; Người 2 switching/SSH; Người 3 WAN/DC; Người 5 automation macOS và `automation/inventory.yaml` duy nhất. [Policy, service plan và baseline DRAFT](../docs/member4-handoff.md).
