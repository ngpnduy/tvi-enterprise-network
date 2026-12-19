# T14 · Khôi phục sau T12 ngày 19/12/2026

**Host evidence đã bổ sung:** [biên bản N4](../../../docs/t14-export-import-evidence-2026-12-19.md) và [manifest bản 16:27](../host/T14-t14-post-t12-20261219T092731Z.json) ghi SHA-256 archive và 12 cặp startup hash nguồn/restore khớp. [Manifest bản mới chứa T09](../host/T14-t14-post-t09-20261219T130234Z.json) là snapshot khác, chưa được tính vào các lượt Mac bên dưới. Ngoài hai ACC HN, bốn ACC HQ/DN cũng có statement security khác so với 16:27; owners cần kiểm tra phần thay đổi trước khi chốt bản mới.

Người 4 báo đã nhập bản sao sau T12 thành `N2-T14-post-T12-20261219-1627` và đối chiếu startup-config của 12 switch. Người 5 kiểm tra từng site trên bản nhập. Biên bản export và 12 cặp startup hash đã được N4 bổ sung ở liên kết phía trên; bản lab mới vẫn cần recheck phần thay đổi và xác nhận owner. [Bản nhập trước T12](../host/N2-backup-2026-12-19.json) và [lượt reload gốc](../lan/T14_reload_campus_2026-12-19.md) là các lần thử riêng.

## HQ · Đạt trong phạm vi đã đo

- Netmiko từ Mac qua utun6, run `20261219T105551_205581Z`. DIST01, DIST02, ACC01, ACC02 đều PLAN_ONLY, 0 lệnh, không lỗi hoặc bỏ qua. Không chạy APPLY.
- So sánh từng bộ before với after của lượt T12 `20261219T025141_804907Z`. Cả bốn running-config khớp khi bỏ dòng trống, chú thích và tiêu đề CLI. Bảng VLAN khớp nguyên văn. VLAN 99 up/up cả bốn. Fingerprint kế hoạch trùng.
- Console DIST01 ghi nhận Po1(SU), cả hai member (P), HSRP Active và VRRP MASTER trên VLAN 10 và 99. Ping 10.10.1.20 từ VLAN 99 đạt 4/5, mất gói đầu. ACC01 VLAN 10 có Gi0/0 Root FWD và Gi0/1 Altn BLK. Trên DIST01 và ACC01, running và startup đều có hai đích NTP và Syslog 10.10.2.11 và 10.10.2.12.
- PC10 nhận 10.10.20.21/23 qua DHCP, gateway 10.10.20.1, DHCP và DNS 10.10.2.11, lease 3600 giây. Ping gateway, IP SRV01 và tvi-hq-srv01.lab.tvi.test đều 5/5. Tên miền phân giải thành 10.10.2.11.

Các kết quả console do Người 5 cung cấp. Chưa xác minh failover IPv6, dự phòng dịch vụ hoặc các site khác trong lượt HQ.

## Hà Nội · Đạt 4/4 sau khi thử lại HN-DIST01

Run `20261219T110944_704448Z` qua utun6. Cả bốn cổng TCP/22 phản hồi trước lượt chạy. HN-DIST01 gặp NetmikoTimeoutException ở bước connect, chưa thu được cấu hình. Trường changes=0 trên dòng lỗi không xác nhận baseline. Ba switch HN-DIST02, HN-ACC01 và HN-ACC02 đều PLAN_ONLY với 0 lệnh. Đối chiếu từng bản before với after của T12 `20261219T074529_183147Z` cho thấy running-config sau chuẩn hóa và bảng VLAN trùng khớp, VLAN 99 up/up.

Console HN-DIST01 ghi nhận Po1(SU) với hai member (P), HSRP Active và VRRP MASTER trên VLAN 10 và 99. Hai đích NTP và Syslog khớp giữa running và startup. HN-ACC01 còn khóa TVI-HN-ACC01.tvi.lab, SSHv2 bật, VLAN 10 có Gi0/0 Root FWD và Gi0/1 Altn BLK. HQ-EDGE01 có IKEv2 READY tới 192.0.2.6 và học 10.20.0.0/16 qua 10.255.1.2.

Lượt riêng `20261219T111554_725098Z` vẫn timeout ở bước connect. Khóa máy chủ RSA 2048 khớp khóa đã tin cậy (VERIFIED_EXISTING). Lượt `20261219T112052_262362Z` tăng tạm conn_timeout/auth_timeout/banner_timeout lên 60/60/120 giây, giữ kiểm tra khóa SSH và không chạy APPLY. HN-DIST01 trả PLAN_ONLY với 0 lệnh. Running-config sau chuẩn hóa và bảng VLAN trùng với bản after của T12 nêu trên, VLAN 99 tại 10.20.1.2 up/up. Chưa xác định nguyên nhân hai lần timeout.

## Đà Nẵng · Đạt 4/4

Run `20261219T113338_757331Z` trên bản nhập. DIST01, DIST02, ACC01 và ACC02 đều PLAN_ONLY với 0 lệnh, không lỗi hoặc bỏ qua. Cả bốn bản before khớp running-config sau chuẩn hóa và bảng VLAN nguyên văn của lượt T12 after `20261219T092039_392481Z`. VLAN 99 up/up trên cả bốn.

Theo console của Người 5, HQ-EDGE01 có IKEv2 READY tới 192.0.2.10, BGP nhận 10.30.0.0/16 từ 10.255.1.10 và phân phối lại vào OSPF 10. DN-DIST01 có Po1(SU) với hai cổng (P), HSRP Active và VRRP MASTER trên VLAN 10 và 99. Hai đích NTP và Syslog trùng giữa running và startup. DN-ACC01 có SSHv2, khóa TVI-DN-ACC01.tvi.lab và STP VLAN 10 Gi0/0 Root FWD, Gi0/1 Altn BLK.

## Kết luận của Người 5

Đã xác thực SSH và kiểm tra chỉ đọc trên 12/12 switch. Cả 12 running-config khớp sau khi bỏ dòng trống, dòng bắt đầu bằng ! và tiêu đề CLI. Bảng VLAN khớp 12/12, VLAN 99 up/up 12/12. Các lần PLAN_ONLY không áp dụng cấu hình. Kết quả này không thay cho phép so sánh startup-config do Người 4 thực hiện. Biên bản host cho bản nhập sau T12 đã bổ sung. T14 bản mới chờ kiểm tra các ACC thay đổi và xác nhận phạm vi của owners. Các vai trò VRRP quan sát được không chứng minh đã sửa lỗi chuyển tiếp IPv6 của T03.

## Phạm vi sau khi tích hợp T09 Hà Nội

Bản chụp HN `20261219T110944_704448Z` có DAI và snooping VLAN 10 trên ACC01. ACC02 chưa có các dòng bật hai tính năng này. Hai startup-config do Người 2 cập nhật ở `6487d58` đã [mở rộng T09](../lan/T09_allvlans_HN_2026-12-19.md). Kết quả 12/12 ở trên áp dụng cho bản sau T12. N4 đã xuất và nhập riêng thành N2-T14-post-T12-T09-20261219-2002, ghi SHA-256 trong manifest mới. N2 kiểm tra snooping 9 VLAN, DAI 10/20, port security và PC20; N5 kiểm tra SSH và so cấu hình mới. Ngoài hai ACC HN, bốn ACC HQ/DN cũng có thay đổi security so với 16:27 nên cần đối chiếu phần thay đổi trước sign-off. PLAN_ONLY chỉ kiểm tra baseline và VLAN, không xác nhận DAI.
