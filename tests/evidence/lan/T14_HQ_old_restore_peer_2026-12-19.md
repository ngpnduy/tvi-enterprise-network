# HQ LAN trên bản restore cũ — Người 2 báo ngày 19/12/2026

Project **`N2-T14-restore-20261219`**, UUID `434a9b6f-fd10-49ec-8551-50186fb0b628`. Thời gian Người 2 báo đã thử: **21:49–21:54 giờ Việt Nam**. Đây là snapshot cũ, khác bản post-T12 16:27 và bản post-T09 20:02.

**Nguồn:** Người 2 thực hiện và đã cung cấp [biên bản cùng raw CLI](T14_restore_HQ_LAN_2026-12-19.md), ban đầu trên nhánh `n2-t14-restore-lan` (commit `a589b04`), nay đã có trong main. Host đã đối chiếu các log; đây là kết quả có CLI evidence của Người 2, không phải host chạy lại phép thử.

| Mục | Kết quả Người 2 báo | Giới hạn |
|---|---|---|
| Po1 / STP | Đạt, có CLI evidence | Po1(SU), hai member (P); STP uplink Root FWD/Altn BLK. Không mở rộng ra site/snapshot khác |
| HSRP chuyển qua lại | Đạt; CLI ping **29986/30000**, mất 14 | Traffic từ ACC01 tới VIP VLAN 99; không suy thời gian chuyển hoặc failover IPv6/user datapath từ kết quả này |
| DAI chặn IP giả | Đạt ở phép thử âm, có CLI evidence | VLAN 10/Gi1/0: DAI DHCP Drops 6, port-security violation 0. Chưa có phép thử client DHCP hợp lệ, không coi là coverage mọi VLAN |
| DHCP binding PC10 | **NOT_RUN** | SRV01 đang tắt trong phiên console-only |

Người 2 xác nhận đã test xong và có thể đóng phiên. [Host session record](../host/HQ-old-restore-peer-session-2026-12-19.json) ghi project cũ đã đóng, temporary cap được trả về **4 GiB**, GNS3/Tailscale được giữ hoạt động. Bản post-T09 đang mở được giữ nguyên; không sửa hoặc dừng phiên khác.

## Yêu cầu cho phiên DHCP tiếp theo

Khi mở lượt restore có kiểm tra DHCP binding, **bật thêm `TVI-HQ-SRV01`** cùng management Cloud, hai DIST, ACC01 và PC10. Bật ACC02 nếu kiểm tra cả LAN. Kiểm tra RAM trước khi cấp thêm Linux guest, chạy một site tại một thời điểm.

Xác minh Kea/DNS trên SRV01 đã hoạt động, cho PC10 xin lại DHCP thật, kiểm tra binding đúng IP–MAC–VLAN–port rồi mới chạy các phép thử DAI phụ thuộc binding. Nếu SRV01 hoặc đường relay chưa sẵn sàng thì giữ mục này NOT_RUN/BLOCKED, không suy PASS từ phép chặn IP giả.

Lượt này **không đóng T14 của bản mới chứa T09**. Các ACC đã thay đổi và owner sign-off vẫn theo [biên bản hiện hành](../../../docs/t14-export-import-evidence-2026-12-19.md).
