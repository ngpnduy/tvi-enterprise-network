# Thiết kế công nghệ nâng cao

[T16 · Review kỹ thuật 20/12](../tests/evidence/offline/T16_design_2026-12-20.md) bao phủ R18–R20 ở mức thiết kế. EVPN thuộc T11, đang vướng tài nguyên host.

```mermaid
flowchart TD
    C["Controller dự phòng HQ và HN"] -.-> E["Cặp SD-WAN edge tại site"]
    E --> M["MPLS L3VPN"]
    E --> A["ISP-A"]
    E --> B["ISP-B"]
    M --> P["Ứng dụng nội bộ"]
    A --> S["SASE và SaaS"]
    B --> S
    A --> V["IPsec dự phòng"]
    B --> V
    V --> P
```

Sơ đồ mô tả phương án mở rộng ngoài lab.

## SD-WAN và MPLS — Người 3

**Phạm vi:** chỉ thiết kế. Thiết kế WAN dùng BGP + GRE/IPsec hub-and-spoke trên hai ISP. N2-dev hiện chỉ có ISP-A (`docs/wan-dc/N3_wan_design.md`); lab **không** có SD-WAN controller, orchestrator, MPLS label hay provider core. Không gọi phần lab là SD-WAN.

**Transport mục tiêu tại mỗi site:** MPLS L3VPN (SLA, dành cho voice/ERP), Internet ISP-A, Internet ISP-B (băng rộng, dành cho SaaS/Internet và dự phòng). Mỗi site đặt 2 SD-WAN edge (thay cho cặp WAN edge dự kiến), mỗi edge gắn ít nhất 2 transport ⇒ mất một edge hay một transport vẫn còn đường.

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

**Ánh xạ sang lab:** hai tunnel mỗi chi nhánh (ISP-A LP200, ISP-B LP150) mô phỏng đường chính/dự phòng; local breakout tại từng site là NAT/PAT của Người 4; đã đo failover riêng từng chi nhánh, PAT chờ T07. Những phần sau chỉ có trong thiết kế: probe SLA, chọn đường theo ứng dụng, full-mesh động, controller, MPLS.

## ZTNA/SASE/NGFW — Người 4

**Phạm vi:** chỉ thiết kế. Lab có VLAN. ACL tại SVI và EDGE đã có cấu hình dự kiến, chờ T08. Lab **không** có kiểm tra danh tính, trạng thái thiết bị, IPS, giải mã TLS hay dịch vụ cloud. Không gọi ACL của lab là ZTNA hoặc NGFW.

ACL của lab quyết định theo *máy nằm ở VLAN nào*. ZTNA quyết định theo *ai đang dùng, thiết bị có đạt không, và xin vào ứng dụng nào*, rồi chỉ mở đúng ứng dụng đó.

```mermaid
sequenceDiagram
  participant U as Người dùng + agent
  participant P as SASE PoP (policy + SWG + FWaaS)
  participant I as IdP (SSO, MFA)
  participant D as MDM/EDR
  participant C as App connector (DC HQ)
  participant A as Ứng dụng nội bộ
  U->>P: Xin vào ứng dụng
  P->>I: Xác thực, MFA
  I-->>P: Danh tính, nhóm
  P->>D: Trạng thái thiết bị
  D-->>P: Đạt / không đạt
  C-->>P: Kết nối đi ra, giữ sẵn
  P->>C: Phiên cho riêng ứng dụng này
  C->>A: Truy cập ứng dụng
  Note over P: Đánh giá lại khi danh tính hoặc thiết bị đổi trạng thái
```

Connector chỉ mở kết nối đi ra, nên ứng dụng nội bộ không cần cổng nào mở từ Internet.

| Nhóm | Ứng dụng | Điều kiện | Không được |
|---|---|---|---|
| Exec/Finance | ERP, tài chính | MFA, máy công ty đạt chuẩn | Quản trị hạ tầng |
| R&D | Git, build, DC_APP | MFA, máy công ty đạt chuẩn | ERP, tài chính |
| Logistics | WMS | MFA hoặc chứng chỉ thiết bị kho | Git, ERP |
| Quản trị mạng | SSH qua bastion có ghi phiên | MFA mỗi phiên, quyền có thời hạn | SSH trực tiếp từ VLAN người dùng |
| Nhà thầu | Một ứng dụng được chỉ định | MFA, qua trình duyệt, có ngày hết hạn | Mọi thứ khác |
| IoT, Guest | Không dùng ZTNA | IoT không có người dùng để xác thực | Nội bộ; tiếp tục tách bằng VLAN/ACL |

**Vị trí enforcement khi triển khai thật:**

| Điểm | Vai trò | Trong lab hiện tại |
|---|---|---|
| SASE PoP | ZTNA, lọc web, kiểm soát SaaS cho Internet breakout | Không có; breakout đi thẳng qua NAT tại EDGE |
| Cặp NGFW tại HQ, giữa DIST và DC | Nhận diện ứng dụng, IPS, kiểm soát vào DC | Không có; chỉ ACL |
| NGFW hoặc SD-WAN edge có tường lửa tại chi nhánh | Lọc tại chỗ khi PoP không truy cập được | ACL phản hồi trên EDGE |
| SVI tại DIST | Tách zone Corp/Guest/IoT/Voice | Chính sách dự kiến theo `design/access-policy.csv`, chờ T08 |
| Cổng access | Danh tính thiết bị qua 802.1X | Không có; có port security, snooping, DAI trên VLAN 10 |

