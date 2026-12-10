# TVI Enterprise Network

Assignment 2: thiết kế và mô phỏng mạng doanh nghiệp TechViet Innovations tại HQ, Hanoi và Da Nang.

**Trạng thái 04/12:** tài liệu Member 4 còn DRAFT. GNS3 2.2.61 trên WSL2 KVM giữ endpoint `100.119.42.5:80`; IOSvL2 2020 đã tải/khớp registry, ba switch trong N2-dev boot và đủ 16 cổng. Cloud nối LAB-ACC01 Gi2/0; export/reimport switch và template persistence đã kiểm tra. Người 2 có thể cấu hình/test LAN; feature tests, remote peer console và Mac→device SSH vẫn chờ nghiệm thu. [Bàn giao Người 2](docs/member2-host-handoff.md), [runbook](lab/wsl-host-runbook.md).

**Bàn giao Người 4 ngày 02/12, tiếp tục 03/12:** đã chuẩn bị access policy v1 DRAFT, kế hoạch dịch vụ HQ có địa chỉ server, baseline có endpoint dự kiến và runbook host/Tailscale. [Bàn giao và blocker](docs/member4-handoff.md) phân biệt đầu vào địa chỉ đã nhận, kết quả local canary và các acceptance test còn thiếu. Người 1 bổ sung phần IP plan còn thiếu và link map; Người 5 có thể review baseline ngay.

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

1. Người 1 hoàn thiện `design/ip-plan.csv` và `design/link-map.csv` theo quyết định trong kế hoạch.
2. Người 4 cài/vận hành host Windows 16 GB RAM và GNS3 VM, ghi môi trường vào `lab/environment.md`, phối hợp Người 2 bật SSH switch và bàn giao đường truy cập. Người 5 chạy Python/Netmiko trực tiếp trên macOS, điền thiết bị thật vào `automation/inventory.yaml`. Không tạo bản inventory thứ hai trong `design/`.
3. Người 4 hoàn thiện policy/baseline; Người 2–3 thử module độc lập theo phần 5 của kế hoạch.
4. Đặt config ở thư mục site tương ứng; cập nhật `tests/test-matrix.csv` và evidence sau khi test thật.

Bộ khung không tự cài GNS3, tải image, kết nối router hoặc tạo repository trên GitHub. Đặt tên GitHub repo là `tvi-enterprise-network`. Các thư mục trống có `.gitkeep` để được giữ khi commit. Không commit image vendor, mật khẩu, log/backup chưa lọc secret. Cấu hình đã lọc secret cần lưu ở `configurations/` để nhóm review.
