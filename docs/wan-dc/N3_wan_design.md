# Thiết kế WAN — Người 3 (N3.2, N3.3, N3.5)

**Trạng thái:** cấu hình dự kiến (`configurations/*/*_intended.cfg`) sinh từ design-v1 của Người 1 và đã qua bộ kiểm tra của generator; **chưa nạp vào IOSv, chưa có evidence**. Địa chỉ/port: nguồn duy nhất là `design/ip-plan.csv` và `design/link-map.csv` (D17). Tài liệu này chỉ ghi phần Người 3 quyết định: chính sách BGP, IPsec, cơ chế dự phòng.

## 1. Topology (theo D14)

```mermaid
flowchart LR
  subgraph HQ["HQ AS65010 10.10/16"]
    HQ1[TVI-HQ-EDGE01]---HQ2[TVI-HQ-EDGE02]
  end
  subgraph HN["Hanoi AS65020 10.20/16"]
    HN1[TVI-HN-EDGE01]---HN2[TVI-HN-EDGE02]
  end
  subgraph DN["Da Nang AS65030 10.30/16"]
    DN1[TVI-DN-EDGE01]---DN2[TVI-DN-EDGE02]
  end
  ISPA((TVI-ISPA-R01 AS65100))---ISPB((TVI-ISPB-R01 AS65200))
  ISPA --- INET[TVI-INET-SRV01 203.0.113.20]
  HQ1 --- ISPA
  HN1 --- ISPA
  DN1 --- ISPA
  HQ2 --- ISPB
  HN2 --- ISPB
  DN2 --- ISPB
  HQ1 -. "TUN-HQHN-A (Tunnel1)" .- HN1
  HQ1 -. "TUN-HQDN-A (Tunnel2)" .- DN1
  HQ2 -. "TUN-HQHN-B (Tunnel1)" .- HN2
  HQ2 -. "TUN-HQDN-B (Tunnel2)" .- DN2
```

| Mục | Giá trị (từ design-v1) |
|---|---|
| Edge–ISP-A / ISP-B | 192.0.2.0/30·4·8 / 198.51.100.0/30·4·8, ISP .1, edge .2; IPv6 2001:db8:a:N::/64, b:N::/64 |
| Tunnel | TUN-HQHN-A 10.255.1.0/30, -B .4/30, TUN-HQDN-A .8/30, -B .12/30; IPv6 2001:db8:ff:1..4::/64 |
| Loopback0 edge | 10.S.0.3 (EDGE01), 10.S.0.4 (EDGE02); 2001:db8:S:ffff::3/::4 |
| Edge nội bộ | Gi0/1 → DIST01, Gi0/2 → DIST02, Gi0/3 → edge còn lại (L3-02…06) |
| Internet giả lập | ISP-A Gi0/4 (link-map ghi Gi1/0, xem N3_handoff.md §1) → TVI-INET-SRV01 203.0.113.20/28, 2001:db8:a:100::20 |

## 2. Chính sách định tuyến

| Phiên | Nhận | Gửi | Lý do |
|---|---|---|---|
| eBGP edge→ISP IPv4 | chỉ `0.0.0.0/0` (`PL-DEFAULT-V4`) | không gì (`PL-NONE-V4`); PAT dùng IP interface | không rò RFC1918 |
| eBGP edge→ISP IPv6 | chỉ `::/0` | /48 của site (`PL-SITE-OWN-V6`) | IPv6 ra Internet không NAT |
| eBGP tunnel hub→spoke | chỉ /16, /48 của chi nhánh đó (`PL-SITE-<X>`) | /16, /48 các site khác trừ chi nhánh đó (`PL-TVI-EXCEPT-<X>`) | HQ làm transit HN↔DN, lọc chặt |
| eBGP tunnel spoke→hub | /16, /48 site khác (`PL-TVI-REMOTE`) | chỉ của mình (`PL-SITE-OWN`) | tóm tắt tại biên chi nhánh |
| iBGP EDGE01↔02 (Loopback0) | mọi thứ trừ default | mọi thứ trừ default (`PL-NO-DEFAULT`) | default chỉ đến từ ISP của chính edge |
| OSPF → BGP | chỉ Loopback0 của DIST01/02 (`PL-AGG-TRIGGER`) | — | kích hoạt aggregate (mục 3) |
| BGP → OSPF | chỉ aggregate site khác (`PL-TVI-REMOTE`), E2 metric 10 (EDGE01) / 20 (EDGE02), một chiều | — | đúng bảng prefix list design-v1 §4 |

Ưu tiên đường: route qua tunnel A gán **local-preference 200**, qua tunnel B gán **150**, ở cả hub và spoke ⇒ hai chiều cùng đi ISP-A khi bình thường. IOS mặc định không redistribute route iBGP vào OSPF, nên tại mỗi thời điểm chỉ edge đang có đường eBGP tốt nhất quảng bá aggregate site khác vào OSPF; edge kia chỉ quảng bá khi tự nó thành đường tốt nhất.

## 3. Cơ chế chống blackhole cho aggregate (design-v1 §4 giao Người 3 chọn)

**Chọn: conditional aggregate**, không dùng static Null0 + tracking.

