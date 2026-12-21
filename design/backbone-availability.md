# Backbone 10/40 Gbps và mục tiêu sẵn sàng 99,99% — Người 1

Phần số liệu sinh bởi `design/tools/n1_plan.py`. **Đây là thiết kế cho mạng thật.** Liên kết GNS3 không có tốc độ và IOSv chỉ chuyển tiếp vài trăm Mbps, nên lab không đo được 10/40 Gbps hay 99,99%; lab chỉ kiểm chứng cơ chế dự phòng và thời gian chuyển mạch (T02, T03, T07, T11).

## 1. Băng thông theo lớp

| Đoạn | Thiết bị thật | Liên kết | Tỉ lệ oversubscription | Lab |
|---|---|---|---|---|
| Máy trạm → ACC | 48 × 1 Gbps PoE+ | 1 Gbps; AP Wi-Fi 6 dùng mGig 2,5 Gbps | — | Gi1/x |
| ACC → DIST | 2 × 10 Gbps, mỗi DIST một dây (không ghép chéo) | 10 Gbps | 48 : 20 = 2,4 : 1 (chỉ một uplink forwarding do STP: 4,8 : 1) | Gi0/0, Gi0/1 |
| DIST01 ↔ DIST02 (Po1) | 2 × 40 Gbps LACP | 80 Gbps | Gánh được toàn bộ uplink của một DIST khi DIST kia mất đường | Po1 = Gi0/0–0/1 |
| DIST ↔ EDGE | 10 Gbps, mỗi DIST nối cả hai EDGE | 10 Gbps | WAN nhỏ hơn nhiều 10 Gbps | Gi1/1, Gi1/2 |
| DIST ↔ leaf biên DC | 40 Gbps mỗi cặp | 40 Gbps | Lưu lượng người dùng → ứng dụng DC | Gi1/3 |
| Leaf ↔ spine | 2 × 40 Gbps tới mỗi spine (4 uplink/leaf, ECMP) | 160 Gbps/leaf | 48 × 10 Gbps : 160 = 3 : 1 | 1 dây/spine |
| Máy chủ → leaf | 2 × 10/25 Gbps tới hai leaf | 10/25 Gbps | — | 1 VPCS/leaf |

Mọi router và switch L3 đặt `auto-cost reference-bandwidth 100000` (100 Gbps) để OSPF phân biệt được 10/40/100 Gbps; mặc định 100 Mbps làm mọi cổng ≥ 100 Mbps có cùng cost 1. Trong lab mọi cổng đều là Gigabit nên không đổi cost hiện tại.

## 2. Tính độ sẵn sàng

Công thức: một phần tử A = MTBF / (MTBF + MTTR); hai phần tử song song 1 − (1 − A)²; nối tiếp nhân với nhau. Giả định: switch MTBF 200.000 giờ, router 150.000 giờ, dây 500.000 giờ; MTTR 4 giờ (có thiết bị dự phòng tại chỗ), dây 8 giờ; mỗi ISP 99,9%.

| Thành phần | Độ sẵn sàng | Thời gian gián đoạn |
|---|---:|---:|
| Một switch | 99,998000% | 10,5 phút/năm |
| Một router | 99,997333% | 14,0 phút/năm |
| Một dây/quang | 99,998400% | 8,4 phút/năm |
| Một đường ISP (SLA) | 99,900000% | 525,6 phút/năm |
| Lõi campus: 2 DIST + Po1 | > 99,99999% | 0,021 giây/năm |
| Đi Internet: 2×(EDGE + ISP) | 99,999891% | 34 giây/năm |
| Từ uplink của ACC ra Internet | 99,999891% | 34 giây/năm |
| Máy trạm một NIC (thêm ACC + dây) | 99,996291% | 19,5 phút/năm |
| Fabric DC: 2 spine, máy chủ dual-home 2 leaf | > 99,99999% | 0,025 giây/năm |

99,99% cho phép 52,6 phút gián đoạn mỗi năm.

- Lõi campus, đường ra Internet và fabric DC vượt xa mục tiêu vì phần tử nào cũng có cặp. Riêng hai ISP 99,9% chỉ cho kết quả này khi hai nhà mạng thật sự độc lập (khác tuyến cáp, khác điểm vào tòa nhà); dùng chung một tuyến thì đường Internet chỉ còn 99,9%.
- Máy trạm một NIC đạt 99,996291% (19,5 phút/năm) trên lý thuyết, nhưng dùng gần 37% ngân sách: switch access và dây tới máy là điểm lỗi đơn, mỗi lần hỏng mất trọn MTTR 4 giờ cho các máy trên switch đó. Máy chủ và thiết bị quan trọng phải cắm hai NIC tới hai switch.
- Bảng chỉ tính phần cứng. Mỗi sự cố còn gây gián đoạn trong lúc hội tụ, và lỗi cấu hình thường chiếm phần lớn thời gian dừng thật.

## 3. Thời gian hội tụ đã đo trong lab

| Sự cố | Cơ chế | Kết quả lab | Nguồn |
|---|---|---|---|
| Mất DIST01 (gateway IPv4) | HSRPv2 | Mất 2 gói khi chuyển, 2 gói khi lấy lại | T03, `tests/evidence/lan/T03_FHRP_2026-12-15.md` |
| Mất một dây Po1 | LACP | Mất 2–21 gói; lâu nhất khoảng 16 giây khi cắm lại | T02, `tests/evidence/lan/T02_LACP_2026-12-14.md` |
| Gateway IPv6 | VRRPv3 | Không đạt trên IOSvL2 (giới hạn image) | T03, D11 |
| Mất một spine | OSPF underlay, hello 1 s / dead 3 s | Chờ đo | `tests/procedures/N1_dc_underlay_tests.md` |

Muốn đạt 99,99% trên mạng thật cần thêm: BFD trên mọi liên kết định tuyến (phát hiện lỗi dưới 1 giây); hai nguồn điện và UPS cho DIST, EDGE, spine; thiết bị dự phòng để MTTR ≤ 4 giờ; giám sát Syslog/NTP đã có ở HQ; và thay đổi cấu hình theo quy trình canary của Người 5.
