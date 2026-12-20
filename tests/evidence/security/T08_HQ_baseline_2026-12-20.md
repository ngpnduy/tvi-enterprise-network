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
