# Sổ nguồn và kế hoạch thu bằng chứng

Main ee4bea4 · 19/12/2026 · Ghi chú cho nhóm viết sau. Các tệp trong docs/report là năm phần rời đã có trên main. Đối chiếu lại ngày trong từng phần với bằng chứng mới hơn. Nếu bản làm việc đổi tên thư mục, dùng tên tệp để tìm. Bản ZIP tư liệu chỉ trích chọn nguồn, các liên kết phụ trong bản gốc có thể cần mở từ kho.

## Lấy số liệu ở đâu

| Nguồn từ gốc kho | Dữ kiện có thể trích và giới hạn |
|---|---|
| design/design-v1.md, design/decisions.md, design/access-policy.csv | D08 cho địa chỉ, D11 cho VRRP. Mỗi site có hai DIST và hai ACC. S = 10, 20, 30 theo HQ, HN, DN. Route gộp 10.S.0.0/16 và 2001:db8:S::/48. VLAN 99 quản trị 10.S.1.0/25. Đối chiếu bản vẽ với lab trước khi xuất hình. |
| tests/evidence/lan/T02_LACP_2026-12-14.md | HQ mất Gi0/1 đạt 21.958/21.979, mất Gi0/0 đạt 25.452/25.454. Sau phục hồi mỗi site 100/100. Chỉ shutdown một đầu có thể vẫn chuyển gói vào member treo. Phân biệt Po1 lớp 2 với Gi0/2 lớp 3. |
| tests/evidence/lan/T03_FHRP_2026-12-15.md | HQ PC10 → PC20, hai lượt IPv4 đều 156/160. Mỗi lượt mất 2 gói khi chuyển và 2 khi lấy lại vai trò. Không quy đổi số gói thành giây. IPv6 thấy hop đầu ::3 dù DIST01 MASTER. Đối chiếu trace, bảng neighbor và bộ đếm. Lỗi tái hiện trên lab HQ/HN, chưa xác định cơ chế bên trong image. |
| tests/evidence/services/M3_HQ_integrated_services.md | PC10 tại HQ 10.10.20.21/23, HN 10.20.14.21/25 và DN 10.30.15.21/25 qua relay, kiểm tra renew và tên tvi-hq-srv01.lab.tvi.test → 10.10.2.11. Đây là lượt SRV01. Cấu hình hai đích không chứng minh SRV02 hoạt động. |
| docs/report/M3_campus_routing_EN.md | Nguồn ping, Lo0, adjacency từng site. HQ ghi cả lần IPv6 3/5 rồi 5/5. Phân biệt địa chỉ PC tĩnh ở lần đo routing với địa chỉ động của T04. |
| tests/evidence/wan/M2_HQ_HN_sample.md, M3_HQ_HN_Tunnel1.md, M3_HQ_DN_Tunnel.md cùng thư mục | HQ–HN Tunnel1, HQ Tunnel2–DN Tunnel1. DN có 5/5 hai họ IP, 24 gói mã hóa và 24 giải mã. HQ học 10.30.0.0/16 qua 10.255.1.10. Ảnh peer ISP và peer trong tunnel phải ghi riêng. |
| tests/evidence/lan/T09_ACC01_2026-12-14.md, T09_allvlans_HN_2026-12-19.md | HQ/DN có kiểm tra ACC01 VLAN 10. HN hai ACC bật snooping cho 9 VLAN người dùng, DAI chỉ 10/20, port security tối đa 2 MAC. T09 mở rộng không chạy DHCP qua WAN. Đối chiếu IP/MAC tĩnh PC20 trước khi diễn tập. RA Guard có giới hạn riêng trong RA_guard_2026-12-18.md. |
| tests/evidence/offline/N4_2026-12-19.md | Linux 2 Mbps, FIFO mất 14–16% gói thoại và HTB 0%. Chỉ dùng để mô tả kiểm tra công cụ trước T10. |
| tests/evidence/automation/T12_2026-12-19.md | 11 switch × 5 lệnh = 55. HQ-DIST01 đã đủ. Lần hai cả 12 VERIFIED_NO_CHANGE. Gồm NTP, Syslog và MOTD. Giữ thông tin lượt DN lỗi kết nối trước khi chạy lại. |
| tests/evidence/automation/T13_batch_2026-12-12.md | HN-ACC01 tắt gây timeout, batch vẫn thu HQ-ACC02. Đây là kiểm tra tiếp tục sau lỗi kết nối. |
| tests/evidence/automation/T14_DN_post_T09_2026-12-19.md | Bản 20:02, tổng hợp ba site và liên kết tới HQ/HN. 11 switch không cần can thiệp SSH, HN-ACC01 phải tạo lại khóa. T14 còn mở. |
| tests/evidence/automation/T14_post_T12.md | Bản N2-T14-post-T12-20261219-1627. 12/12 PLAN_ONLY không đổi sau khi thử lại HN-DIST01. Đối chiếu running đã chuẩn hóa và VLAN. Bản này có trước T09 mở rộng HN. |
| docs/advanced-design.md, docs/wireless-design.md, docs/wan-dc/N3_dc_evpn_design.md | T16 cần review luồng SD-WAN/MPLS, ZTNA/SASE/NGFW, WLC/CAPWAP và 802.1X. T11 cần bằng chứng EVPN riêng. Ghi nhãn rõ cho nội dung mới dừng ở thiết kế. |

## Ảnh và phép đo nên thu trong cùng phiên

Ghi mã test, thời gian, tên project và hostname trong mỗi ảnh. Tách trạng thái trước, trong và sau sự cố. Che mật khẩu, PSK, khóa riêng, token và dữ liệu cá nhân. Giữ log gốc riêng. Bảng sau là đề xuất thu bổ sung, chưa phải kết quả.

