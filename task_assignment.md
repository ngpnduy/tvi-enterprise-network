# Assignment 2 — Kế hoạch thống nhất cho 5 thành viên

**Phiên bản:** 01/12/2026. **Mốc hoàn thành nội bộ:** 14/12/2026. **Mốc cuối kế hoạch sau khi dời 1 ngày:** 21/12/2026. **Hạn nộp đã thông báo trước đó:** 20/12/2026; việc dời kế hoạch không xác nhận hạn nộp chính thức được gia hạn. Mọi thời gian trong tài liệu là giờ Việt Nam.

## 1. Mục tiêu và điều kiện thực hiện

- 02–14/12: hoàn thành cấu hình, automation và kiểm thử; báo cáo, đóng gói nộp bài và lịch demo chi tiết sẽ lên kế hoạch sau. Mục tiêu sớm: bản chức năng đầy đủ ngày 11/12.
- 15–21/12: kiểm tra độc lập, sửa lỗi phát hiện khi diễn tập, tập demo và nộp. Không dùng tuần này để bắt đầu một chức năng đã biết từ trước.
- Đây là kế hoạch mục tiêu, không phải cam kết thời gian bất kể điều kiện. Giả định mỗi người dành khoảng 3–4 giờ tập trung/ngày trong giai đoạn triển khai, có phiên tích hợp chung, có máy x86 đủ tài nguyên và image phù hợp từ đầu.
- Thành viên được ký hiệu Người 1–5; nhóm gán tên thật tương ứng trước khi bắt đầu. Mã việc N1.1 là việc số 1 của Người 1, tương tự cho các thành viên còn lại. Người 1 điều phối kỹ thuật; Người 4 quản lý host, snapshot/export lab; Người 5 quản lý automation trên macOS và tổng hợp bộ nộp. Không giao toàn bộ báo cáo cho Người 5.
- Kế hoạch không đồng nghĩa lab/code đã được triển khai. Những địa chỉ và phương án bên dưới là chuẩn thiết kế đầu vào; nhóm phải kiểm thử trên image thực tế.

## 2. Chốt phương án kỹ thuật

| Nội dung | Quyết định mặc định | Người chịu trách nhiệm |
|---|---|---|
| Nền tảng | GNS3 + GNS3 VM/server trên máy Windows x86 của Người 4 (không dùng máy phòng lab); một bản tích hợp chung, các bản thử nghiệm riêng. Chốt cùng phiên bản client/server sau kiểm tra ngày đầu | Người 4 |
| Máy chạy | Host Windows của Người 4 có 16 GB RAM; kiểm tra CPU/ảo hóa/SSD, đo footprint và bắt đầu với lab nhỏ. Chạy module theo lượt khi cần; chưa bảo đảm topology đầy đủ chạy đồng thời. Người 5 làm automation trực tiếp trên Mac | Người 4 + Người 1 |
| Image | IOSv/IOSvL2 cho campus/WAN; vEOS-lab cho fabric DC. Dùng image được phép sử dụng, ghi rõ phiên bản và kết quả kiểm tra tính năng; không mặc định IOSv hỗ trợ EVPN | Người 4 quản lý; Người 2/3 kiểm tra tính năng |
| Campus | Collapsed core ở cả ba site; mỗi site 2 distribution/core L3, 2 access, 2 WAN edge. Client đại diện thay vì hàng nghìn VM | Người 1 + Người 2 |
| Dự phòng L2/L3 | Rapid-PVST+, LACP, HSRP cho IPv4; VRRPv3 cho IPv6 nếu image hỗ trợ. Kiểm tra IPv6 FHRP ngày đầu, chọn image thích hợp trước khi nhân bản | Người 2 |
| IGP | OSPFv2 cho IPv4, OSPFv3 cho IPv6; area 0 riêng trong từng site, không kéo adjacency IGP qua Internet. Tách process/miền DC nếu cần | Người 1 |
| WAN | Hai ISP mô phỏng; eBGP edge–ISP; overlay IPsec giữa HQ và từng chi nhánh có đường dự phòng; BGP trao đổi prefix doanh nghiệp qua overlay. IPv6 qua tunnel phải được thử từ đầu | Người 3 |
| Data Center | Ưu tiên triển khai; áp dụng nhánh giới hạn ở phần 2 nếu không có image/tài nguyên khả dụng. Spine–Leaf 2 spine + 2 leaf tại HQ; OSPF underlay và MP-BGP EVPN control plane, VXLAN data plane; không kéo VLAN campus xuyên ba site | Người 3; Người 1 hỗ trợ |
| Internet | Local breakout tại từng site; NAT/PAT IPv4 trên edge. Internet có thể là mạng server mô phỏng; địa chỉ documentation không dùng như IP Internet thật | Người 3 + Người 4 |
| Dịch vụ | Hai node Linux dịch vụ tại HQ, DHCP failover/HA phù hợp phần mềm, DNS dự phòng; NTP và Syslog. DHCP relay tại gateway VLAN của các site | Người 4 |
| Bảo mật | ACL theo ma trận Corp/Guest/IoT/Management; DHCP Snooping, DAI, Port Security; SSH quản trị; bảo vệ IPv6 tương ứng thay vì chỉ chặn IPv4 | Người 2 + Người 4 |
| QoS | DSCP EF cho voice, AF31 cho video theo checklist đề; LLQ cho voice trên WAN, tạo nghẽn có kiểm soát để kiểm chứng | Người 4; Người 3 cung cấp WAN interface |
| Automation | Python + Netmiko + PyYAML; inventory và payload YAML bên ngoài; secrets qua biến môi trường/getpass; provision theo vai trò, backup và state trước–sau, logging, xử lý lỗi, chạy lại an toàn | Người 5 |
| Tài liệu | Markdown cho kế hoạch/IP/test, Draw.io cho sơ đồ, một báo cáo tiếng Anh xuất PDF; Git quản lý text/config/code, file topology export theo mốc | Người 1 điều phối, tất cả viết |

