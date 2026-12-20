# T06/T07 · Phạm vi ngày 20/12/2026

Ảnh N2-dev cho thấy ISP-A và ba EDGE01. [HQ–HN](M3_HQ_HN_Tunnel1.md) và [HQ–DN](M3_HQ_DN_Tunnel.md) đã có ping tunnel IPv4/IPv6 5/5, đếm IPsec 24 mỗi chiều cho từng cặp và tuyến BGP tới chi nhánh. Chưa chứng minh đường B hoặc PAT.

Tách project N3-WAN-Demo theo [module WAN](../../../lab/modules/wan/README.md). Bật ISP-A, HQ-EDGE01 và HN-EDGE01 trước. Chỉ kiểm hai peer ISP tương ứng và Tunnel1 trong giai đoạn này. Sau đó bổ sung DN và đường B. Nối Gi0/3 giữa hai EDGE mỗi site. Dùng Loopback250 riêng từng router để kích hoạt aggregate. Thu trạng thái BGP hai họ, IKEv2 và delta IPsec, kiểm lọc default/prefix, MTU, route trước và sau sự cố theo [thủ tục](../../procedures/N3_wan_dc_tests.md).

Loopback250 không chứng minh chuyển tiếp từ máy trạm. Khi aggregate summary-only che /32 hoặc /128, kiểm route trả về đúng loopback trên edge còn sống trước khi diễn giải ping failover. T07 local breakout cần nguồn phía LAN thật, NAT và máy đích Internet. Không đưa Loopback250 vào project tích hợp.

## B2 · TVI-Final-Integrated · 20/12/2026

Cập nhật sau khi tạo bản tích hợp. Kịch bản N3-WAN-Demo bên trên là phương án dự kiến trước khi clone. Kiểm tra B2 thực tế dùng hai router của TVI-Final-Integrated. Nguồn là output IOS do người vận hành cung cấp, tổng hợp dưới đây.

Gi0/3 up/up hai đầu. Ping IPv4 giữa 203.0.113.1 và 203.0.113.2, IPv6 giữa 2001:DB8:A:FF::1 và 2001:DB8:A:FF::2 đều 5/5 mỗi chiều. Không tính lần ISP-B ping IP của chính nó.

| Router | Peer IPv4 / IPv6 | PfxRcd v4 / v6 | Tuyến ngoài AS đã cài, AD 20 |
|---|---|---|---|
| ISP-A AS65100 | 203.0.113.2 / 2001:DB8:A:FF::2 | 1 / 1 | 198.51.100.0/24, 2001:DB8:B::/48 |
| ISP-B AS65200 | 203.0.113.1 / 2001:DB8:A:FF::1 | 2 / 1 | 192.0.2.0/24, 203.0.113.16/28, 2001:DB8:A::/48 |

Đạt liên ISP dual-stack. Chưa xác minh lưu startup, EDGE, IPsec đường B, truy cập server hoặc chuyển tuyến khi mất đường A. T06 tổng thể vẫn mở.

## B3 · TVI-HQ-EDGE02 ↔ TVI-ISPB-R01 · 20/12/2026

Theo output IOS người vận hành cung cấp, Gi0/0 198.51.100.2 và Loopback0 10.10.0.4 đều up/up. Ping 198.51.100.1 và 2001:DB8:B:1::1 đều 5/5. AS 65010 nhận mỗi họ đúng một prefix từ AS 65200. Cả hai default route đều là eBGP AD 20. IPv4 qua 198.51.100.1, IPv6 qua FE80::E29:BAFF:FEC6:0 trên Gi0/0. Phía ISP-B có phiên Established nhận 0 prefix mỗi họ từ HQ. Peer liên ISP ở Active trong lượt kiểm tra tách ISP-A. Chưa kiểm tra truy cập Internet, lưu startup hoặc chuyển đường. T06 tổng thể vẫn mở.

## B4–B5 · WAN-B Hà Nội và Đà Nẵng · 20/12/2026

Kết quả từ console TVI-Final-Integrated do người vận hành cung cấp. Hai chi nhánh được kiểm tra lần lượt với ISP-B AS 65200 và HQ-EDGE02.

| EDGE02 | Gi0/0 và Lo0 up/up | Default IPv4 qua | Default IPv6 học từ | PfxRcd v4/v6 |
|---|---|---|---|---|
| HN AS65020 | 198.51.100.6, 10.20.0.4 | 198.51.100.5 | 2001:DB8:B:2::1 | 1/1 |
| DN AS65030 | 198.51.100.10, 10.30.0.4 | 198.51.100.9 | 2001:DB8:B:3::1 | 1/1 |

