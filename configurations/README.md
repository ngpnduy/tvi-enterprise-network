# Cấu hình thiết bị

| Thư mục | Nội dung | Chủ cấu hình |
|---|---|---|
| `hq/`, `hanoi/`, `danang/` | LAN, IGP, edge config theo site | Người 1–4 theo module |
| `isp/` | ISP BGP | Người 3 |
| `dc/` | Spine/leaf EVPN | Người 3; Người 1 underlay |
| `services/` | DHCP/DNS/NTP/Syslog/AAA: thiết kế và cấu hình primary đang chạy | Người 4 |
| `n4/` | ACL, NAT, QoS, relay và cặp SRV01/SRV02 HA, sinh bởi `generator/gen_n4.py` | Người 4 |

Tên file đề xuất: `<hostname>_startup.cfg`. Chỉ commit cấu hình đã bỏ secret; tài liệu chỉ rõ cách nạp lại secret ngoài repo. `*_intended.cfg` (WAN/ISP/DC, Người 3) là cấu hình dự kiến sinh bởi `generator/gen_wan_dc.py` từ design-v1, chưa phải startup-config export; khi đã test, export thật lưu cạnh với tên `<hostname>_startup.cfg`. Secret trong file dự kiến là placeholder, render bằng `generator/render_secrets.py` vào `rendered/` (không commit).