**Quan trọng về dự phòng:** không ghép một LACP port-channel qua hai switch độc lập khi chưa có stack/MLAG. Mỗi EtherChannel chỉ nối đúng hai đầu hỗ trợ; hai uplink tới hai distribution là hai kết nối/port-channel riêng, STP xử lý vòng lặp. Máy trạm một NIC vẫn có điểm lỗi ở access link; phải nêu giới hạn thay vì tuyên bố toàn hệ thống không còn mọi single point of failure. Server quan trọng cần đường kết nối dự phòng theo khả năng lab.

### Phạm vi công nghệ nâng cao đã chốt

Ưu tiên hoàn thành lab có thể kiểm chứng trong hai tuần. Đây là quyết định phạm vi của nhóm, không phải xác nhận miễn yêu cầu từ giảng viên. Các phần chỉ thiết kế hoặc không triển khai phải được ghi đúng trong báo cáo; không tuyên bố đã mô phỏng đầy đủ mọi công nghệ trong đề. Không có đầu việc chờ hỏi giảng viên để cả nhóm mới được làm tiếp.

| Công nghệ | Phạm vi đã chọn | Đầu ra và người phụ trách |
|---|---|---|
| EVPN-VXLAN | Triển khai fabric nhỏ 2 spine + 2 leaf, thử độc lập trước rồi nối HQ. Đây là hạng mục nâng cao ưu tiên triển khai | Người 3 thực hiện EVPN/VXLAN; Người 1 làm underlay; Người 4 hỗ trợ máy/image; cần routes, VTEP/VNI và traffic encapsulation |
| Dual ISP, IPsec, BGP, local breakout | Triển khai thật trong lab; đây là nền WAN chính | Người 3 cấu hình routing/tunnel/dự phòng; Người 4 cấu hình NAT và policy; test failover và đường đi |
| SD-WAN controller và MPLS provider core | Không dựng controller SD-WAN hoặc MPLS core; chỉ trình bày thiết kế, transport và policy dự kiến | Người 3 viết thiết kế và giới hạn. Không gọi BGP/IPsec là triển khai SD-WAN đầy đủ hoặc MPLS |
| ZTNA/SASE, NGFW thương mại | Chỉ thiết kế luồng identity, quyền theo ứng dụng và vị trí enforcement; không triển khai dịch vụ thương mại, cloud controller, TLS inspection/IPS | Người 4 viết thiết kế. Lab kiểm chứng ACL và phân đoạn mạng; không gọi ACL là ZTNA/NGFW |
| Micro-segmentation | Thực hiện phân đoạn VLAN và ACL giữa Corp/Guest/IoT/Management; không triển khai agent/policy theo từng workload | Người 2 + Người 4 thực hiện; nêu rõ đây là segmentation theo mạng, chưa phải micro-segmentation đầy đủ |
| Wireless/WLC/CAPWAP, Wi-Fi 6/7, dynamic VLAN | Chỉ thiết kế WLC/AP, SSID–VLAN, 802.1X/RADIUS và luồng CAPWAP; không dựng RF/AP vật lý, controller wireless hoặc demo dynamic VLAN | Người 4 chủ trì, Người 2 đối chiếu VLAN; ghi rõ không có bằng chứng CAPWAP join/roaming/RF thực |

**Quy tắc xử lý giới hạn lab:** không gọi công nghệ là bất khả thi chỉ vì chưa thử. Người 3 + Người 4 kiểm tra image/tài nguyên EVPN trước cuối ngày 03/12. Nếu có image nhưng RAM không đủ chạy đồng thời, giữ một lab DC riêng và chạy theo lượt; ghi giới hạn tích hợp. Nếu không có image dùng được hoặc không thể khởi động ổn định sau kiểm tra, chuyển EVPN sang thiết kế-only, ghi nguyên nhân và evidence vào `lab/environment.md`, cập nhật test T11 là `NOT_IMPLEMENTED` và các mốc tương ứng là đã điều chỉnh phạm vi, không phải PASS EVPN. Người 1 ghi quyết định vào `design/decisions.md`; không để EVPN chặn WAN/campus/automation. Các chức năng cơ bản trong 10 bước vẫn giữ nguyên; không âm thầm bỏ khi gặp lỗi.

## 3. Chuẩn đầu vào dùng chung — khóa cuối ngày 02/12

Người 1 không tự nghĩ mọi thứ một mình. Người 1 phát hành bộ chuẩn từ các lựa chọn dưới đây; Người 2 kiểm tra VLAN/gateway, Người 3 kiểm tra WAN/tunnel, Người 4 kiểm tra server/policy, Người 5 kiểm tra inventory.

### 3.1 Địa chỉ và định danh

| Site/phạm vi | IPv4 | IPv6 chỉ dùng lab/tài liệu | ASN |
|---|---|---|---|
| HQ | 10.10.0.0/16 | 2001:db8:10::/48 | 65010 |
| Hanoi | 10.20.0.0/16 | 2001:db8:20::/48 | 65020 |
| Da Nang | 10.30.0.0/16 | 2001:db8:30::/48 | 65030 |
| Transit/WAN tunnel | 10.255.0.0/16, cấp /30 không trùng | 2001:db8:ff::/48 | — |
| ISP-A / ISP-B | Documentation ranges, quản lý riêng không trùng | 2001:db8:a::/48 / 2001:db8:b::/48 | 65100 / 65200 |
| DC EVPN | Prefix thuộc HQ; loopback/routed subnet riêng | Thuộc prefix HQ, không trùng campus | 65040 cho control plane fabric |

2001:db8::/32 và các WAN documentation ranges không phải địa chỉ public để ra Internet thật. IPv6 mỗi VLAN /64; routed link cấp theo khả năng image đã kiểm tra. Chỉ quảng bá aggregate /16 hoặc /48 khi routing và route dự phòng bên trong thực sự đúng. Không redistribute toàn bộ OSPF/BGP hai chiều; Người 1/Người 3 lập prefix list cho các tuyến cần trao đổi.