Mỗi chi nhánh ping ISP-B 5/5 cho từng họ. HQ 198.51.100.2 và 2001:DB8:B:1::2 ping từng chi nhánh và ngược lại đạt 5/5 cho từng họ, nguồn là WAN Gi0/0. Cả bốn default route eBGP có AD 20. HN ban đầu đã nhận prefix nhưng chưa có default trong bảng định tuyến. Kiểm tra lại thấy cả hai default được chọn và cài đặt. Đạt kết nối IP qua ISP-B, chưa chứng minh GRE/IPsec hoặc failover T07.

## B6 · GRE/IPsec HQ–Đà Nẵng qua ISP-B · 20/12/2026

TVI-Final-Integrated, tổng hợp từ console do người vận hành cung cấp. HQ-EDGE02 Tunnel2 (10.255.1.13, 2001:DB8:FF:4::1) và DN-EDGE02 Tunnel1 (10.255.1.14, 2001:DB8:FF:4::2) đều up/up. Ping từ mỗi đầu đạt 5/5 cả IPv4 và IPv6. Hai đầu báo IKEv2 READY giữa 198.51.100.2 và 198.51.100.10, AES-CBC-256, PRF và hash SHA256, DH14, PSK.

Trên HQ-EDGE02, lệnh `ping 10.255.1.14 source 10.255.1.13 repeat 100` đạt 100/100, RTT min/avg/max 2/2/7 ms. Đọc `show crypto ipsec sa | include #pkts` ngay trước và sau lượt ping tại HQ.

| Bộ đếm HQ | Trước | Sau | Chênh lệch |
|---|---:|---:|---:|
| encaps, encrypt, digest (mỗi bộ đếm) | 33 | 133 | +100 |
| decaps, decrypt, verify (mỗi bộ đếm) | 34 | 134 | +100 |

Đạt kiểm tra chuyển tiếp dual-stack và mã hóa đường HQ–DN qua ISP-B. Chưa xác nhận BGP trên tunnel, ưu tiên đường hoặc chuyển tuyến khi mất ISP-A.

## B7 · GRE/IPsec HQ–Hà Nội qua ISP-B · 20/12/2026

TVI-Final-Integrated, số liệu từ console người vận hành. Sau khi HN khởi động, phiên eBGP với 198.51.100.5 đã nhận 1 prefix ở giây 32 nhưng chưa có default trong RIB, ping 198.51.100.2 đạt 0/5. Lúc phiên đạt 3 phút 55 giây, default qua ISP-B đã cài và ping từ 198.51.100.6 đạt 5/5.

Tunnel1 HQ-EDGE02 (10.255.1.5, 2001:DB8:FF:2::1) và Tunnel1 HN-EDGE02 (10.255.1.6, 2001:DB8:FF:2::2) đều up/up. Ping IPv4 và IPv6 hai chiều đạt 5/5 từng lượt. IKEv2 giữa 198.51.100.2 và 198.51.100.6 READY hai đầu, AES-CBC-256, SHA256, DH14, PSK.

Tại HN, `ping 10.255.1.5 source 10.255.1.6 repeat 100` đạt 100/100, RTT min/avg/max 2/3/6 ms. Trước và sau ping, encaps/encrypt/digest tăng 33 → 133, decaps/decrypt/verify tăng 34 → 134. Đạt B7. HQ còn hiển thị SA DN READY nhưng không dùng trạng thái này để kết luận DN đang chuyển tiếp đồng thời. Chưa xác minh eBGP qua tunnel và failover.

## B8.4–B8.5 · eBGP và MTU HQ–HN qua ISP-B · 20/12/2026

Theo console TVI-Final-Integrated, HQ-EDGE02 AS65010 và HN-EDGE02 AS65020 thiết lập eBGP trên Tunnel1 ở cả IPv4 (10.255.1.5 ↔ 10.255.1.6) và IPv6 (2001:DB8:FF:2::1 ↔ 2001:DB8:FF:2::2). Cả hai đầu nhận 0 prefix qua tunnel và 1 prefix mỗi họ từ ISP-B. IPv4 xác nhận keepalive 5 s và hold 15 s ở hai đầu. RM-TUNNEL1-IN-V4/V6 đặt local-preference 150, khớp PL-SITE-HN tại HQ và PL-TVI-REMOTE tại HN theo từng họ địa chỉ.

