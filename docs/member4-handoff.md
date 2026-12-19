# Bàn giao Người 4 — 10/12/2026

**Bổ sung 19/12:** [bàn giao Người 2](member2-followup-2026-12-19.md) có Wireless để review, peer console lịch sử đã đối chiếu, T09 packet/restore canary đạt, backup/import topology N2-dev đủ 32 node/47 link và HQ IPv4 sau restore đã kiểm tra DHCP/DNS/SSH listener. RA Guard vẫn BLOCKED bởi port CLI của image; T14 còn Mac SSH và owners xác nhận phạm vi recovery. Các phê duyệt policy/baseline và dịch vụ HA không được suy thành PASS từ những kết quả này.

Bốn tài liệu đã có để nhóm review. **Policy và baseline vẫn DRAFT; chưa phê duyệt triển khai.** Host đã boot được IOSvL2, IOSv và Linux. Dịch vụ HA, ACL/NAT/QoS và EVPN chưa nghiệm thu.

| Hạng mục theo phân công | File | Trạng thái |
|---|---|---|
| Ma trận quyền truy cập v1 | [access-policy.csv](../design/access-policy.csv), [zone](../design/README.md) | 56 rule IPv4/IPv6, default deny và ngoại lệ DHCP/DNS; chờ review/enforcement |
| Kế hoạch dịch vụ HQ | [services README](../configurations/services/README.md) | Hai server dự kiến: Kea HA, BIND9, chrony, rsyslog; có port, scope/relay ownership và test |
| Địa chỉ server | [IP plan](../design/ip-plan.csv), D18 trong [decisions](../design/decisions.md) | SRV01 `.11`, SRV02 `.12` trong `10.10.2.0/25`, IPv6 `2001:db8:10:70::/64`; đã đối chiếu, generator vẫn ghi DRAFT |
| Payload baseline | [baseline.yaml](../automation/payloads/baseline.yaml) | NTP/Syslog `.11` và `.12`; banner có sẵn; AAA false, commands rỗng |

Không sửa CSV IP/link sinh tự động để chuyển sang APPROVED. Người 1 quản lý generator/review. Validator chấp nhận baseline DRAFT tham chiếu allocation canonical DRAFT, nhưng baseline approved cần allocation APPROVED. Readiness vẫn BLOCKED khi thiếu review.

## Host và dependency

GNS3 **2.2.61**, Tailscale **`100.119.42.5:80`**; credential gửi riêng. Owner chốt **24/7** khi laptop có điện, mạng, đăng nhập Windows và không sleep. Chạy module theo lượt trên host 16 GB.

- IOSv router: **`Cisco IOSv 15.9(3)M6 - 6 ports - 768 MiB`**, 1 vCPU, 6 e1000 Gi0/0–Gi0/5. [Template/hash](../tests/evidence/host/iosv-template-check-2026-12-10.json), [boot thật](../tests/evidence/host/wan-host-readiness-2026-12-10.json).
- IOSvL2 2020 giữ nguyên: 1024 MiB, 1 vCPU, 16 e1000. Linux server/client đã có console và kho gói offline; SRV02 và HA chưa triển khai.
- vEOS/Aboot có file, đã thấy Aboot/kernel; cặp leaf chưa boot hoàn tất: **CAP-RAM**, chưa có F7/F8 PASS.
- [Project/node/console](host-modules-handoff-2026-12-10.md), [môi trường](../lab/environment.md), [vận hành](../lab/wsl-host-runbook.md).

Người 2/3 nhận image/template/console để cấu hình. Người 5 review baseline và giữ inventory duy nhất ở `automation/inventory.yaml`. Viết automation/offline tests không cần đợi toàn WAN/DC. [Mac SSH/Netmiko một switch](../tests/evidence/automation/M2_backup_TVI-HQ-DIST01_2026-12-10.md) đã có proof; không suy ra provision/re-run, mọi node hoặc recovery đã PASS.

## Việc còn lại

| ID | Kết quả còn thiếu | Owner |
|---|---|---|
| M4-B01 | Duyệt IP/link map hiện có và resolve enforcement; không phải gửi lại địa chỉ D18 | Người 1 + Người 4, phối hợp Người 2/3 |
| M4-B02 | Capacity full lab và ngân sách storage ban đầu 30 GiB chưa xác nhận đạt | Người 4 |
| M4-B05 | Peer project/console đã có bằng chứng lịch sử; còn team/tailnet access/route policy review | Người 4 + team/tailnet admin |
| M4-B07 | Canary restore, N2 topology và HQ IPv4 runtime đạt; còn authenticated Mac SSH và owners xác nhận phạm vi/module recovery | Người 4 + Người 5 + owners |
| M4-B08 | Review policy/baseline/platform adapter; console/local fallback trước khi bật AAA | Người 1/2/3 và Người 5 theo phần phụ trách |
| CAP-RAM | Boot hoàn chỉnh hai vEOS rồi mới thử EVPN | Người 4 cấp tài nguyên, Người 3 cấu hình/test |

M4-B03/B04 đã giải quyết cho image/KVM/boot; M4-B06 có SSH một thiết bị từ Mac; M4-B09 chốt lịch host. [Acceptance record](../tests/results/member4-acceptance.json) giữ owner, timestamp và evidence.

## Kiểm tra

```sh
python -m unittest discover -s lab -p test_validate_member4.py -v
python lab/validate_member4.py
python lab/validate_member4.py --require-ready
```

Validation PASS chỉ xác nhận cấu trúc/consistency. `--require-ready` trả exit 2 khi còn blocker, exit 1 nếu dữ liệu lỗi. Full services/ACL/NAT/QoS và T04/T08/T10/T15 vẫn là mốc sau theo `task_assignment.md`.
