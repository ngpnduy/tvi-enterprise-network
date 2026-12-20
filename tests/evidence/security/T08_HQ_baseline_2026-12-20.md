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