HQ ping 10.255.1.6 có DF, size 1400 đạt 5/5 (RTT 3/4/5 ms), size 1401 timeout 0/5. Kết quả phù hợp biên MTU IPv4 1400 của tunnel. Không có thông báo ICMP giải thích nguyên nhân trong output. Đạt kiểm tra phiên và biên kích thước gói. Chờ prefix campus để xác minh thuộc tính trên tuyến thực và lựa chọn đường.

## B8.6 · eBGP và MTU HQ–Đà Nẵng qua ISP-B · 20/12/2026

Console TVI-Final-Integrated. DN-EDGE02 Tunnel1 up/up, ping 10.255.1.13 từ 10.255.1.14 đạt 5/5, IKEv2 READY giữa 198.51.100.10 và 198.51.100.2. HQ-EDGE02 Tunnel2 (AS65010) và DN-EDGE02 Tunnel1 (AS65030) thiết lập eBGP IPv4 10.255.1.13 ↔ 10.255.1.14 và IPv6 2001:DB8:FF:4::1 ↔ 2001:DB8:FF:4::2. Cả hai đầu nhận 0 prefix mỗi họ qua tunnel, 1 prefix mỗi họ từ ISP-B. IPv4 xác nhận keepalive 5 s và hold 15 s. Route-map inbound IPv4/IPv6 trên HQ khớp PL-SITE-DN, trên DN khớp PL-TVI-REMOTE, đều đặt local-preference 150.

HQ ping 10.255.1.14 với DF, 1400 byte đạt 5/5 (3/3/6 ms), 1401 byte timeout 0/5. Đạt B8.6 ở phạm vi phiên và kiểm tra MTU. HN Idle trong lượt này. T06 còn chờ xác minh route thực, thuộc tính BGP, lọc và chuyển tiếp liên site.

## B9 · DN-DIST01 ↔ DN-EDGE02 và quảng bá đến HQ · 20/12/2026

Trên TVI-Final-Integrated, DIST01 Gi1/2 ping EDGE02 Gi0/1 đạt 5/5 cho cả 10.30.0.46 và 2001:DB8:30:F004::2. OSPFv2 FULL hai đầu. DIST01 nhận default E2 metric 20 qua 10.30.0.46. EDGE02 học 10.30.0.1/32 qua OSPF, BGP đánh dấu suppressed cho /32 và tạo 10.30.0.0/16. HQ-EDGE02 chọn /16 từ 10.255.1.14, AS 65030, local preference 150 và cài vào bảng định tuyến.

Ban đầu, EDGE02 Gi0/1 báo `No Hellos (Passive interface)` trong OSPFv3, DIST01 Gi1/2 vẫn gửi Hello. Sau khi áp dụng `no passive-interface GigabitEthernet0/1` trong `ipv6 router ospf 30` trên EDGE02, hai đầu FULL. DIST01 nhận ::/0 E2 metric 20 qua Gi1/2. EDGE02 học 2001:DB8:30:FFFF::1/128 qua OSPFv3 metric 1, BGP đánh dấu suppressed cho /128 và tạo 2001:DB8:30::/48. HQ-EDGE02 nhận đúng một prefix IPv6 từ 2001:DB8:FF:4::2, chọn /48 với AS 65030, local preference 150 và cài tuyến qua Tunnel2.

B9 đạt trong phạm vi định tuyến hai họ địa chỉ từ DN-DIST01 đến bảng định tuyến HQ. Chưa chứng minh chuyển tiếp giữa các LAN hoặc failover.

## B10.5 · Đà Nẵng, bổ sung đường DN-L3-05 · 20/12/2026

Theo console TVI-Final-Integrated, cả ba cặp DIST01–DIST02, DIST01–EDGE02 và DIST02–EDGE02 đều FULL hai chiều với OSPFv2 và OSPFv3 process 30. DIST02 Gi1/2 ping EDGE02 Gi0/2 đạt 5/5 tới 10.30.0.50 và 5/5 tới 2001:DB8:30:F005::2. Hai default route trên DIST02 là OSPF E2 metric 20 qua Gi1/2, next hop 10.30.0.50 và FE80::EC4:CEFF:FE2C:2.

EDGE02 học 10.30.0.2/32 và 2001:DB8:30:FFFF::2/128 qua OSPF trên Gi0/2. BGP AS 65030 chọn 10.30.0.0/16 và 2001:DB8:30::/48, đánh dấu suppressed cho các /32 và /128 của cả hai DIST. Đạt kiểm tra trước sự cố. Chưa đo chuyển đường khi mất uplink hoặc kiểm tra lại quảng bá tại HQ trong lượt này.

