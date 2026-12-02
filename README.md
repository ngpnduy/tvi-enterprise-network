# TVI Enterprise Network

Assignment 2: thiết kế và mô phỏng mạng doanh nghiệp TechViet Innovations tại HQ, Hanoi và Da Nang.

**Trạng thái:** bộ khung ban đầu; chưa có lab chạy, cấu hình thiết bị hoàn chỉnh hoặc automation triển khai. Các bảng chưa điền và test NOT_RUN không phải kết quả đã nghiệm thu.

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
