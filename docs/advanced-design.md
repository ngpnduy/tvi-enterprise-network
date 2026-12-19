# Thiết kế công nghệ nâng cao

**Trạng thái 19/12:** phần SD-WAN/MPLS và EVPN (Người 3) đã có nội dung thiết kế, chờ review T16; Wireless (Người 4) đã có bản thiết kế để Người 2 đối chiếu VLAN/trunk; ZTNA/SASE/NGFW còn là khung. Phạm vi đã chốt ở phần 2 của kế hoạch; thiết kế không phải bằng chứng triển khai đã hoàn tất.

## SD-WAN và MPLS — Người 3

**Phạm vi:** chỉ thiết kế. Lab triển khai BGP + GRE/IPsec hub-and-spoke trên hai ISP (`docs/wan-dc/N3_wan_design.md`); lab **không** có SD-WAN controller, orchestrator, MPLS label hay provider core. Không gọi phần lab là SD-WAN.

**Transport mục tiêu tại mỗi site:** MPLS L3VPN (SLA, dành cho voice/ERP), Internet ISP-A, Internet ISP-B (băng rộng, dành cho SaaS/Internet và dự phòng). Mỗi site đặt 2 SD-WAN edge (thay cho 2 WAN edge hiện tại), mỗi edge gắn ít nhất 2 transport ⇒ mất một edge hay một transport vẫn còn đường.

**Thành phần:** controller/orchestrator (đặt ở cloud hoặc DC HQ, có bản dự phòng ở Hanoi) phát policy tập trung; edge dựng tunnel IPsec full-mesh động (khác lab: hub-and-spoke tĩnh) nên HN↔DN không phải vòng qua HQ; đo liên tục loss/latency/jitter từng tunnel bằng probe.

**Policy chọn đường đề xuất:**

| Lớp ứng dụng | Đường ưu tiên | Ngưỡng chuyển | Ghi chú |
|---|---|---|---|
| Voice (EF) / video (AF31) | MPLS | loss > 1 %, jitter > 30 ms, latency > 150 ms ⇒ Internet tốt nhất | Cùng DSCP với QoS của Người 4 |
| ERP/ứng dụng nội bộ HQ | MPLS, rồi Internet qua IPsec | SLA mặc định | Cần mã hóa trên mọi transport |
| SaaS (M365, cloud AI) | **Local breakout** tại site qua Internet, qua SASE/SWG (Người 4) | Chọn ISP có latency thấp hơn tới SaaS | Đáp ứng yêu cầu "không backhaul qua HQ" |
| Guest | Local breakout, không vào overlay | — | Cách ly theo ma trận quyền |
| Bulk R&D (Hanoi↔DC HQ) | Cân bằng tải trên cả hai Internet + MPLS | — | Lab chỉ active/standby theo local-preference |

**MPLS:** nhà mạng cung cấp L3VPN; edge chạy eBGP với PE (AS riêng mỗi site, giống thiết kế lab). Nếu MPLS chết, overlay Internet thay thế, như cặp ISP-A/ISP-B trong lab. MPLS không mã hóa ⇒ vẫn chạy IPsec của SD-WAN trên MPLS cho Exec/Finance.

**Ánh xạ sang lab:** hai tunnel mỗi chi nhánh (ISP-A LP200, ISP-B LP150) mô phỏng đường chính/dự phòng; local breakout tại từng site là NAT/PAT của Người 4; failover kiểm chứng bằng T07. Những phần sau chỉ có trong thiết kế: probe SLA, chọn đường theo ứng dụng, full-mesh động, controller, MPLS.

## ZTNA/SASE/NGFW — Người 4

Bổ sung luồng xác thực identity, quyền ứng dụng, enforcement point, đối chiếu với ACL/segmentation đang triển khai. Không tuyên bố có IPS/TLS inspection/identity-aware access từ ACL đơn thuần.

## Wireless — Người 4, Người 2 đối chiếu VLAN

[Thiết kế wireless](wireless-design.md) có vị trí WLC/AP, SSID–role–VLAN, subnet từng site, local switching, 802.1X/RADIUS/CAPWAP và checklist trunk/FHS cho Người 2. Trạng thái DRAFT_READY_FOR_REVIEW; chưa có test RF, roaming, dynamic VLAN hoặc AP join thực tế.

## EVPN — Người 3, Người 1 hỗ trợ

Fabric 2 spine + 2 leaf vEOS: OSPF underlay riêng chỉ IPv4 (Lo0 router-id, Lo1 VTEP), iBGP EVPN AS65040 với spine làm route reflector, VLAN110/120 → L2VNI 10110/10120, VRF TENANT1 → L3VNI 50001 (symmetric IRB, anycast gateway), biên OSPF trong VRF tới HQ-DIST01/02 (đề xuất area 1 NSSA). Chi tiết: `wan-dc/N3_dc_evpn_design.md`; cấu hình: `../configurations/dc/`; PoC: `../lab/modules/dc/poc-2node/`.

Trạng thái: chưa boot/kiểm thử. Quyết định triển khai hay thiết kế-only theo `wan-dc/N3_image_feasibility.md` §5. Nếu nhánh giới hạn được kích hoạt, dẫn tới kết quả trong `../lab/environment.md` và ghi rõ phần không triển khai.
