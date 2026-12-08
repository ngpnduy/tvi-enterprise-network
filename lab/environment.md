# Môi trường lab — Người 4 quản lý host

Người 4 dùng máy Windows 16 GB RAM làm host; CPU, SSD và khả năng chạy topology còn cần kiểm tra. Người 2 hỗ trợ bật SSH switch; Người 5 chạy automation trực tiếp trên macOS.

**Trạng thái: chưa kiểm tra.** Điền thông tin thực tế; không đánh dấu PASS từ thông số dự kiến.

| Hạng mục | Giá trị/kết quả |
|---|---|
| CPU / virtualization | TBD |
| RAM / SSD trống | TBD |
| GNS3 client/server version | TBD |
| Hypervisor / OS | TBD |
| Image IOSv / IOSvL2 / vEOS version | TBD |
| Nguồn/quyền sử dụng image | TBD |
| Một thiết bị SSH được | NOT_RUN |
| RAM/CPU thực tế khi chạy topology | NOT_RUN |
| EVPN image boot + control/data-plane proof-of-concept | NOT_RUN |
| Quyết định EVPN trước cuối 03/12 | PENDING_TECHNICAL_CHECK |

## Kết quả kiểm tra và quyết định giới hạn

Ghi ngày, người thử, image, thao tác, lỗi/evidence và quyết định: triển khai tích hợp / module DC riêng / thiết kế-only. Thiết kế-only không phải test EVPN PASS. Không lưu credentials ở đây.

## Bàn giao cho Người 5

| Hạng mục | Thông tin/kết quả |
|---|---|
| Host owner | Người 4 |
| RAM host được cung cấp | 16 GB; chưa đo footprint lab |
| Lịch bật host/VM | TBD |
| Endpoint thiết bị (hostname/IP/port/platform) | TBD |
| Đường truy cập từ Mac tới management IP | TBD |
| SSH/Netmiko từ macOS | NOT_RUN |
| Snapshot/export và cách khôi phục | TBD |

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