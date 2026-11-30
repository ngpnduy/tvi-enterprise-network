# Cấu hình thiết bị

| Thư mục | Nội dung | Chủ cấu hình |
|---|---|---|
| `hq/`, `hanoi/`, `danang/` | LAN, IGP, edge config theo site | Người 1–4 theo module |
| `isp/` | ISP BGP | Người 3 |
| `dc/` | Spine/leaf EVPN | Người 3; Người 1 underlay |
| `services/` | DHCP/DNS/NTP/Syslog/AAA | Người 4 |

Tên file đề xuất: `<hostname>_startup.cfg`. Chỉ commit cấu hình đã bỏ secret; tài liệu chỉ rõ cách nạp lại secret ngoài repo. Các thư mục hiện trống, chưa có cấu hình thiết bị.