| Người | Hình cần chuẩn bị | Tiêu chí đọc ảnh |
|---|---|---|
| N1 | Logical ba site và physical từng site, ảnh show ip ospf neighbor, show ipv6 ospf neighbor, show ip route và trace từ PC | Phân biệt mạng quản trị và mạng dữ liệu. Chỉ rõ cổng, tốc độ thiết kế, VLAN, Lo0, trust zones và điểm bàn giao ISP. |
| N2 | show etherchannel summary, show spanning-tree vlan 10, show standby brief, show vrrp brief, ping và trace | Cả hai đầu Po1, thay đổi gateway và trạng thái sau hoàn nguyên. Dẫn thêm tests/evidence/lan/hq/t03_02_v6_path.txt và t03_08_revert_failover_ipv4.txt khi phân tích lỗi. |
| N3 | show ip bgp summary, show bgp ipv6 unicast summary, show ip route, show crypto ikev2 sa, bộ đếm IPsec trước/sau | Ghi peer, prefix cụ thể, đường về, traffic xuyên tunnel. Khi ngắt A, đo chuyển sang B và phục hồi. |
| N4 | DORA, DNS, show ip nat translations, show access-lists, show policy-map interface | Có luồng hợp lệ đối chứng cho phép thử chặn. Đo EF/AF31, loss, jitter và throughput khi bão hòa cùng hướng, cùng tải, cùng thời lượng. Lưu cả counter tăng. |
| N5 | PLAN_ONLY, APPLY, chạy lại, batch lỗi có kiểm soát, đối chiếu restore | Lưu ID, số thiết bị, thay đổi, lỗi và xác minh bản chụp trước/sau. Không đưa nội dung running chưa lọc lên hình. |

Quy trình chi tiết trong tests/procedures/N3_wan_dc_tests.md, N4_services_security_qos_tests.md và N5_T14.md. Với phần phản tư, chọn một vấn đề có dữ liệu, ví dụ sự khác nhau giữa vai trò VRRP và đường đi thực tế. Nêu triệu chứng, giả thuyết, phép thử đối chứng, phương án đã loại, D11 và phần còn chưa rõ.

## Diễn tập 15 phút · trang 5 và 25

- 0–2 phút. Xác nhận chỉ chạy một project. Cho xem sơ đồ, các node đang bật và trạng thái ban đầu. Giữ console độc lập với đường SSH.
- 2–5 phút. PC chi nhánh lấy DHCP, phân giải tên SRV01, ping và trace về HQ. Đưa ra route và bộ đếm tunnel tương ứng.
- 5–8 phút. Dùng kịch bản gateway được tr. 25 cho phép. Trên bản lab đã diễn tập, xác nhận HQ-DIST01 Active, DIST02 Standby, PC10 ping được PC20. Chạy ping liên tục, bấm giờ từ khi shutdown SVI VLAN 10 và 20 trên HQ-DIST01. Ghi lúc DIST02 Active và thời điểm ping ổn định. Mục tiêu dưới 180 giây. Khôi phục ngay bằng no shutdown đúng hai SVI, kiểm tra preempt và ping, không lưu trạng thái lỗi. Nếu giảng viên yêu cầu đúng core link như tr. 5, chuẩn bị thêm T02 ngắt cùng một member ở cả hai đầu, giữ member còn lại. Không dùng số liệu T03 thay cho T02.
- 8–12 phút. Chạy trực tiếp .venv/bin/python automation/auto_provision.py --device TVI-HQ-DIST01 trên bản đã xác thực khóa. Dự kiến PLAN_ONLY changes=0. Đối chiếu hai lượt T12 đã lưu. Nếu cần trình diễn thay đổi thật, thử trước trên bản sao với kế hoạch đã duyệt và đủ thời gian hoàn nguyên.
- 12–15 phút. Xem lại trạng thái hai DIST, trình bày ACL/PAT/QoS đã đo, nêu giới hạn IPv6 và trả lời. Nếu trục trặc, ưu tiên phục hồi, ghi thời gian thật và phân biệt ảnh lưu với demo trực tiếp.

## Kiểm tra trước khi đóng gói về sau

1. Xác nhận mã nhóm, tên, MSSV, việc từng người và hạn LMS. Chưa tạo bìa hoặc PDF. Đề tr. 24 yêu cầu TVI_Project_GroupXX/Report/TVI_Technical_Explanation_Report.pdf.
2. Trong Configurations dùng HQ_Startup_Configs, Hanoi_Startup_Configs, DaNang_Startup_Configs. Lập danh sách mọi router/switch thực chạy, kể cả thiết bị dùng chung và quy ước nơi lưu. 12 tệp *_intended.cfg của EDGE/ISP/DC chỉ là mẫu. Không đổi tên chúng thành startup. Lấy bản xuất mới, lọc bí mật, ghi cách cấp lại thông tin riêng.
3. Trong Automation có inventory.yaml, auto_provision.py, các module phụ thuộc, payload, requirements, README, backups/ và logs/automation.log. Kiểm tra tên <hostname>_<timestamp>_backup.cfg và lệnh chụp show running-config, show ip interface brief trước/sau. Chỉ chia sẻ bản đã lọc. Ghi cách cài và chạy từ môi trường sạch.
4. Đối chiếu hash bản export cuối, reimport vào UUID riêng khi bản gốc đã đóng, thử từng site. Kiểm tra SSH, VLAN, startup, HN T09, đường WAN và dịch vụ. Thu xác nhận từng chủ phần rồi mới cập nhật T14.
5. Rà lại tất cả ảnh và claim, chạy thử từ bản giải nén. Dùng ZIP hoặc GitHub riêng tư theo đề. Gói tư liệu hiện tại không dùng để nộp.