## B10.6–B10.10 · HQ ↔ Đà Nẵng · TVI-Final-Integrated · 20/12/2026

Nguồn là các lượt console IOS do người vận hành cung cấp. Các số liệu dưới đây mô tả lab tích hợp, thay cho nhận định thiếu WAN-B ở bản N2-dev. Xem thêm [thử sự cố và khôi phục](T07_HQ_DN_2026-12-20.md) và [trích đoạn IOS](T06_T07_HQ_DN_2026-12-20.txt).

### Định tuyến khi cả hai đường hoạt động

| Đường | HQ Tunnel2 ↔ DN Tunnel1 | IPv6 HQ ↔ DN | Local preference | OSPF E2 |
|---|---|---|---:|---:|
| A, EDGE01 | 10.255.1.9 ↔ 10.255.1.10 | 2001:DB8:FF:3::1 ↔ ::2 | 200 | 10 |
| B, EDGE02 | 10.255.1.13 ↔ 10.255.1.14 | 2001:DB8:FF:4::1 ↔ ::2 | 150 | 20 |

B10.6–8. ISP-A cấp default cho DN-EDGE01 qua 192.0.2.9 và 2001:DB8:A:3::1. ISP-B cấp cho DN-EDGE02 qua 198.51.100.9 và 2001:DB8:B:3::1. Cả hai EDGE nhận một prefix mỗi họ từ ISP tương ứng. Ping hai địa chỉ tunnel A phía HQ đạt 10/10 mỗi họ. Gi0/3 nối hai EDGE, OSPFv2/v3 FULL với hai DIST và EDGE đối diện. Ping Loopback0 giữa hai EDGE đạt 20/20 mỗi họ mỗi chiều.

B10.9. HQ-EDGE01 nhận default qua 192.0.2.1 và 2001:DB8:A:1::1. HQ-EDGE02 nhận qua 198.51.100.1 và 2001:DB8:B:1::1. Hai uplink tới DIST và Gi0/3 giữa hai EDGE lên FULL cả hai họ. Tổng ping uplink và loopback ở B10.9c đạt 120/120, B10.9e đạt 100/100. HQ-EDGE02 phát default E2 metric 20, HQ-EDGE01 metric 10.

Hai site chạy iBGP giữa Loopback0 của EDGE01 và EDGE02 trong AS 65010 tại HQ và 65030 tại DN. Không thấy default trong advertised-routes iBGP ở các lượt kiểm tra. Aggregate HQ là 10.10.0.0/16 và 2001:DB8:10::/48, DN là 10.30.0.0/16 và 2001:DB8:30::/48. EDGE02 mỗi site thấy hai đường tới site kia và ưu tiên iBGP LP 200. Sau failback, HQ-EDGE02 cài OSPF AD 110 qua Gi0/3 cho cả hai họ, phù hợp với RIB-failure của iBGP AD 200. Trước đó từng thấy IPv6 cài iBGP. Khi xác minh phải kiểm tra cả bảng định tuyến và BGP.

### B10.10 · Chuyển tiếp và IPsec

| Nguồn Loopback0 | Đích theo thứ tự | IPv4 | IPv6 |
|---|---|---|---|
| HQ-DIST01 | DN-DIST01, DN-DIST02 | 20/20, 20/20 | 20/20, 20/20 |
| HQ-DIST02 | DN-DIST01, DN-DIST02 | 20/20, 20/20 | 20/20, 20/20 |
| DN-DIST01 | HQ-DIST01, HQ-DIST02 | 20/20, 20/20 | 20/20, 20/20 |
| DN-DIST02 | HQ-DIST01, HQ-DIST02 | 20/20, 20/20 | 20/20, 20/20 |

Tổng 320/320. Traceroute giữa hai DIST01 qua cặp EDGE01, hop tunnel IPv4 .10 đi DN và .9 về HQ, IPv6 2001:DB8:FF:3::2 và ::1. IOS trên DIST chỉ nhận địa chỉ đích ở dạng lệnh traceroute một dòng. Ping dùng source Loopback0.

| SVI giữa hai DIST01 | HQ → DN lần đầu | DN → HQ | HQ → DN lần kiểm tra lại |
|---|---:|---:|---:|
| VLAN 10 IPv4 | 18/20 | 20/20 | 50/50 |
| VLAN 99 IPv4 | 19/20 | 20/20 | 50/50 |
| VLAN 10 IPv6 | 18/20 | 20/20 | 50/50 |
| VLAN 99 IPv6 | 18/20 | 20/20 | 50/50 |

