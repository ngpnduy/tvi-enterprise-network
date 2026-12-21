# Underlay OSPF DC và biên HQ–DC trên IOSv — Người 1

Sinh bởi `configurations/generator/gen_dc_underlay.py` từ `design/ip-plan.csv` và `link-map.csv`. Không sửa tay.

vEOS không chạy được trên host 16 GB (CAP-RAM, `lab/environment.md`). Underlay chỉ là OSPF trên link /31 và loopback nên kiểm chứng trên IOSv (768 MiB/node) với đúng địa chỉ, đúng cổng (Ethernet1→Gi0/0, Ethernet2→Gi0/1, Ethernet3→Gi0/2) và cùng process 200/210 như `configurations/dc/*_intended.cfg`. **Không có EVPN/VXLAN ở đây**; phần đó vẫn của Người 3 trên vEOS, T11 vẫn NOT_RUN.

| Khác biệt so với bản vEOS | Lý do |
|---|---|
| Hello 1 s / dead 3 s thay cho BFD | Phát hiện mất spine trong 3 s mà không phụ thuộc BFD của image |
| `Loopback110/120` trong VRF thay SVI anycast VXLAN | IOSv không có VXLAN; chỉ cần prefix tenant để thử biên |
| Không `mtu 9214` | IOSv không nhận jumbo; underlay thật cần MTU ≥ 1550 cho VXLAN |
| `TVI-HQ-DIST01-STUB` (IOSvL2) | Thử cú pháp NSSA trên IOSvL2 (rủi ro R4) mà không đụng DIST thật trong N2-dev |

Chạy: `python3 lab/tools/n1_dc.py build`, rồi `run`, rồi `stop`. Quy trình và tiêu chí: `tests/procedures/N1_dc_underlay_tests.md`.