- Edge redistribute OSPF vào BGP **chỉ** Loopback0 của DIST01 và DIST02. `aggregate-address 10.S.0.0/16 summary-only` (và /48 cho IPv6) chỉ được tạo khi có ít nhất một route con, tức là khi edge còn thấy ít nhất một DIST qua OSPF (trực tiếp hoặc qua edge còn lại bằng L3-06).
- Edge mất hết đường tới DIST ⇒ mất hai /32 ⇒ aggregate biến mất ⇒ đầu xa không gửi lưu lượng vào edge đó nữa.
- Không quảng bá subnet con, 10.255/16 hay link ISP (đúng D14).
- Lý do không dùng static Null0 + tracking: cần IP SLA trên IOSv, thêm trạng thái phải kiểm thử; conditional aggregate chỉ dựa trên bảng định tuyến có sẵn.

## 4. Cổng Internet có điều kiện và fail-closed

- `default-information originate` **không** có `always`; iBGP lọc default ⇒ edge chỉ phát default vào OSPF khi ISP của nó còn sống. Mất ISP-A ⇒ EDGE01 rút default ⇒ DIST dùng default của EDGE02 (ra ISP-B, NAT bằng IP của EDGE02 – Người 4).
- Mỗi edge có `ip route 10.0.0.0/8 Null0 254` và route Null0 254 tới /48 site khác: nếu mọi tunnel tới một site cùng chết, lưu lượng nội bộ bị bỏ thay vì theo default ra Internet không mã hóa.

## 5. IPsec

- GRE point-to-point + IPsec transport mode (`tunnel protection`), IKEv2 PSK, AES-256-CBC/SHA-256/DH14, DPD 10s×3.
- GRE thay vì VTI thuần vì GRE mang cả IPv4 và IPv6 trong một tunnel IPv4 trên IOSv.
- Mỗi tunnel ghim vào ISP của nó bằng static host route tới IP WAN đầu xa (`UNDERLAY-TUN-...`).
- MTU: IPv4 1400 / MSS 1360; IPv6 1380 / MSS 1340. BGP qua tunnel timers 5/15 giây.
- PSK không nằm trong repo: placeholder `<<IKEV2_PSK>>`, render bằng `configurations/generator/render_secrets.py`.

## 6. Kịch bản lỗi và hành vi mong đợi (T07)

| Sự cố | Hành vi mong đợi | Thời gian (phải đo) |
|---|---|---|
| `shutdown` Gi0/0 TVI-HQ-EDGE01 | Tunnel1/2 của EDGE01 down; HQ dùng TUN-*-B qua EDGE02; EDGE01 rút default và aggregate site khác khỏi OSPF; EDGE02 bắt đầu quảng bá | HQ gần như tức thời; chi nhánh chờ BGP hold 15 s |
| ISP-A hỏng toàn bộ | Mọi site chuyển sang ISP-B + tunnel B | ≤ 15 s + lan truyền OSPF |
| Mất một tunnel (chặn ESP trên ISP-A cho HN) | HN dùng TUN-HQHN-B; HQ–DN không ảnh hưởng | ≤ 15–20 s |
| Mất TVI-HN-EDGE01 | HN-DIST theo EDGE02; HQ nhận HN qua TUN-HQHN-B | ≤ 15 s |
| Mất cả hai tunnel tới DN | DN vẫn ra Internet tại chỗ; HQ↔DN bị bỏ (fail-closed) | — |

Chỉ tiêu đề: hội tụ < 3 phút. Số thực tế phải đo theo `tests/procedures/N3_wan_dc_tests.md`.

## 7. Thứ tự nạp và rollback

1. `python3 design/tools/gen_design.py` (nếu Người 1 vừa đổi design) rồi `python3 configurations/generator/gen_wan_dc.py --check`; render secret.
2. ISP-A, ISP-B, TVI-INET-SRV01 ⇒ ISP-B ping được 203.0.113.20.
3. Từng edge: interface + BGP ISP ⇒ F2. Rồi crypto + tunnel một cặp (HQ-EDGE01/HN-EDGE01) ⇒ F3–F5; các cặp còn lại.
4. BGP tunnel + iBGP ⇒ kiểm tra aggregate đúng nguồn, LP.
5. Module độc lập: dán `lab/modules/wan/sim-lan-loopbacks.cfg`; gỡ trước khi tích hợp.
6. Tích hợp: Người 1/Người 2 bật Gi1/1–1/2 trên DIST theo `docs/wan-dc/N3_dist_side_snippets.cfg`.

Rollback: trước mỗi bước `copy running-config flash:pre-<bước>.cfg`; lỗi ⇒ `configure replace flash:pre-<bước>.cfg force`. Không sửa OSPF/NAT/QoS của người khác khi rollback.

## 8. Giới hạn

- Không có SD-WAN controller, không có MPLS: BGP + GRE/IPsec hub-and-spoke là phần triển khai (D05).
- ISP là router IOSv, không mô phỏng độ trễ/mất gói thật; throughput IOSv không đại diện 10/40 Gbps.
- Hai tunnel mỗi chi nhánh là active/standby theo LP; cân bằng tải theo ứng dụng thuộc thiết kế SD-WAN.