Lần đầu 153/160. Bảy timeout đầu các lượt HQ → DN chưa xác định nguyên nhân. Kiểm tra lại 200/200. Hai EDGE01 có hai next hop OSPF metric 2 tới subnet IPv4 VLAN 10 và 99 nội bộ. Thử SVI không xác minh truy cập từ máy trạm.

| WAN-A | Encaps/encrypt/digest | Decaps/decrypt/verify | Lỗi gửi/nhận |
|---|---|---|---|
| HQ Tunnel2 | 2723 → 3018 (+295) | 2728 → 3019 (+291) | 0/0 |
| DN Tunnel1 | 2745 → 3030 (+285) | 2739 → 3029 (+290) | 0/0 |

IKEv2 READY giữa 192.0.2.2 và 192.0.2.10, ESP ACTIVE. Bộ đếm gồm cả lưu lượng nền. T06 toàn mạng còn chờ xác minh đồng thời HQ–HN và HQ–DN, lọc prefix ISP/tunnel hai họ và chuyển tiếp đủ các site.

## B11 · HQ–HN · 20/12/2026

[Lượt HQ–HN](T06_T07_HQ_HN_2026-12-20.md) xác nhận hai đường GRE/IPsec, ping loopback dual-stack 320/320 và SVI 396/400, thử lại riêng ba lượt có timeout đạt 150/150. HQ–DN và HQ–HN được kiểm tra riêng. T06 vẫn BLOCKED.

B11.11–14 bổ sung kiểm tra lọc BGP tại bốn EDGE của HQ và HN, biên IPv4 DF hai chiều trên A/B và MTU IPv6 1380 trên bốn đầu tunnel. Trên đường A, HQ-DIST02 nhận thêm một ICMPv6 Packet Too Big và cả hai DIST02 ghi nhận phân mảnh tại nguồn. Chưa thử đồng thời ba site hoặc xác minh luồng client theo T06 bước 9.

## B12.2 · Ba site đồng thời · 20/12/2026

[Trích đoạn IOS](B12_three_sites_2026-12-20.txt). Cả hai HQ-EDGE có bốn peer Established mỗi họ (ISP, iBGP, HN, DN) và hai IKEv2 SA READY mỗi router. HQ-EDGE01 chọn hai nhánh LP 200. HQ-EDGE02 chọn iBGP LP 200 trong BGP, có cờ RIB-failure và đường B LP 150. Cả hai DIST01 chi nhánh học mạng chi nhánh còn lại qua Gi1/1, OSPF E2 metric 10. Bốn traceroute đi qua HQ-EDGE01.

| Chiều Loopback0 | IPv4 · nhận/gửi, RTT TB | IPv6 · nhận/gửi, RTT TB |
|---|---|---|
| HN → DN | 10/10, 502 ms | 10/10, 449 ms |
| DN → HN | 10/10, 635 ms | 10/10, 596 ms |

Đạt kiểm tra liên thông ba site (40/40). RTT cao, chưa có số đo tải cùng thời điểm để quy nguyên nhân. T06 còn cần xác minh client, dịch vụ và tập prefix quảng bá khi đủ ba site. T07-C đã có [kết quả ba site](T07_HQ_DN_2026-12-20.md). Còn Internet/NAT và E–G. Kết quả này không thay T10.

## B12.3 · Quảng bá từ HQ tới hai chi nhánh · 20/12/2026

[8 bảng quảng bá đã chuẩn hóa](T06_B12_3_advertised_2026-12-20.txt) khớp cả 8 prefix-list outbound PL-TVI-EXCEPT-{HN,DN}-V{4,6} trên HQ-EDGE01 và HQ-EDGE02. Mỗi peer nhận quảng bá từ HQ gồm hai mạng theo từng họ. Hướng HN gồm HQ và DN, hướng DN gồm HQ và HN. Không thấy default, subnet con hoặc mạng của bên nhận.

Trên EDGE02, tuyến chi nhánh còn lại mang cờ r>i (best iBGP, RIB-failure) và vẫn xuất hiện trong advertised-routes. Kết luận áp dụng cho quảng bá ở HQ. Chưa xác minh việc cài tuyến ở từng peer bằng phép đo này. Đạt bước 7 mở rộng. T06 vẫn BLOCKED, cần bằng chứng client và dịch vụ bước 9 cùng đối chiếu bộ đếm IPsec khi chạy lưu lượng client.
