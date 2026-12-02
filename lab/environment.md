# Môi trường lab — Người 2 (host), Người 5 (automation)

Người 2 cài/vận hành host Windows, cập nhật thông số/image và bàn giao truy cập. Người 5 nhận thông tin để cập nhật inventory và kiểm tra từ máy chạy Python.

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

| Hạng mục | Giá trị/kết quả |
|---|---|
| Host owner | Người 2 |
| Khung giờ host/VM hoạt động | TBD |
| Hostname/IP/SSH port/platform thiết bị | TBD |
| Cách truy cập từ máy chạy automation | TBD — không mặc định IP nội bộ GNS3 truy cập được từ Mac |
| Máy thực thi script | Mac/Ubuntu UTM nếu có đường truy cập; Linux trong lab nếu chưa có |
| Evidence SSH từ máy thực thi | NOT_RUN |
| Snapshot/export và cách khôi phục | TBD |

Credentials chia sẻ riêng, không lưu trong tài liệu hoặc inventory.
