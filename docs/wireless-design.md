# Wireless — thiết kế bàn giao Người 4 cho Người 2

Ngày 19/12/2026. **DRAFT để review T16; design-only theo D05/N2.5/N4.1.**
Tài liệu hoàn thiện phần thiết kế, không phải bằng chứng có WLC/AP hoặc RF hoạt động.
Nguồn VLAN/subnet là `design/ip-plan.csv` từ generator D17 tại commit `b42442b`.

## Kiến trúc và vị trí

- Hai WLC logic tại HQ, dự kiến khác host/failure domain; quản trị trong VLAN 99 HQ. Một laptop duy nhất không tạo controller HA thực.
- AP nối access switch tại từng site, chia AP group theo văn phòng/kho và IoT zone. Số lượng/vị trí lắp chính xác, channel, công suất, PoE và băng tần cần khảo sát RF/capacity; không suy số AP từ số VLAN.
- RADIUS/PKI là thành phần thiết kế để xác thực người dùng/thiết bị; địa chỉ mới do Người 1 cấp trong kế hoạch hạ tầng. Không tự biến SRV01/SRV02 hiện tại thành RADIUS đã triển khai hoặc dùng lại AUTO01.
- Chọn local switching tại AP cho cả ba site để giữ gateway/ACL và Internet breakout tại site. CAPWAP quản lý AP vẫn tới WLC HQ; traffic người dùng ra VLAN tại switch địa phương, không bắt buộc vòng qua HQ.

```mermaid
flowchart LR
    U[Client Corp / Guest / IoT] --> AP[AP group tại mỗi site]
    AP -->|802.1Q, local switching| ACC[Access switch]
    ACC --> DIST[Gateway VLAN tại site]
    DIST --> P[ACL / dịch vụ / local breakout]
    AP -. CAPWAP qua mạng định tuyến .-> WLC[WLC A/B tại HQ]
    WLC -. Xác thực .-> AAA[RADIUS + PKI dự kiến]
```