| VLAN | Tên chuẩn | Quyết định |
|---|---|---|
| 10 | EXEC_FINANCE | Executive/Finance |
| 20 | RND_ENGINEERING | Engineering |
| 30 | LOGISTICS_OPS | Logistics |
| 40 | GUEST | Internet-only, ngoại lệ DHCP/DNS được ghi rõ |
| 50 | IOT | IoT khu vực đại diện |
| 60 | VOICE | Voice |
| 70 | SERVERS | Dịch vụ campus tại HQ |
| 99 | MANAGEMENT | Quản trị |
| 999 | BLACKHOLE | Cổng không dùng, shutdown, không cấp DHCP |

Cùng VLAN ID nhưng subnet khác nhau theo site. Không tạo một broadcast domain chứa 10.000 IoT: dành pool IoT đủ lớn và chia theo kho/khu vực bằng nhiều VLAN/subnet. Các VLAN 50/150/151… là các vùng khác nhau, có bảng ánh xạ rõ. VLSM phải căn theo số endpoint và tăng trưởng của từng nhóm, không cấp tất cả /24 theo thói quen. Người 1 lập bảng đầy đủ vào 02/12; mọi người dùng đúng bảng đó, không tự suy subnet từ VLAN ID.

- Hostname: `TVI-HQ-DIST01`, `TVI-HN-EDGE01`, `TVI-DN-ACC01`; spine/leaf, ISP và server có vai trò riêng. Thay mã nhóm nếu cần trước khi khóa, không đổi giữa chừng.
- Mỗi subnet IPv4: first usable = VIP, second usable = DIST01, third usable = DIST02 khi có FHRP. Pool DHCP loại toàn bộ địa chỉ hạ tầng/static.
- DIST01 root primary + gateway active, DIST02 root secondary + standby cho bản đầu. Có preempt/delay/tracking phù hợp; không chỉ hạ ưu tiên bằng tay để giả lập failover.
- Dành subnet management riêng mỗi site. Inventory quản trị dùng địa chỉ thiết bị thật, không dùng VIP HSRP.
- Interface map phải ghi từng link hai đầu, port, L2/L3, VLAN allowed, subnet và chủ sở hữu. Không tự cắm thêm link ngoài map.

### 3.2 Sáu file chuẩn

1. `design/decisions.md`: lựa chọn, phạm vi triển khai/thiết kế và giới hạn đã ghi nhận.
2. `design/ip-plan.csv`: site, VLAN, subnet, prefix, gateway, IP thiết bị, DHCP range, nhu cầu host, dự phòng tăng trưởng.
3. `design/link-map.csv`: hostname/port hai đầu, loại link, addressing, allowed VLAN, owner.
4. `design/access-policy.csv`: nguồn, đích, dịch vụ/port, allow/deny, IPv4/IPv6, lý do.
5. `automation/inventory.yaml`: hostname, management IP, port, platform, role, site; không chứa secret.
6. `tests/test-matrix.csv`: ID, requirement, điều kiện đầu vào, thao tác, kết quả mong đợi, người làm/review, evidence, PASS/FAIL/BLOCKED.

Người 1 chịu trách nhiệm tính nhất quán của 1–3; Người 4 của 4; Người 5 của 5–6. Đầu ra được công bố tại tag `design-v1`. Nếu cần sửa, ghi thay đổi và thông báo người bị ảnh hưởng, cập nhật version. “Đã đọc tin nhắn” không thay cho đọc đúng phiên bản file.

## 4. Phân công và ranh giới cấu hình

| Người | Việc chính | Phần được sửa | Không tự sửa |
|---|---|---|---|
| Người 1 — Thiết kế + IGP | Requirement map, IP, OSPFv2/v3, route LAN tới edge; tích hợp kỹ thuật | SVI addressing sau thống nhất Người 2, routed interface nội bộ, OSPF, tài liệu chuẩn | Trunk/STP, tunnel/BGP, ACL/NAT hoặc Python của người khác |
| Người 2 — LAN + gateway | VLAN/trunk/LACP/STP, HSRP/IPv6 FHRP, bảo mật L2 tại 3 site | Switching, FHRP, port security, snooping/DAI | Thay subnet/VLAN ID, đổi routing policy, tự bật DAI trước khi DHCP đúng |
| Người 3 — WAN + DC | ISP, BGP, IPsec, failover WAN, fabric EVPN-VXLAN | WAN addressing theo map, tunnel, BGP, EVPN/VXLAN | NAT/QoS/ACL của Người 4; thay management route hoặc IP plan |
| Người 4 — Host + services + security + QoS | Cài/vận hành host Windows, GNS3 VM, image, snapshot/export và đường truy cập từ xa; DHCP/DNS/NTP/Syslog/AAA; ma trận quyền; ACL/NAT/QoS; ZTNA/wireless design | Host/lab và service node, relay cùng Người 1/Người 2, ACL/NAT/QoS theo map, tài liệu security | Thay BGP/tunnel/OSPF hoặc cổng trunk |
| Người 5 — Python trên macOS + QA | Python/Netmiko trực tiếp trên Mac, inventory/code, baseline tự động, backups/logs, test matrix, packaging | Code và dữ liệu automation; cấu hình thiết bị chỉ trong payload đã thống nhất | Tự đẩy script vào toàn mạng; đổi AAA/VLAN/SSH đang dùng mà chưa có canary/rollback |

**Giảm tải Người 3:** Người 1 chịu phần underlay/địa chỉ và biên kết nối HQ–DC; Người 3 chịu EVPN control/data plane. Người 4 lo appliance, khởi động, snapshot và export lab. Người 1 hỗ trợ Người 3 debug sau khi IGP đạt ngày 05/12. **Giảm tải Người 5:** mọi người tự chụp evidence, viết báo cáo và làm test phần mình; Người 5 chỉ tổng hợp và chạy acceptance test chung.

### Bàn giao host và truy cập automation

