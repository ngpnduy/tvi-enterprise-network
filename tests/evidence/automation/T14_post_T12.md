# T14 · Khôi phục sau T12 ngày 19/12/2026

Người 4 báo đã nhập bản sao sau T12 thành `N2-T14-post-T12-20261219-1627` và đối chiếu startup-config của 12 switch. Người 5 kiểm tra từng site trên bản nhập. Cần đối chiếu biên bản export và xác nhận của các owner trước khi chốt toàn bộ T14. [Bản nhập trước T12](../host/N2-backup-2026-12-19.json) và [lượt reload gốc](../lan/T14_reload_campus_2026-12-19.md) là các lần thử riêng.

## HQ · Đạt trong phạm vi đã đo

- Netmiko từ Mac qua utun6, run `20261219T105551_205581Z`. DIST01, DIST02, ACC01, ACC02 đều PLAN_ONLY, 0 lệnh, không lỗi hoặc bỏ qua. Không chạy APPLY.
- So sánh từng bộ before với after của lượt T12 `20261219T025141_804907Z`. Cả bốn running-config khớp khi bỏ dòng trống, chú thích và tiêu đề CLI. Bảng VLAN khớp nguyên văn. VLAN 99 up/up cả bốn. Fingerprint kế hoạch trùng.
- Console DIST01 ghi nhận Po1(SU), cả hai member (P), HSRP Active và VRRP MASTER trên VLAN 10 và 99. Ping 10.10.1.20 từ VLAN 99 đạt 4/5, mất gói đầu. ACC01 VLAN 10 có Gi0/0 Root FWD và Gi0/1 Altn BLK. Trên DIST01 và ACC01, running và startup đều có hai đích NTP và Syslog 10.10.2.11 và 10.10.2.12.
- PC10 nhận 10.10.20.21/23 qua DHCP, gateway 10.10.20.1, DHCP và DNS 10.10.2.11, lease 3600 giây. Ping gateway, IP SRV01 và tvi-hq-srv01.lab.tvi.test đều 5/5. Tên miền phân giải thành 10.10.2.11.

Các kết quả console do Người 5 cung cấp. Chưa xác minh failover IPv6, dự phòng dịch vụ hoặc các site khác trong lượt HQ.