Local switching và central switching là hai lựa chọn khác nhau; chỉ central switching mới tunnel data người dùng tới controller. Thiết kế chọn local switching. [Cisco FlexConnect](https://www.cisco.com/c/en/us/td/docs/wireless/controller/8-5/config-guide/b_cg85/flexconnect.html)

## SSID → role → VLAN

| SSID đề xuất | Role / cách gán | VLAN tại site | Chính sách liên quan |
|---|---|---|---|
| TVI-CORP | Exec/Finance được RADIUS trả role | 10 | CORP; allow-list theo access-policy |
| TVI-CORP | R&D/Engineering được RADIUS trả role | 20 | CORP; giữ subnet riêng từng site |
| TVI-CORP | Logistics/Operations được RADIUS trả role | 30 | CORP; không gộp ba site thành một L2 domain |
| TVI-GUEST | WLAN/profile Guest cố định | 40 | Internet-only; chỉ ngoại lệ DHCP/DNS đã quy định |
| TVI-IOT | AP group/zone được duyệt, danh tính thiết bị nếu hỗ trợ | 50, 150; HN/DN có thêm 151/152 | Chỉ dịch vụ IoT được duyệt; thiếu endpoint thì default deny |

VLAN 70 dành server, VLAN 99 quản trị, VLAN 999 blackhole: không gán các VLAN này cho wireless user. VLAN 60 voice không tự mở thành SSID voice khi chưa có yêu cầu/phê duyệt tương ứng.

Tên SSID là đề xuất; VLAN ID là các ID đã có, không tạo VLAN hoặc đổi subnet khi viết tài liệu này. Một SSID dùng cùng tên ở nhiều site vẫn lấy subnet của site đó.

| Site | VLAN 10 | VLAN 20 | VLAN 30 | VLAN 40 | IoT zones hợp lệ |
|---|---|---|---|---|---|
| HQ | 10.10.20.0/23 | 10.10.4.0/22 | 10.10.22.0/24 | 10.10.16.0/22 | 50, 150 |
| HN | 10.20.14.0/25 | 10.20.8.0/23 | 10.20.10.0/23 | 10.20.12.0/23 | 50, 150, 151, 152 |
| DN | 10.30.15.0/25 | 10.30.14.0/24 | 10.30.4.0/22 | 10.30.12.0/23 | 50, 150, 151, 152 |

IPv6 dùng prefix /64 của đúng dòng VLAN trong IP plan. Không suy prefix từ cách viết subnet IPv4. Gateway theo IP plan và D11; giới hạn VRRPv3 IPv6 trong T03 vẫn tồn tại, tài liệu wireless không sửa hoặc che lỗi đó.

## Luồng 802.1X/RADIUS dự kiến

1. Client associate vào TVI-CORP; AP/WLC đóng vai trò authenticator theo nền tảng được chọn.
2. Trao đổi EAP, đề xuất EAP-TLS với kiểm tra certificate và identity. PKI/certificate lifecycle là yêu cầu triển khai sau, chưa có trong lab.
3. RADIUS kiểm tra role và trả VLAN đúng site/profile. Trường VLAN tham khảo gồm Tunnel-Type = VLAN, Tunnel-Medium-Type = IEEE-802, Tunnel-Private-Group-ID = VLAN ID. [RFC 3580, mục 3.31](https://www.rfc-editor.org/rfc/rfc3580.html#section-3.31)
4. Authenticator chỉ chấp nhận role/VLAN trong danh sách được duyệt cho AP group; identity/role không hợp lệ thì từ chối, không fallback vào VLAN Corp mặc định.
5. Client nhận DHCPv4 từ scope đúng VLAN qua relay gateway; IPv6 theo RA/SLAAC và DNS policy đã chốt.
6. Gateway áp access-policy cho cả hai stack. Xác thực wireless thành công không thay thế ACL/phân đoạn.

TVI-GUEST dùng profile riêng với client isolation và Internet-only; cơ chế onboarding/credential chưa chốt, không tuyên bố captive portal hoặc Guest authentication đã chạy. IoT có 802.1X dùng identity thiết bị; thiết bị không hỗ trợ cần phương án credential riêng được review, không tự mở vào Corp hoặc dựa vào MAC làm bằng chứng xác thực mạnh.

## CAPWAP và mạng access

AP cần đường quản lý tới WLC, DNS/NTP phù hợp và CAPWAP UDP 5246/5247 theo nền tảng. Các flow này là yêu cầu thiết kế để review firewall, chưa được thêm thành rule allow đang triển khai. [Cisco AP connectivity](https://www.cisco.com/c/en/us/td/docs/wireless/controller/8-7/config-guide/b_cg87/m_ap_connectivity_to_wlc.html)

Checklist Người 2 đối chiếu trước khi có cấu hình thật:

- Port AP là trunk cho local switching; allowed list chỉ chứa user VLAN cần thiết tại AP group và VLAN quản trị AP 98 có tag theo đề xuất D22. Giữ native 999 ngoài allowed list. Không dùng mẫu port PC giới hạn 2 MAC và 15 pps cho AP. Tính giới hạn riêng theo số client và tải DHCP tối đa, chỉ cho phép CAPWAP đến WLC, DHCP/DNS/NTP đến máy chủ được chỉ định. Xem design/capacity-plan.csv.
- Chọn tagging/native management nhất quán với D16 (native 999 không dùng truyền user); xác minh AP hỗ trợ tagged management trước khi phát cấu hình.
- Không copy giới hạn port-security 2 MAC của cổng PC sang port AP: AP local switching có nhiều MAC client.
- Trust DHCP/DAI/RA theo hướng và nguồn thực tế. Port AP mang client không được coi là nguồn router/DHCP server hợp lệ chỉ vì là trunk.
- Guest/IoT wireless không được vượt chính sách wired cùng zone; chặn RA/DHCP giả từ client theo khả năng FHS thực tế.
- Không tự sửa trunk hiện tại của campus; vị trí AP/port là mục thiết kế chờ Người 2 đối chiếu link map.

## Dự phòng và giới hạn

Thiết kế WLC A/B không chứng minh failover không gián đoạn. Khi WAN tới HQ mất, local switching có thể giữ đường dữ liệu địa phương, nhưng session mới/re-auth phụ thuộc chế độ xác thực và cache thực tế; không cam kết tiếp tục authentication nếu chưa kiểm tra. Dịch vụ DHCP/DNS tại HQ vẫn phụ thuộc WAN và dự phòng dịch vụ.

Không có bằng chứng AP join, CAPWAP capture, dynamic VLAN, roaming, WPA3, Wi-Fi 6/7 RF/capacity hoặc controller HA. T16 đánh giá sơ đồ/luồng/giới hạn; không dùng ping wired làm PASS wireless triển khai.

## Phiếu review T16

| Việc cần xác nhận | Owner | Trạng thái |
|---|---|---|
| VLAN/site/subnet và phạm vi IoT zone khớp canonical | Người 1 + Người 2 | Người 2 REVIEWED 19/12: khớp ([review](wireless-review-member2-2026-12-19.md)); [đã đối chiếu kỹ thuật 20/12](../tests/evidence/offline/T16_design_2026-12-20.md), chờ nhóm xác nhận |
| Port/trunk/AP group, MAC limits và FHS phù hợp local switching | Người 2 | REVIEWED 19/12 ([review](wireless-review-member2-2026-12-19.md)); còn chờ chốt VLAN quản trị AP |
| SSID/role, Guest/IoT policy, PKI/RADIUS và CAPWAP flows | Người 4 + nhóm | DRAFT_READY_FOR_REVIEW |
| Đối chiếu WAN/local breakout và failure modes | Người 3 + Người 4 | Đã đối chiếu B12 và T16, chờ thử PAT thực tế tại T07 |

Không thay trạng thái toàn T16 thành PASS chỉ vì đã viết xong tài liệu; các phần SD-WAN/MPLS/EVPN và ZTNA có owner/phạm vi review riêng.