- Người 4 chịu trách nhiệm Windows/VMware/GNS3 VM, image, bật/tắt máy, snapshot/export và lịch truy cập. Người 2 giữ phần LAN/FHRP, phối hợp cấu hình switch mẫu bật SSH; không chuyển vận hành host cho Người 2.
- Người 5 chạy Python + Netmiko trực tiếp trên macOS, không cần máy ảo Linux cá nhân. Người 4 và Người 5 phối hợp thiết lập đường truy cập từ Mac tới management IP/SSH port của thiết bị; SSH vào Windows hoặc mở được GNS3 GUI chưa chứng minh đường này hoạt động.
- Bàn giao hostname, IP, SSH port, platform/image version, evidence SSH, cách truy cập và khung giờ host hoạt động. Credentials chia sẻ riêng, không ghi vào repo. Người 5 xác nhận SSH từ Mac rồi mới chạy Netmiko.
- Khi chưa có đường truy cập, Người 5 vẫn làm code/test offline; test thiết bị ghi BLOCKED, không đánh dấu PASS. Không đổi deadline vì chuyển người phụ trách.
- Để Người 4 không phải thao tác thay cả nhóm, Người 1/2/3 tự cấu hình và kiểm thử module của mình trong phiên truy cập được thống nhất. Người 5 vẫn sở hữu inventory/test matrix và tổng hợp evidence.

### Việc chi tiết và tiêu chuẩn bàn giao

#### Người 1 — kiến trúc và IGP

- N1.1 (đến 02/12): requirement matrix, IP plan, link map, logical diagram; Người 2/Người 3/Người 4 review; đầu ra `design-v1`.
- N1.2 (02–04/12): dựng mẫu OSPF trên 2 router, IPv4+IPv6, loopback, passive interface; không cần chờ LAN hoàn chỉnh. Dùng subnet transit đã khóa, endpoint stub thuộc dải dành cho thử nghiệm.
- N1.3 (04–05/12): áp dụng IGP vào campus; chờ Người 2 bàn giao VLAN/SVI vật lý hoạt động tại site cần tích hợp, không phải chờ cả ba site.
- N1.4 (06–09/12): cùng Người 3 kiểm tra route overlay, giới hạn redistribution, DC underlay và routed boundary; hỗ trợ thử EVPN.
- N1.5 (10–12/12): review failover, diagram cuối, executive summary/architecture/IP/IGP trong report.
- Done: route mong đợi hiện đúng, loopback/site subnet reachable cả hai stack, không quảng bá user LAN bằng adjacency ngoài ý muốn, config/report khớp.

#### Người 2 — LAN và FHRP

- N2.1 (đến 03/12): lab nhỏ 2 distribution + 1 access + client; thử VLAN/trunk/LACP/STP/FHRP/IPv6. Đây là mẫu, không cần WAN.
- N2.2 (03–04/12): hoàn thiện mẫu HQ; test mất một member LACP và mất gateway active. Bàn giao HQ ngay khi đạt, không giữ lại đến khi xong cả ba site.
- N2.3 (04–05/12): nhân bản cấu trúc cho HN/DN, đổi đúng IP/hostname từ bảng; kiểm tra lại từng site, không copy nguyên config HQ.
- N2.4 (06–07/12): bật snooping/DAI/port security sau khi Người 4 xác nhận DHCP; static host có binding/ARP policy phù hợp. Trust đúng port, không trust toàn bộ trunk tùy tiện.
- N2.5 (08–12/12): test failover/security L2, export config, viết phần LAN/HA; đối chiếu SSID–VLAN trong thiết kế wireless, không dựng wireless lab.
- Done: switching không loop, STP root đúng, gateway failover thật, user không bị DAI chặn do sai cấu hình; có bằng chứng trước/trong/sau.

#### Người 3 — WAN và DC

- N3.1 (đến 02/12): kiểm tra BGP/IPsec/QoS attachment khả dụng và 2-node EVPN proof-of-concept; xác nhận image, RAM và tunnel IPv6.
- N3.2 (02–04/12): lab edge–ISP–edge với loopback giả lập LAN, BGP/tunnel/route filter; không chờ campus. Viết thứ tự cấu hình, rollback và sơ đồ tunnel.
- N3.3 (05–07/12): nối các site đã sẵn sàng; first HQ–HN rồi HQ–DN; thêm đường dự phòng, cung cấp interface và MTU cho Người 4.
- N3.4 (05–09/12): fabric 2 spine/2 leaf; Người 1 phụ trách underlay, Người 3 EVPN/VXLAN; test route EVPN và lưu lượng encapsulated. Dựng/kiểm tra module riêng trước, nối HQ sau.
- N3.5 (09–12/12): failover WAN, Internet breakout cùng Người 4, evidence và report WAN/DC.
- Done: BGP established chưa đủ; phải có route đúng, tunnel counters tăng, traffic hai chiều, IPv6 theo plan, failover và DC data-plane chạy được.

#### Người 4 — host và services/security/QoS

- N4.0 (đến 02/12, duy trì suốt dự án): cài/vận hành VMware và GNS3 VM trên máy Windows 16 GB RAM; kiểm tra CPU/ảo hóa/SSD và mức tải thực, thống nhất image/version. Phối hợp Người 2 dựng switch mẫu bật SSH; cập nhật `lab/environment.md`, bàn giao cách truy cập thiết bị từ Mac, khung giờ máy hoạt động và snapshot/export. Chưa coi máy đủ chạy toàn topology trước khi đo thực tế.

