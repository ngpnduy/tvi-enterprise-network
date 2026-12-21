# Quy trình test Người 1 — underlay DC (N1-U01) và biên HQ–DC (N1-U02)

Project riêng `N1-DC-underlay`: 2 spine + 2 leaf IOSv, 1 IOSvL2 làm DIST01. Không đụng `N2-dev`. Khoảng 4 GiB RAM: tắt các project khác trước.

```sh
python3 lab/tools/n1_dc.py build    # một lần: tạo node, nối dây theo link-map
python3 lab/tools/n1_dc.py run      # ~20 phút: boot, nạp, kiểm thử, ghi tests/evidence/dc/
python3 lab/tools/n1_dc.py stop
```

| ID | Kiểm tra | Cách đo | Đạt khi |
|---|---|---|---|
| N1-U01a | Láng giềng underlay | `show ip ospf neighbor` trên 4 node | Mỗi spine FULL với 2 leaf và ngược lại |
| N1-U01b | ECMP | LEAF01 `show ip route 10.10.200.34` | Hai next-hop 10.10.201.0 và 10.10.201.4 |
| N1-U01c | VTEP–VTEP | `ping 10.10.200.34 source Loopback1 repeat 50` (và chiều ngược lại) | 100% |
| N1-U01d | Mất một spine | Ping liên tục LEAF01→LEAF02 `timeout 1`; tắt Gi0/0–0/1 của SPINE01 20 s rồi bật lại | Gián đoạn ≤ 5 s; ECMP trở lại |
| N1-U02a | Biên NSSA | DIST01-STUB `show ip ospf neighbor` | FULL với 10.10.201.18 |
| N1-U02b | Tenant vào campus | DIST01-STUB `show ip route 10.10.204.0 255.255.252.0 longer-prefixes` | `O N2 10.10.204.0/24` và summary /22 |
| N1-U02c | Campus vào DC | LEAF01 `show ip route vrf TENANT1 0.0.0.0` | Default học từ ospf 210 |
| N1-U02d | Hai chiều | `ping vrf TENANT1 10.10.0.1 source Loopback110` | 100% |

Nếu IOSvL2 từ chối `area 1 nssa no-summary`, script vẫn chạy N1-U01 và ghi N1-U02 là không đạt. Khi đó áp phương án dự phòng R4 trong `docs/wan-dc/N3_image_feasibility.md` (area 1 thường + default tĩnh trên leaf, hoặc eBGP 65010–65040) và ghi quyết định.

Tích hợp vào `N2-dev` (DIST thật Gi1/3) chỉ làm khi đủ RAM và Người 2 đồng ý; dùng `docs/wan-dc/N3_dist_side_snippets.cfg`.
