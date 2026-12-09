# Module WAN độc lập — Người 3 (N3.2)

Lab riêng để thử ISP/BGP/IPsec trước khi nối campus. Port và địa chỉ theo `design/link-map.csv` / `design/ip-plan.csv`.

## Node (GNS3)

| Node | Template | Adapters | RAM | Cấu hình |
|---|---|---|---|---|
| TVI-ISPA-R01, TVI-ISPB-R01 | IOSv | 6 | 512–768 MB | `configurations/isp/*_intended.cfg` |
| TVI-{HQ,HN,DN}-EDGE0{1,2} | IOSv | 6 | 512–768 MB | `configurations/rendered/*_rendered.cfg` (sau `render_secrets.py`) + khối của node đó trong `sim-lan-loopbacks.cfg` |
| TVI-INET-SRV01 | Docker Alpine/Ubuntu | 1 | 128–256 MB | `TVI-INET-SRV01_setup.sh` |

Bắt đầu nhỏ: ISP-A + HQ-EDGE01 + HN-EDGE01 cho F2–F6, rồi thêm DN-EDGE01, ISP-B, các EDGE02, INET-SRV01.

## Dây nối (link-map)

| A | Port | B | Port | Link |
|---|---|---|---|---|
| TVI-ISPA-R01 | Gi0/0 / Gi0/1 / Gi0/2 | TVI-HQ / HN / DN-EDGE01 | Gi0/0 | *-WAN-A |
| TVI-ISPB-R01 | Gi0/0 / Gi0/1 / Gi0/2 | TVI-HQ / HN / DN-EDGE02 | Gi0/0 | *-WAN-B |
| TVI-ISPA-R01 | Gi0/3 | TVI-ISPB-R01 | Gi0/3 | ISP-01 |
| TVI-ISPA-R01 | **Gi0/4** (link-map ghi Gi1/0, xem N3_handoff.md) | TVI-INET-SRV01 | eth0 | ISP-02 |
| TVI-<site>-EDGE01 | Gi0/3 | TVI-<site>-EDGE02 | Gi0/3 | <site>-L3-06 |

Gi0/1–Gi0/2 của edge để trống trong module (chỗ nối DIST khi tích hợp).

## Các bước

1. `python3 configurations/generator/gen_wan_dc.py --check` → OK.
2. `export TVI_IKEV2_PSK=...` rồi `python3 configurations/generator/render_secrets.py` (Windows PowerShell: `$env:TVI_IKEV2_PSK="..."`).
3. Bật ISP trước, rồi edge theo cặp (cách nhau ~30 s). Dán cấu hình qua console (`configure terminal`, dán, `end`, `write memory`).
4. Dán khối tương ứng trong `sim-lan-loopbacks.cfg`.
5. Chạy F1–F6 (`docs/wan-dc/N3_image_feasibility.md`) và T06/T07 (`tests/procedures/N3_wan_dc_tests.md`); lưu evidence.
6. Trước khi tích hợp: gỡ SIM-LAN theo khối "GỠ" cuối file.