- N4.1 (đến 03/12): access policy; Linux services thử độc lập với client trên mạng thử; payload AAA/NTP/Syslog/banner chuyển Người 5; phương án ZTNA/SASE/wireless.
- N4.2 (03–05/12): server HQ + DHCP scopes, relay HQ và thử branch bằng transit tạm trên LAB RIÊNG; không để route tạm lọt vào bản tích hợp. DNS/NTP/Syslog kiểm tra độc lập.
- N4.3 (06–08/12): sau khi WAN đạt, kiểm thử DHCP/DNS từ branch; NAT và ACL allow-list theo ma trận IPv4/IPv6; Người 2 bật L2 security sau đó.
- N4.4 (03–04/12 chuẩn bị, 08–10/12 tích hợp): viết QoS policy trên lab hai router; tích hợp khi Người 3 chốt WAN port/tunnel, kiểm tra vị trí phân loại trước/sau encryption. Test voice/video và traffic nền.
- N4.5 (10–12/12): test âm/dương security, failover services, report; bàn giao traffic generation và cách xem counters để người khác demo được.
- Done: Guest bị cấm nội bộ nhưng vẫn dùng đúng DNS/DHCP được cho phép; IoT chỉ tới dịch vụ duyệt; IPv6 không bypass ACL IPv4; QoS có tải và bằng chứng.

#### Người 5 — Python trên macOS và kiểm thử tích hợp

- N5.1 (đến 02/12): chuẩn bị Python + Netmiko trực tiếp trên macOS bằng venv; hoàn thiện inventory và khung test matrix từ thông tin thiết bị/version Người 4 và Người 2 bàn giao. Kiểm tra SSH/Netmiko từ Mac khi có đường truy cập. Nếu chưa có thì ghi BLOCKED cho test thiết bị, tiếp tục code và test offline; không phải cài/vận hành host.
- N5.2 (02–04/12): Python chia chức năng load/validate inventory, connect, capture, build payload, apply, verify, save, log; test trên một switch. Fake/mock dùng kiểm tra logic offline, không thay bằng chứng lab thật.
- N5.3 (04–06/12): implement baseline/VLAN theo role; before/after running-config và interface brief; error handling, idempotency; cung cấp hướng dẫn dùng. IOS và EOS có adapter lệnh tương ứng, không gửi nguyên lệnh IOS cho mọi node.
- N5.4 (07–10/12): canary rồi từng site; sai credentials, timeout, một node chết, chạy lần hai; kiểm tra log không lộ secret. Backup read-only toàn bộ node khả dụng, provisioning chỉ role phù hợp.
- N5.5 (11–14/12): acceptance test từ test matrix, nhận lab export từ Người 4, tập hợp cấu hình/code/evidence và thử khôi phục; mỗi lỗi trả đúng owner, Người 5 không tự sửa cấu hình tất cả thiết bị.
- Done: script chạy được qua SSH thật; đầy đủ trước–sau; tự tạo thư mục trước khi cấu hình logging; file không ghi đè; lỗi một node không làm mất kết quả các node khác; kiểm tra phản hồi CLI trước khi báo thành công/lưu startup.

## 5. Ai phải chờ ai? Quy tắc áp dụng ngay

| Công việc | Được làm ngay | Chỉ phần nào phải chờ | Nếu đang bị chặn, làm gì |
|---|---|---|---|
| Người 2 làm VLAN/STP/FHRP | Lab nhỏ theo quy ước draft | Nhân bản/config chính thức chờ IP/link-map `design-v1` | Test failover mẫu, ghi lệnh kiểm tra, viết report |
| Người 1 làm OSPF | Hai router + loopback | Kết nối VLAN thật chờ Người 2 bàn giao site tương ứng | Test dual-stack/passive/route và chuẩn bị config site còn lại |
| Người 3 làm BGP/IPsec | Edge + ISP + loopback | End-to-end client chờ Người 1/Người 2 tại hai site liên quan | Test tunnel/failover, làm DC EVPN |
| Người 4 làm DHCP/DNS | Server + client lab riêng | Branch nhận DHCP HQ chờ routing WAN hoạt động | Viết scope, ACL matrix, thử QoS/AAA cục bộ |
| Người 5 viết Python | File mẫu, code và test offline trên Mac | Test thật chờ Người 4 bàn giao đường truy cập và Người 2 bật SSH; chạy toàn mạng chờ management reachable và owner cho phép cửa sổ thay đổi | Unit test, canary, error handling, tài liệu |
| Người 2 bật DAI | Soạn config và test nhỏ | Bản chính chờ DHCP snooping binding/địa chỉ tĩnh được xử lý | Kiểm tra trust port/binding và bổ sung evidence |
| Người 4 gắn QoS | Test interface lab riêng | WAN chính chờ Người 3 khóa interface/tunnel | Tạo traffic và kiểm tra DSCP |
| Report | Viết mục tiêu, lý do, sơ đồ từ ngày đầu | Kết luận “đã hoạt động” chờ test thật | Để mục evidence ở trạng thái pending, không bịa kết quả |

**Nguyên tắc:** chờ đầu vào để tích hợp không có nghĩa là chờ để bắt đầu học, soạn cấu hình hoặc thử nghiệm. Chỉ dùng cấu hình thử trên lab riêng; không đưa IP/route tạm vào bản chính.

## 6. Các mốc bắt buộc và người chịu trách nhiệm

**Kết quả đầu tiên cần có vào cuối ngày 02/12/2026; không đặt hạn bàn giao trước ngày 02/12.** Các ngày dưới đây là hạn hoàn thành, không phải ngày mới bắt đầu làm. Mỗi người chủ động làm song song theo phần 4–5; công việc nào đã đủ đầu vào thì triển khai ngay.

Mỗi kết quả có một người chịu trách nhiệm chính. Người hỗ trợ không thay thế trách nhiệm bàn giao của người chính. Bàn giao kèm cấu hình/code, kết quả kiểm thử và bằng chứng; chỉ đánh dấu đạt khi kết quả đã được kiểm tra.

### Mốc 1 — 02/12: Chốt thiết kế và môi trường

