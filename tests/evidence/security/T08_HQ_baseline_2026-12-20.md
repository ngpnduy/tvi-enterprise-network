# T08 HQ · Trước khi gắn ACL

Console TVI-Final-Integrated ngày 20/12/2026. Cả hai DIST có console con 0, không thấy access-group, traffic-filter hoặc access-class. Danh sách hiển thị ACL Cisco mặc định và preauth, chưa thấy TVI. VLAN 40 và 50 có helper tới cả hai server. VLAN 99 giữ 10.10.1.2 và 10.10.1.3 với VIP 10.10.1.1.

| VPCS | Địa chỉ | Gateway | MAC |
|---|---|---|---|
| PC40 | 10.10.16.21/22 | 10.10.16.1 | 00:50:79:66:68:0a |
| IOT50 | 10.10.64.21/21 | 10.10.64.1 | 00:50:79:66:68:10 |
| PHONE60 | 10.10.8.21/21 | 10.10.8.1 | 00:50:79:66:68:13 |

Cả ba nhận DHCP từ 10.10.2.11, DNS 10.10.2.11 và 10.10.2.12, domain lab.tvi.test. T08 vẫn NOT_RUN. Chưa có kết quả sau lọc.

## Lượt Guest và IoT

Chạy `python3 lab/tools/console_steps.py t08-hq STAGE` trong repo để in lệnh cho cả hai DIST. Chỉ dùng prepare khi chưa có ACL cùng tên. Ghi vai trò HSRP và VRRP trước, nạp prepare, kiểm tra lỗi và bốn ACL đầy đủ trước apply. Dùng check ngay sau apply và sau lưu lượng để đối chiếu bộ đếm. Nếu cần, detach gỡ riêng liên kết ACL trên VLAN 40 và 50. Không dùng rollback toàn N4 vì sẽ gỡ các helper của T15. Chưa thay đổi VTY, CORP, VLAN 60, 99 hay 150 trong lượt này.

## Sau khi áp bộ lọc VLAN 40 và 50

[Trích console](T08_HQ_guest_iot_2026-12-20.txt) từ TVI-Final-Integrated. Trước các gói thử, dòng deny dưới đây chưa hiện match. Cả hai DIST có đủ bốn bộ lọc inbound. Hai lần đọc trạng thái đều cho thấy DIST01 Active/MASTER, DIST02 Standby/BACKUP trên cả 9 VLAN.

| ACL | DIST | Sequence | Sau thử | Kết quả quan sát |
|---|---|---:|---:|---|
| GUEST IPv4 | 01 | 150 | 8 | Từ chối ping SRV01, PC10 và TCP/22 tới 10.10.1.2. Hai phản hồi cấm TCP trên ba lần gửi |
| IOT IPv4 | 01 | 180 | 9 | Từ chối ping SRV01, PC10 và 10.10.1.2 |
| GUEST IPv6 | 02 | 180 | 3 | Từ chối ping 2001:DB8:10:99::2 |
| IOT IPv6 | 02 | 200 | 5 | Ba phản hồi cấm tới đích quản trị. Bộ đếm chung còn gồm gói khác |

GUEST IPv6 sequence 260 còn một match chưa xác định. Không quy mọi hit cho các gói thử. Phản hồi cấm IPv6 từ ::3 của VLAN 40 và 50 dù DIST01 là VRRP MASTER. Giữ ACL trên cả hai DIST.

Cả hai client gia hạn với .11, giữ IP, phân giải SRV01 thành 10.10.2.11 và nhận SLAAC. DNS được kiểm tra qua IPv4. DIST01 nguồn Vlan99 ping từng client thành công 5/5. Chưa có xác nhận lưu cấu hình. T08 tổng thể còn thiếu các bước CORP, VTY, Guest tới PC10 IPv6, WAN/NAT và các site còn lại.

## CORP và Guest IPv6 · T08 bước 6, 10, 11, 12

[Trích console](T08_HQ_corp_2026-12-20.txt). PC10 và PC20 gia hạn lần lượt 10.10.20.21/23 và 10.10.4.21/22 từ 10.10.2.11. PC10 ping PC20 IPv4 5/5, ping SRV01 bằng IP và tên đều 5/5. IPv6 tới PC20 có phản hồi 9/10, gói đầu timeout chưa rõ nguyên nhân.

