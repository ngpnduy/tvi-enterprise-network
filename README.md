# TVI Enterprise Network

**M4 cập nhật 20/12:** [triển khai và việc còn lại](docs/member4-implementation-2026-12-20.md): HQ đạt 23/23 kiểm tra policy; HN đạt 19/20 và chưa chốt; HN/DN đã lưu cấu hình, còn kiểm thử NAT/QoS và restore cuối. Không coi đây là nghiệm thu toàn mạng.

[Trình tự B12–B16](tests/procedures/B12_B16.md) · [B13 trên hai Leaf](lab/modules/dc/README.md)

[Người 5 · tiến độ và việc còn lại](docs/N5-handoff.md) · [T12 trên 12 switch](tests/evidence/automation/T12_2026-12-19.md) · [T14 khôi phục](tests/procedures/N5_T14.md)

Assignment 2: thiết kế và mô phỏng mạng doanh nghiệp TechViet Innovations tại HQ, Hanoi và Da Nang.

**T14 cập nhật 19/12:** [biên bản export/import, SHA-256 và startup-config](docs/t14-export-import-evidence-2026-12-19.md) đã bổ sung cho bản post-T12 được Mac kiểm tra 12/12. Đã tạo bản mới **N2-T14-post-T12-T09-20261219-2002** chứa T09; chờ kiểm tra phần thay đổi trên các ACC và owner sign-off.

**Bổ sung 19/12:** [bàn giao Người 2](docs/member2-followup-2026-12-19.md): Wireless DRAFT để review, T09 packet/restore canary đạt; RA Guard còn blocker image. Kết quả T14 mới nhất theo biên bản ở trên.

**Cập nhật 10/12:** host GNS3 2.2.61 trên WSL2 KVM, Tailscale `100.119.42.5:80`. IOSv router 15.9(3)M6 và IOSvL2 2020 đã có image/template, Linux server/client đã boot và cài gói offline. vEOS/Aboot có file nhưng cặp leaf còn BLOCKED bởi RAM. [Template và môi trường](lab/environment.md), [project/node/console](docs/host-modules-handoff-2026-12-10.md).

**Bàn giao Người 4:** policy v1, kế hoạch dịch vụ HQ và baseline có endpoint D18 vẫn DRAFT, chờ review; AAA tắt. IP/link map canonical đã có từ generator, chưa chuyển APPROVED. [Deliverable và blocker](docs/member4-handoff.md). [SSH/Netmiko một switch từ Mac](tests/evidence/automation/M2_backup_TVI-HQ-DIST01_2026-12-10.md) đã có proof, không thay provisioning hoặc recovery.

Đọc [phân công](task_assignment.md) trước khi làm. Phạm vi đã chốt ở phần 2; phần client–server trang 5 thuộc Assignment 1 và không nằm trong dự án này.

| Thư mục/file | Dùng để làm gì | Phụ trách |
|---|---|---|
| `design/` | Quyết định, IP, link map, policy, sơ đồ | Người 1; Người 4 quản lý access policy |
| `lab/` | Môi trường, phiên bản image, file GNS3/export | Người 4 quản lý host/export; Người 3 phụ trách module DC |
| `configurations/` | Cấu hình text theo site, ISP, DC, services | Người 1–4 theo phân công |
| `automation/` | Python, inventory chuẩn duy nhất, payload | Người 5; Người 4 cung cấp baseline |
| `tests/` | Test matrix, bằng chứng, kết quả đo | Mỗi người kiểm thử phần mình; Người 5 tổng hợp |
| `docs/` | Ghi chú kỹ thuật và thiết kế nâng cao | Người 3–4; cả nhóm bổ sung |
| `task_assignment.md` | Phân công, phụ thuộc và mốc bàn giao | Cả nhóm |

## Bắt đầu

1. Người 1 quản lý generator và review `design/ip-plan.csv` / `design/link-map.csv` theo quyết định; không sửa tay CSV sinh tự động.
2. Người 4 cài/vận hành host Windows 16 GB RAM và GNS3 VM, ghi môi trường vào `lab/environment.md`, phối hợp Người 2 bật SSH switch và bàn giao đường truy cập. Người 5 chạy Python/Netmiko trực tiếp trên macOS, điền thiết bị thật vào `automation/inventory.yaml`. Không tạo bản inventory thứ hai trong `design/`.
3. Người 4 hoàn thiện policy/baseline; Người 2–3 thử module độc lập theo phần 5 của kế hoạch.
4. Đặt config ở thư mục site tương ứng; cập nhật `tests/test-matrix.csv` và evidence sau khi test thật.

Bộ khung không tự cài GNS3, tải image, kết nối router hoặc tạo repository trên GitHub. Đặt tên GitHub repo là `tvi-enterprise-network`. Các thư mục trống có `.gitkeep` để được giữ khi commit. Không commit image vendor, mật khẩu, log/backup chưa lọc secret. Cấu hình đã lọc secret cần lưu ở `configurations/` để nhóm review.
