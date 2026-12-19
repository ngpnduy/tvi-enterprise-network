# HQ LAN trên bản restore cũ — Người 2 báo ngày 19/12/2026

Project **`N2-T14-restore-20261219`**, UUID `434a9b6f-fd10-49ec-8551-50186fb0b628`. Thời gian Người 2 báo đã thử: **21:49–21:54 giờ Việt Nam**. Đây là snapshot cũ, khác bản post-T12 16:27 và bản post-T09 20:02.

**Nguồn:** người dùng chuyển tiếp tin nhắn của Người 2. Chưa kèm CLI transcript trong lượt báo này; host agent không tự chạy các phép thử dưới đây. Kết quả ghi là peer-reported, không tạo output thô thay người thử.

| Mục | Kết quả Người 2 báo | Giới hạn |
|---|---|---|
| Po1 / STP | Đạt | Không mở rộng kết luận ra các site/snapshot khác |
| HSRP chuyển qua lại | Đạt; mất **14/30000 gói** | Không suy thời gian chuyển từ số gói; không phải bằng chứng failover IPv6 |
| DAI chặn IP giả | Đạt | Chưa có VLAN/port và CLI output trong tin nhắn; không coi là coverage mọi VLAN |
| DHCP binding PC10 | **NOT_RUN** | SRV01 đang tắt trong phiên console-only |

Người 2 xác nhận đã test xong và có thể đóng phiên. [Host session record](../host/HQ-old-restore-peer-session-2026-12-19.json) ghi project cũ đã đóng, temporary cap được trả về **4 GiB**, GNS3/Tailscale được giữ hoạt động. Bản post-T09 đang mở được giữ nguyên; không sửa hoặc dừng phiên khác.

## Yêu cầu cho phiên DHCP tiếp theo

Khi mở lượt restore có kiểm tra DHCP binding, **bật thêm `TVI-HQ-SRV01`** cùng management Cloud, hai DIST, ACC01 và PC10. Bật ACC02 nếu kiểm tra cả LAN. Kiểm tra RAM trước khi cấp thêm Linux guest, chạy một site tại một thời điểm.

Xác minh Kea/DNS trên SRV01 đã hoạt động, cho PC10 xin lại DHCP thật, kiểm tra binding đúng IP–MAC–VLAN–port rồi mới chạy các phép thử DAI phụ thuộc binding. Nếu SRV01 hoặc đường relay chưa sẵn sàng thì giữ mục này NOT_RUN/BLOCKED, không suy PASS từ phép chặn IP giả.

Lượt này **không đóng T14 của bản mới chứa T09**. Các ACC đã thay đổi và owner sign-off vẫn theo [biên bản hiện hành](../../../docs/t14-export-import-evidence-2026-12-19.md).