| Phép thử | Bằng chứng |
|---|---|
| PC10 → 10.10.1.2 TCP/22 | DIST01 CORP V4 seq 260 từ 0 lên 2. Hai phản hồi ICMP 3/13 |
| PC10 → 2001:DB8:10:99::2 | DIST02 CORP V6 seq 270 từ 0 lên 3. Ba phản hồi ICMPv6 1/1 |
| PC10 → PC20 IPv6 | DIST02 CORP V6 seq 310 có 10 match và seq 300 có 9 |
| PC40 → PC10 IPv6 | DIST02 GUEST V6 seq 180 tăng 3 lên 6 và ba phản hồi cấm |
| Gateway | Cả 9 VLAN giữ DIST01 Active/MASTER và DIST02 Standby/BACKUP |

Chưa quy 7 match CORP V6 seq 440 cho luồng cụ thể. Cả hai DIST chỉ có con 0 khi kiểm tra. VTY 0–4 dùng login local và SSH, chưa có access-class. Cần thử nguồn cùng VLAN 10 tới 10.10.20.2 và SSH từ VLAN 99 để phân biệt lọc VTY với ACL trên SVI. Chưa xác nhận lưu CORP.

## VTY HQ · Lượt 1

ACC01 có Vlan99 10.10.1.11 up/up. Hai DIST ghi nhận phiên VTY từ địa chỉ này. Người vận hành xác nhận vẫn đăng nhập được cả hai. [Trích console](T08_HQ_vty_2026-12-20.txt).

- DIST01 đã gắn hai access-class. PC10 tới 10.10.20.2 TCP/22 nhận RST cả ba lần. ACL IPv4 seq 10 có 2 match và seq 40 có 3 match. Đạt kiểm tra IPv4 trên DIST01.
- DIST02 có định nghĩa ACL nhưng thiếu cả hai access-class trên VTY 0–4. PC10 kết nối TCP thành công 3/3 tới 10.10.20.3 cổng 22. Chưa có bằng chứng đăng nhập SSH từ PC10. Cần gắn hai ACL, kiểm tra lại từ ACC01 và PC10 rồi xác nhận bộ đếm.
- Chưa kiểm thử SSH qua IPv6 hoặc xác nhận lưu VTY.

## VTY HQ · Lượt 2

[Console DIST02 và PC10](T08_HQ_vty_2026-12-20.txt). Sau khi gắn hai access-class vào VTY 0–4 trên DIST02, PC10 nhận RST cả 3 lần tới 10.10.20.3 TCP/22. TVI-VTY-V4 seq 40 tăng từ 0 lên 3, seq 10 từ 0 lên 2. Người vận hành xác nhận ACC01 vẫn đăng nhập được và đã lưu trên cả hai DIST. Đạt kiểm tra VTY IPv4 tại HQ. Đã thấy cấu hình VTY IPv6, chưa thử phiên SSH qua IPv6.

## Voice và IoT zone 2 · Trước T07 NAT

[Trích console](T08_HQ_voice_2026-12-20.txt). PHONE60 gia hạn 10.10.8.21/21 từ SRV01, phân giải tên SRV01 và nhận IPv6. Mỗi đích SRV01, PC10 và quản trị IPv4 trả ba phản hồi cấm từ DIST01, khớp 9 lượt deny seq 200. Quản trị IPv6 trả ba phản hồi cấm từ DIST02, seq 230 có tổng cộng 5 match. DIST01 nguồn VLAN 99 ping PHONE60 đạt 5/5.

Hai DIST có ACL Voice trên VLAN 60 và ACL IoT trên VLAN 150 cho cả hai họ địa chỉ, mỗi SVI giữ hai helper. HSRP và VRRP giữ vai trò trên cả 9 VLAN. Chưa có client kiểm thử VLAN 150 hay lưu lượng thoại liên site. Chưa xác nhận lưu cấu hình lượt này. Tiếp theo là T07 NAT tại HQ.