| Người chịu trách nhiệm | Kết quả phải có | Người hỗ trợ/kiểm tra | Ai dùng kết quả tiếp theo? |
|---|---|---|---|
| Người 1 | Bộ `design-v1`: quyết định kỹ thuật, IP/VLAN/gateway, link map và sơ đồ logic; phạm vi triển khai/thiết kế đã chốt tại phần 2 | Người 2, 3, 4, 5 kiểm tra phần liên quan | Cả nhóm dùng chung chuẩn để cấu hình |
| Người 2 | Kết quả kiểm tra image hỗ trợ VLAN/trunk/LACP/STP và FHRP IPv4/IPv6; switch mẫu khởi động được | Người 4 hỗ trợ môi trường; Người 2 bật SSH switch mẫu | Người 1 làm IGP; Người 5 thử automation |
| Người 3 | Danh sách image/version cho WAN/DC; kết quả thử khả năng BGP/IPsec/EVPN và tài nguyên cần dùng; lỗi còn lại có phương án xử lý | Người 1, Người 4 | Người 3 tiếp tục lab WAN/DC độc lập |
| Người 4 | Host Windows/GNS3 VM dùng được; image/version thống nhất; environment, đường truy cập và lịch host bàn giao cho Người 5; ma trận quyền truy cập v1, kế hoạch dịch vụ HQ, địa chỉ server, payload baseline dự kiến | Người 1 kiểm tra IP; Người 5 kiểm tra payload | Người 2 chuẩn bị trust ports; Người 5 viết provision |
| Người 5 | Python/Netmiko trên macOS sẵn sàng; inventory và test matrix; nhận thông tin môi trường và thử SSH từ Mac khi đường truy cập đã có | Người 4 bàn giao host/truy cập; Người 2 bật SSH switch | Người 5 bắt đầu backup/provision |

**Điều kiện đạt:** chuẩn thiết kế được thống nhất, môi trường chạy được và các kết quả kiểm tra image được ghi lại. Khả năng chưa xác minh phải ghi rõ, không coi là đã hoạt động. Những người đang chờ chuẩn chính thức vẫn thử nghiệm trên lab riêng; không tự đưa IP tạm vào bản tích hợp.

### Mốc 2 — 03/12: Các module chạy độc lập

| Người chịu trách nhiệm | Kết quả phải có | Đầu vào cần có |
|---|---|---|
| Người 1 | OSPF mẫu giữa hai router: IPv4/IPv6, loopback, passive interface và kiểm thử route | Image routing, IP plan |
| Người 2 | LAN mẫu: VLAN/trunk/LACP/STP và FHRP; có test chuyển gateway | Image switching, VLAN/gateway plan |
| Người 3 | WAN mẫu edge–ISP–edge với BGP và IPsec có traffic qua tunnel; kế hoạch hoàn thiện EVPN từ thử nghiệm image | Image WAN, ASN/tunnel plan; chưa cần LAN thật |
| Người 4 | DHCP/DNS chạy với client cục bộ; baseline AAA/NTP/Syslog/banner bàn giao Người 5; bàn giao đề cương thiết kế ZTNA/SASE/wireless theo phạm vi phần 2 | Linux node và subnet thử riêng |
| Người 5 | Python đọc inventory, SSH và backup/capture trạng thái một thiết bị thật; có log | Thiết bị SSH được và đường truy cập từ Mac do Người 4/Người 2 bàn giao |

**Điều kiện đạt:** từng module có bằng chứng chạy độc lập. Module lỗi không chặn việc độc lập của module khác; chỉ chặn bước tích hợp thực sự cần nó.

### Mốc 3 — 05/12: LAN và routing nội bộ cả ba site

| Người chịu trách nhiệm | Kết quả phải có | Người phối hợp |
|---|---|---|
| Người 2 | LAN HQ/Hanoi/Da Nang đúng VLAN/trunk/STP/LACP/FHRP; bàn giao từng site ngay khi đạt | Người 1 kiểm tra IP/gateway |
| Người 1 | OSPFv2/v3 tại ba site; loopback và subnet nội bộ liên lạc được; management route sẵn sàng trong từng site | Người 2 bàn giao LAN; Người 3 thống nhất biên edge |
| Người 4 | DHCP/DNS/NTP/Syslog HQ hoạt động; DHCP scopes và relay chi nhánh chuẩn bị xong, chưa tuyên bố DHCP xuyên site đạt khi WAN chưa thông | Người 1, Người 2 |
| Người 3 | Cấu hình WAN sẵn sàng ghép site; fabric DC đang hoàn thiện underlay/EVPN, hoặc đã ghi quyết định thiết kế-only theo giới hạn phần 2 | Người 1 hỗ trợ DC underlay; Người 4 hỗ trợ appliance |
| Người 5 | Python provision baseline/VLAN trên thiết bị thử; thu cấu hình và trạng thái trước–sau; inventory cập nhật theo lab | Người 2, Người 4 xác nhận payload |

**Điều kiện đạt:** ba site hoạt động nội bộ bằng IPv4/IPv6, có cấu hình đã lưu. Không cần đợi cả ba site mới bắt đầu tích hợp WAN: site nào đạt thì bàn giao ngay cho Người 3.

### Mốc 4 — 07/12: Kết nối ba site và dịch vụ xuyên site

| Người chịu trách nhiệm | Kết quả phải có | Người phối hợp |
|---|---|---|
| Người 3 | BGP/IPsec kết nối HQ–Hanoi và HQ–Da Nang; đường dự phòng WAN; route/tunnel counters đúng | Người 1 kiểm tra tuyến từ LAN |
| Người 1 | Kiểm tra route hai chiều, prefix filter và kết nối IPv4/IPv6 giữa các site; DC underlay bàn giao Người 3 | Người 3 |
| Người 4 | DHCP/DNS từ chi nhánh về HQ hoạt động; NAT/local breakout; ACL cơ bản theo ma trận IPv4/IPv6 | Người 3 cung cấp WAN interface; Người 1/2 hỗ trợ relay |
| Người 2 | DHCP Snooping/DAI/Port Security sau khi DHCP hoạt động; không chặn client hợp lệ | Người 4 xác nhận DHCP/binding |
| Người 5 | Python tiếp cận thiết bị ba site; baseline/VLAN/backup/logging chạy theo từng site có kiểm soát | Các chủ cấu hình xác nhận payload và thời điểm chạy |

