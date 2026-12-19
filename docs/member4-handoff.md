# Bàn giao Người 4 — 10/12/2026, bổ sung 19/12/2026

**T14 hiện hành:** [host evidence export/import, archive SHA-256 và startup 12 switch](t14-export-import-evidence-2026-12-19.md) đã bổ sung cho bản post-T12 được Người 5 xác thực 12/12. Đã tạo bản mới chứa T09; chờ recheck phần ACC thay đổi/owner sign-off. Các blocker Mac SSH của snapshot cũ bên dưới là trạng thái lịch sử; các test N4 chưa triển khai/nghiệm thu vẫn giữ nguyên.

## Bổ sung 19/12

Đã có cấu hình cho ACL, NAT, QoS và cặp dịch vụ HA, sinh từ ip-plan và policy. **Chưa nạp lab, chưa test nào đổi sang PASS.**

| Đầu ra | File |
|---|---|
| Cấu hình 6 DIST, 6 EDGE, SRV01, SRV02 và cách nạp | [configurations/n4](../configurations/n4/README.md) |
| Quy trình T07 (NAT), T08, T10, T15, T14, T16 | [procedures](../tests/procedures/N4_services_security_qos_tests.md) |
| Kết quả kiểm tra offline | [evidence/offline](../tests/evidence/offline/N4_2026-12-19.md) |
| Thiết kế ZTNA/SASE/NGFW và wireless | [advanced-design](advanced-design.md) |
| Phần báo cáo tiếng Anh | [N4 report](report-info/N4_services_security_qos_EN.md) |

**Policy thêm 25 dòng (M4-057 đến M4-081), cần nhóm duyệt.** Bộ 56 dòng cũ chưa có Voice, chưa cho Corp liên VLAN và chưa cho HSRP/VRRP. Áp nguyên bộ cũ sẽ làm hỏng gateway dự phòng và các phép thử PC10–PC20.

| Cần ai | Việc |
|---|---|
| Người 1 | Ghi quyết định nếu đồng ý: ACL inbound tại SVI của cả hai DIST; DNS IPv6 cấp bằng stateless DHCPv6 trên DIST (chốt D11); pool DHCP bắt đầu từ .21, chừa .11–.20 cho máy thử tĩnh; subnet ID Kea = `<octet><VLAN>` |
| Người 2 | Duyệt cửa sổ nạp 6 DIST; xác nhận HSRP/VRRP sau khi gắn ACL. Cân nhắc `no ip http server` và `no ip http secure-server` trên DIST |
| Người 3 | Duyệt ACL WAN trên Gi0/0. Cân nhắc `crypto ipsec security-association replay window-size 1024` khi bật LLQ. T07 đủ kịch bản cần EDGE02 và ISP-B, hiện chưa nối trong `N2-dev` |
| Người 5 | Xác nhận IP nguồn SSH từ Mac thuộc VLAN 99 trước khi gắn VTY. EDGE chưa có trong inventory |

**Giới hạn đã chấp nhận:** không gắn ACL ở SVI 99 và 70. Luật cho Management và Server được giữ ở VTY và nftables trên server, để một lỗi ACL không làm mất đường quản trị 12 switch.

[Xác nhận của Người 2](../tests/evidence/host/M4-B05_member2_2026-12-18.md) bổ sung cho M4-H05. M4-B05 còn chờ rà soát quyền và route của tailnet.

---

**Bổ sung 19/12:** [bàn giao Người 2](member2-followup-2026-12-19.md) có Wireless để review, peer console lịch sử đã đối chiếu, T09 packet/restore canary đạt, backup/import topology N2-dev đủ 32 node/47 link và HQ IPv4 sau restore đã kiểm tra DHCP/DNS/SSH listener. RA Guard vẫn BLOCKED bởi port CLI của image; T14 còn Mac SSH và owners xác nhận phạm vi recovery. Các phê duyệt policy/baseline và dịch vụ HA không được suy thành PASS từ những kết quả này.

Bốn tài liệu đã có để nhóm review. **Policy và baseline vẫn DRAFT; chưa phê duyệt triển khai.** Host đã boot được IOSvL2, IOSv và Linux. Dịch vụ HA, ACL/NAT/QoS và EVPN chưa nghiệm thu.

| Hạng mục theo phân công | File | Trạng thái |
|---|---|---|
| Ma trận quyền truy cập v1 | [access-policy.csv](../design/access-policy.csv), [zone](../design/README.md) | 81 rule IPv4/IPv6 (25 dòng thêm 19/12), default deny và ngoại lệ DHCP/DNS; chờ review/enforcement |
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
