# Design — Người 1 điều phối

`ip-plan.csv` và `link-map.csv` (design-v1 DRAFT) được sinh bởi `tools/gen_design.py`; sơ đồ sinh bởi `tools/gen_diagram.py`. Không sửa tay CSV: sửa script rồi chạy `python3 design/tools/gen_design.py && python3 design/tools/gen_diagram.py`. Đọc `design-v1.md` (quy tắc) và `requirements.md` (requirement matrix). Người 4 điền access policy. Trạng thái ban đầu DRAFT, chỉ chuyển APPROVED sau review.

- `diagrams/`: file `.drawio` và ảnh export của topology logic/vật lý.
- Inventory chuẩn duy nhất: `../automation/inventory.yaml` do Người 5 quản lý.
- Không tự suy IP từ VLAN; đối chiếu `task_assignment.md` trước khi cấu hình.

## Địa chỉ đã nhận ngày 03/12

Nguồn: bộ địa chỉ host owner gửi trong phiên làm việc. D18 trong design/decisions.md và bộ CSV từ generator là nguồn địa chỉ hiện tại. Bảng dưới lưu lại đầu vào đã nhận.

| Đối tượng | IPv4 | IPv6 / gateway |
|---|---|---|
| TVI-HQ-SRV01 | `10.10.2.11/25` | `2001:db8:10:70::11/64` |
| TVI-HQ-SRV02 | `10.10.2.12/25` | `2001:db8:10:70::12/64` |
| HQ SERVERS, VLAN 70 | `10.10.2.0/25`, gateway `10.10.2.1` | `2001:db8:10:70::/64`, gateway link-local `fe80::1` |
| HQ MANAGEMENT, VLAN 99 | `10.10.1.0/25`; AUTO01 `10.10.1.20` | Đối chiếu IP plan canonical hiện tại |
| HN MANAGEMENT, VLAN 99 | `10.20.1.0/25` | Đối chiếu IP plan canonical hiện tại |
| DN MANAGEMENT, VLAN 99 | `10.30.1.0/25` | Đối chiếu IP plan canonical hiện tại |

Gateway management, VLAN client và link/interface đối chiếu design-v1 hiện tại; scope DHCP vẫn cần Người 4 và owner gateway thống nhất. `fe80::1` phải gắn đúng interface server khi triển khai; không đổi thành một gateway global tự suy ra. `AUTO01` là địa chỉ nguồn quản trị được giữ chỗ; không tự thêm nó làm thiết bị đích trong inventory của Người 5.

## Access policy v1 — Người 4

Đọc [bàn giao Người 4](../docs/member4-handoff.md) và [kế hoạch dịch vụ HQ](../configurations/services/README.md). `access-policy.csv` là ý định chính sách theo thứ tự, **không phải cấu hình CLI có thể apply**. Mỗi dòng hiện là DRAFT; `device_interface` ghi nơi thực thi. ACL tại SVI do `configurations/generator/gen_n4.py` sinh theo đúng thứ tự dòng của file này.

| Zone/object | Định nghĩa cần resolve theo design-v1 |
|---|---|
| CORP | VLAN 10/20/30 tại ba site; mỗi subnet lấy từ IP plan |
| GUEST / IOT | VLAN 40 / các VLAN IoT đã được duyệt; prefix theo IP plan canonical, chờ review |
| MANAGEMENT | IPv4: `10.10.1.0/25`, `10.20.1.0/25`, `10.30.1.0/25`; AUTO01 `10.10.1.20`; management IPv6 theo IP plan, chờ review |
| HQ_SERVICE_NODES | IPv4 `10.10.2.11` và `10.10.2.12`; IPv6 `2001:db8:10:70::11` và `2001:db8:10:70::12`; chỉ các host này |
| HQ_DHCP_SERVERS / HQ_DNS_SERVERS / HQ_NTP_SERVERS / HQ_SYSLOG_SERVERS | Hai endpoint dịch vụ trên HQ_SERVICE_NODES; IPv4/IPv6 tương ứng từng dòng |
| DHCP_CLIENTS | Các VLAN có scope DHCPv4 được duyệt; bao gồm Guest; loại VLAN 999 |
| LOCAL_DHCP_RELAY / SITE_DHCP_RELAYS | Gateway relay tại VLAN tương ứng / tập địa chỉ relay của ba site |
| LOCAL_IPV6_GATEWAYS / SAME_LINK_CLIENTS / SAME_LINK_ENDPOINTS | Phạm vi từng link; cho phép multicast cần thiết cho RA/ND; không mở RA xuyên site |
| NTP_CLIENTS | CORP + IOT + VOICE + MANAGEMENT + thiết bị hạ tầng; không gồm Guest |
| VOICE | VLAN 60 tại ba site |
| LOCAL_FHRP_PEERS / LOCAL_FHRP_GROUP | DIST01 và DIST02 trên cùng SVI / 224.0.0.102 (HSRPv2) và FF02::12 (VRRPv3, protocol 112) |
| LOCAL_DHCPV6_SERVER | DIST trên cùng link, FF02::1:2; chỉ cấp DNS |
| NETWORK_LOOPBACKS / DC_TENANT | `10.S.0.0/27` và /64 tương ứng / `10.10.204.0/22` và VLAN 110, 120 IPv6 |
| MANAGED_NETWORK_DEVICES | IP thiết bị thật từ inventory do Người 5 quản lý; không dùng VIP FHRP |
| LAB_TRAFFIC_PATH / LAB_ENDPOINTS | Router trung gian hợp lệ / endpoint tham gia flow đã được cho phép; chỉ ICMP lỗi cần thiết |
| ENTERPRISE_INTERNAL | Tất cả prefix campus/DC/transit/management của doanh nghiệp ở cả ba site |
| INTERNET_SIMULATION | Endpoint web thuộc ISP/Internet mô phỏng đã được Người 3 xác định; không đồng nghĩa `any` |
| ALL_LAB_ZONES / ALL_DESTINATIONS | Các nguồn lab thuộc policy / mọi đích sau khi áp dụng ngoại lệ; default deny tại ranh giới inter-zone |

- `ip_family` là `4` hoặc `6`; `destination_port` dùng `;` để liệt kê port. Với ICMP, `type:` biểu thị loại thông điệp, không phải TCP/UDP port; `any` chỉ dùng với protocol `ip`.
- Resolve object thành host/prefix chính xác trước khi viết ACL. Mọi ALLOW cần return path: firewall stateful dùng established/related; ACL stateless cần ACE chiều về giới hạn theo flow và test hai chiều. Không dịch bảng này trực tiếp thành một ACL áp lên mọi cổng.
- DHCP ban đầu cần xử lý nguồn 0.0.0.0/broadcast; relay reply tới UDP 67 khác reply tới client UDP 68. Người 2 giữ DHCP snooping/DAI và chống RA giả tại L2 theo khả năng image.
- Chưa có business application hoặc IoT collector được duyệt: default deny; bổ sung host/port cụ thể và review trước khi mở. Giới hạn Guest web 80/443 là mặc định đề xuất v1, cần nhóm review nếu demo cần protocol khác.
- DNS/NTP reply và Syslog phải qua được chiều về theo transport; không áp default deny inter-zone làm hỏng OSPF/BGP/IPsec của Người 1/3. Policy control-plane routing/tunnel do đúng owner quản lý.
- Tailscale dùng để quản trị lab; không đưa corporate/branch traffic qua Tailscale để làm bằng chứng WAN hoặc bỏ qua segmentation.