**Điều kiện đạt:** lưu lượng được phép liên lạc qua ba site; dịch vụ xuyên site và local breakout hoạt động; cấu hình bảo mật cơ bản không làm hỏng DHCP/DNS.

### Mốc 5 — 09/12: DC theo phạm vi đã chốt, QoS và automation đầy đủ

| Người chịu trách nhiệm | Kết quả phải có | Người phối hợp |
|---|---|---|
| Người 3 | EVPN-VXLAN có control/data plane và test failover nếu nhánh triển khai khả thi; nếu dùng nhánh giới hạn phần 2 thì bàn giao thiết kế, evidence giới hạn và trạng thái NOT_IMPLEMENTED; WAN vẫn phải đạt | Người 1 hỗ trợ underlay/routed boundary; Người 4 hỗ trợ máy lab |
| Người 4 | QoS WAN có traffic gây nghẽn và counters; test allow/deny Guest/IoT/Management cả IPv4/IPv6 | Người 3 kiểm tra interface/tunnel và vị trí áp policy |
| Người 5 | Python đủ inventory, baseline/VLAN, before/after, backup, logging, xử lý lỗi và idempotency; có test node lỗi và chạy lần hai | Người 4 review payload; Người 2 kiểm tra tác động VLAN |
| Người 2 | Bằng chứng FHRP, LACP và bảo mật L2; sửa các lỗi phát sinh sau tích hợp | Người 1 kiểm tra routing khi failover |
| Người 1 | Đối chiếu IP/topology với lab; đối chiếu phạm vi phần 2 và phần còn thiếu, ghi lại nhánh xử lý EVPN nếu có giới hạn image/tài nguyên | Người 3, Người 4 |

**Điều kiện đạt:** QoS và automation có bằng chứng thực; EVPN có bằng chứng thực hoặc được ghi nhận rõ là phần chưa triển khai theo nhánh giới hạn ở phần 2. Không coi thiết kế-only là PASS thực nghiệm. Các phần chỉ thiết kế được kiểm tra tài liệu; không tính là test triển khai PASS. Nếu EVPN phải dùng nhánh giới hạn ở phần 2, ghi NOT_IMPLEMENTED và lý do.

### Mốc 6 — 11/12: Hoàn thành chức năng và kiểm thử chéo

| Người chịu trách nhiệm | Kết quả phải có | Người kiểm tra chéo |
|---|---|---|
| Người 1 | IP/IGP/kiến trúc đạt kiểm thử, cập nhật sơ đồ và bảng IP theo cấu hình cuối | Người 3 |
| Người 2 | L2/FHRP/security L2 đạt kiểm thử và có evidence | Người 1 |
| Người 3 | WAN/DC/overlay/failover đạt kiểm thử và có evidence | Người 1; Người 4 kiểm tra tương tác WAN policy |
| Người 4 | Services/ACL/NAT/QoS đạt kiểm thử; cập nhật các hạng mục nâng cao thuộc phạm vi mình | Người 2 kiểm tra services; Người 3 kiểm tra edge/QoS |
| Người 5 | Chạy bộ acceptance test chung; Python đạt test; tổng hợp PASS/FAIL/BLOCKED và lỗi giao từng người | Người 2 chạy lại script; Người 4 kiểm tra payload/bảo mật |

**Điều kiện đạt:** tất cả chức năng bắt buộc có test PASS, không còn lỗi chặn sử dụng hoặc sai chức năng. Nếu còn thiếu, ghi rõ người chịu trách nhiệm và hạn sửa trong mốc cuối; không đánh dấu hoàn thành chỉ vì đã gửi config.

### Mốc 7 — 14/12: Nghiệm thu phần triển khai

| Người chịu trách nhiệm | Kết quả phải có | Người phối hợp |
|---|---|---|
| Người 1 | Thiết kế/IP/IGP nhất quán với lab; xác nhận các lỗi kỹ thuật liên quan đã được xử lý | Người 2, Người 3 |
| Người 2 | Cấu hình LAN/FHRP/security L2 cuối; test lại sau reload/restore | Người 4 thao tác khôi phục; Người 5 điều phối test |
| Người 3 | Cấu hình WAN/DC cuối; kết nối và failover vẫn hoạt động sau restore | Người 1, Người 5 |
| Người 4 | Snapshot/export và thao tác restore host/lab; cấu hình dịch vụ/ACL/NAT/QoS cuối; kiểm tra lại dịch vụ và chính sách sau restore | Người 2, Người 3 |
| Người 5 | Lab export, code, startup-config và evidence cùng phiên bản; chạy lại test tổng, có bản sao khôi phục được | Người 4 cung cấp lab export; cả bốn người xác nhận phần mình |

**Điều kiện đạt:** phần triển khai và kiểm thử hoàn tất, có thể khôi phục và chạy lại. Kế hoạch chi tiết cho báo cáo, đóng gói nộp bài và tập demo sẽ lập sau theo yêu cầu của nhóm; không coi mốc này là đã hoàn thành những tài liệu chưa làm.

## 7. Python + Netmiko — phạm vi triển khai của Người 5

### Đầu vào

- `inventory.yaml`: hostname, host/IP, port, device_type, site, role. IP/interface/VLAN lấy từ design-v1.
- `baseline.yaml`: NTP/Syslog/banner, lựa chọn AAA an toàn đã thống nhất Người 4; không plaintext secret.
- `vlans.yaml`: VLAN ID/name và role/site áp dụng. Không tạo VLAN ở ISP/router chỉ vì có trong inventory.
- Credentials qua biến môi trường hoặc getpass, enable secret cũng phải xử lý ngoài source. Không log password, token hoặc connection object chứa secrets.

### Luồng thực thi