Giải mã TLS bỏ qua ngân hàng, y tế và ứng dụng ghim chứng chỉ; cần chính sách nhân sự và pháp lý trước khi bật. Khi IdP hoặc PoP ngừng, phiên mới bị từ chối; giữ một tài khoản khẩn cấp và đường console cho quản trị mạng.

**Lộ trình:** (1) SSO và MFA; (2) đưa ứng dụng web nội bộ sau connector; (3) bỏ quyền Corp → DC theo subnet trong ACL; (4) bật lọc web cho breakout tại chi nhánh.

## Wireless — Người 4, Người 2 đối chiếu VLAN

Theo [bản bàn giao wireless](wireless-design.md), phương án cơ sở dùng local switching tại cả ba site. Người 2 đối chiếu VLAN và trunk khi review T16.

**Phạm vi:** chỉ thiết kế. Không có AP, WLC, RADIUS, phép thử CAPWAP join, roaming, RF hoặc dynamic VLAN.

**Vị trí:** một cặp WLC active/standby tại HQ. AP tại cả ba site chạy FlexConnect: điều khiển về WLC ở HQ (qua IPsec đối với chi nhánh), dữ liệu ra VLAN tại chỗ. Khi mất đường về WLC, mục tiêu là duy trì client đã kết nối nếu AP hỗ trợ. Guest cần đường Internet tại site. DHCP/DNS tại HQ vẫn phụ thuộc đường về HQ. Đăng nhập 802.1X mới cần thêm RADIUS dự phòng tại chi nhánh.

| SSID | VLAN | Xác thực | Ghi chú |
|---|---|---|---|
| `TVI-CORP` | 10, 20 hoặc 30 do RADIUS gán | WPA3-Enterprise, EAP-TLS | Một SSID cho ba phòng ban |
| `TVI-Voice (tùy chọn, chờ duyệt)` | 60 | WPA2/WPA3-Enterprise, 802.11r/k/v | Chỉ 5 GHz; WMM voice → EF |
| `TVI-IOT` | 50, 150, 151, 152 theo khu vực | Khóa riêng từng thiết bị (iPSK) | 2,4 GHz cho cảm biến cũ; không cho client nói chuyện với nhau |
| `TVI-GUEST` | 40 | OWE và cổng chào | Chặn client-to-client, giới hạn băng thông |

Các VLAN và subnet dùng đúng `design/ip-plan.csv`, nên ACL tại SVI áp dụng giống máy cắm dây. VLAN 151 và 152 chỉ có ở Hanoi và Da Nang.

```mermaid
sequenceDiagram
  participant S as Laptop
  participant AP
  participant W as WLC
  participant R as RADIUS
  AP->>W: Tìm WLC (DHCP option 43 hoặc DNS)
  AP->>W: CAPWAP join, DTLS, UDP 5246
  S->>AP: Kết nối TVI-CORP
  W->>R: 802.1X / EAP-TLS, UDP 1812
  R-->>W: Accept + Tunnel-Type=VLAN, Medium=802, Group-ID=20
  W-->>S: Vào VLAN 20
  S->>AP: DHCP, dữ liệu
  Note over AP,W: Cả ba site chuyển dữ liệu vào VLAN tại chỗ
```

**Cần bổ sung nếu triển khai:** VLAN 98 theo đề xuất D22 cho AP (không dùng VLAN 99, vì AP nằm ở nơi công cộng); DHCP option 43; cổng AP dạng trunk tại cả ba site; luật AP → WLC UDP 5246/5247 và WLC → RADIUS UDP 1812/1813. Các mục này **chưa** có trong ip-plan và access-policy.

**Wi-Fi 6/6E/7:** Wi-Fi 6 đủ cho mật độ văn phòng. Kho Da Nang ưu tiên phủ sóng và thiết bị 2,4/5 GHz, nên khảo sát RF quan trọng hơn chuẩn mới. Wi-Fi 6E/7 cần băng 6 GHz, phải kiểm tra quy định tần số tại Việt Nam khi mua, và uplink AP 2,5 Gbps trở lên.

## EVPN — Người 3, Người 1 hỗ trợ

Fabric 2 spine + 2 leaf vEOS: OSPF underlay riêng chỉ IPv4 (Lo0 router-id, Lo1 VTEP), iBGP EVPN AS65040 với spine làm route reflector, VLAN110/120 → L2VNI 10110/10120, VRF TENANT1 → L3VNI 50001 (symmetric IRB, anycast gateway), biên OSPF trong VRF tới HQ-DIST01/02 (đề xuất area 1 NSSA). Chi tiết: `wan-dc/N3_dc_evpn_design.md`; cấu hình: `../configurations/dc/`; PoC: `../lab/modules/dc/poc-2node/`.

Lần boot vEOS bị dừng do RAM, chưa kiểm thử giao thức. Quyết định triển khai hay thiết kế-only theo `wan-dc/N3_image_feasibility.md` §5. Nếu nhánh giới hạn được kích hoạt, dẫn tới kết quả trong `../lab/environment.md` và ghi rõ phần không triển khai.