1. Validate inventory/payload; tạo thư mục logs/backups; chọn target.
2. SSH từng thiết bị, lấy running-config và interface brief BEFORE.
3. So sánh trạng thái hiện tại với desired state; xây danh sách lệnh cần thay đổi.
4. Ghi plan; chỉ apply trên target đã chọn. Cấu hình AAA phải giữ phương án console/local fallback đã thử.
5. Kiểm tra lỗi CLI và thu running-config/interface brief AFTER; xác minh VLAN/baseline mong đợi.
6. Chỉ lưu startup khi verify thành công. Nếu lỗi, ghi rõ failed, giữ evidence, hướng dẫn rollback; không tuyên bố backup là tự động rollback hoàn chỉnh.
7. Ghi summary success/failed/skipped; lỗi một node vẫn tiếp tục node khác; exit code phản ánh có lỗi.

Tên backup: dùng thư mục theo run-id với `before/` và `after/`, trong đó file `<hostname>_<timestamp>_backup.cfg`; interface output lưu riêng, không ghi đè. Capture cả hai lệnh trước/sau cho mọi node trong phạm vi, kể cả node chỉ backup. IOS/EOS dùng lệnh tương đương được ghi rõ trong adapter.

**Không nằm trong mục tiêu hai tuần:** GUI, dashboard web, tự sinh toàn bộ topology, hệ thống CI/CD phức tạp, framework automation riêng. Idempotency phải dựa trên trạng thái, không chỉ việc lệnh chạy lại không báo lỗi.

**Kiểm thử tối thiểu:** inventory lỗi; node timeout; sai credentials; CLI từ chối lệnh; lần đầu provision; lần hai không đổi; backup trước/sau; log không secret; router không nhận lệnh VLAN switch; failure không làm script báo tất cả thành công.

## 8. Test matrix tối thiểu

| ID | Test | Owner | Bằng chứng/điều kiện đạt |
|---|---|---|---|
| T01 | IP/VLSM/IPv6 | Người 1 | Không overlap, đủ capacity, bảng đúng cấu hình |
| T02 | VLAN/trunk/STP/LACP | Người 2 | Root/allowed VLAN/port-channel đúng; mất member vẫn thông |
| T03 | FHRP IPv4/IPv6 | Người 2 | Active/standby đúng, đổi gateway khi lỗi, đo packet loss/thời gian |
| T04 | DHCP/DNS tại 3 site | Người 4 | Renew lease đúng scope/gateway/DNS; query thành công |
| T05 | OSPF và loopback | Người 1 | Adjacency, route, ping IPv4/IPv6 từng site |
| T06 | BGP/IPsec | Người 3 | Peer UP, prefix đúng, counters tunnel tăng với traffic thật |
| T07 | WAN failure/local breakout | Người 3/Người 4 | Đường dự phòng hoạt động; traceroute/NAT đúng site |
| T08 | Guest/IoT/Management | Người 4 | Cả allow/deny, IPv4/IPv6; DHCP/DNS ngoại lệ đúng |
| T09 | Snooping/DAI/port security | Người 2 | Chặn tình huống trái phép nhưng traffic hợp lệ không bị chặn |
| T10 | QoS under load | Người 4 | EF/AF31, policy counters, nghẽn có kiểm soát; so sánh dữ liệu trước/sau |
| T11 | EVPN/VXLAN | Người 3/Người 1 | EVPN routes, VNI/VTEP đúng, encapsulated traffic; mất spine phù hợp vẫn thông |
| T12 | Python provision/re-run | Người 5 | Baseline/VLAN đúng; lần hai không thay đổi không cần thiết |
| T13 | Python exceptions/backup | Người 5 | Before/after, logs, lỗi một node không chặn các node khác |
| T14 | Reload/restore | Người 4 vận hành; Người 5 điều phối test; owners xác nhận | Startup-config và project export tái dựng đúng |
| T15 | Services redundancy | Người 4 | DNS dự phòng; DHCP failover không phát lease xung đột |
| T16 | Thiết kế SD-WAN/MPLS, ZTNA/SASE/NGFW, wireless | Người 3 + Người 4 | Review sơ đồ, luồng hoạt động và giới hạn; đây là review thiết kế, không phải test triển khai |

Đo failover trước/trong/sau, lưu timestamps và packet loss; checklist đề có mốc dưới 3 phút cho demo failover. Mục tiêu kỹ thuật nội bộ nên nhanh hơn nhưng không cam kết số giây trước khi đo. Không lấy một lần ping làm bằng chứng 99,99% uptime hoặc 10/40 Gbps thực tế.

## Nguồn và cơ sở

- PDF gốc: *Assignment 2 - Large Enterprise Network Design and Implementation.pdf*, 25 trang; bảng 10 bước trang 3–4, milestone/submission trang 4–5, rubric trang 6–8, automation trang 9–15, checklist trang 23–25. Đã đọc trong phiên làm việc. Hạn nộp 20/12 lấy từ thông tin trước đó của người dùng; mốc cuối kế hoạch 21/12 là kết quả dời toàn bộ lịch thêm một ngày theo yêu cầu ngày 01/12, không phải xác nhận gia hạn chính thức.
- GNS3, [Getting Started](https://docs.gns3.com/docs), [One server, multiple clients](https://docs.gns3.com/docs/getting-started/installation/one-server-multiple-clients): cơ sở lựa chọn VM/server dùng chung. Phiên bản cụ thể phải chốt sau kiểm tra môi trường.
- EVE-NG, [Not supported hardware](https://www.eve-ng.net/index.php/not-supported-systems-or-hw/): không chọn Mac Apple Silicon làm host EVE cho kế hoạch.
- EVE-NG, [Download](https://www.eve-ng.net/index.php/download/): Community cũ được ghi EOL; vì vậy kế hoạch không mặc định dùng bản Community theo hướng dẫn cũ trong đề.
- EVE-NG, [Arista vEOS](https://www.eve-ng.net/index.php/documentation/howtos/howto-add-arista-veos/): vEOS có footprint đáng kể tùy version; host hiện có 16 GB RAM, cần đo footprint thực tế và áp dụng nhánh giới hạn trong phần 2 khi cần.
