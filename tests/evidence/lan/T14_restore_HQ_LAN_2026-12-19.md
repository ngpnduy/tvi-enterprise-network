# T14 – Người 2 kiểm tra LAN trên bản restore HQ (19/12/2026)

- Project: `N2-T14-restore-20261219` (bản copy của N2-dev). An bật lúc 21:40 bằng script `run_hq_restore_window.py`, giữ 30 phút. N2-dev đóng trong lúc test.
- Node đang chạy: DIST01/02, ACC01/02, PC10 HQ. SRV01 tắt.
- Bản restore là bản cũ, chưa có T09 mở rộng (ACC02 chưa bật snooping/DAI, chỉ ACC01 Gi1/0 có port security).
- Người chạy: Người 2, qua console Telnet trên 100.119.42.5. Thời gian 21:49–21:54.

## Kết quả theo 5 mục trong docs/member2-session-2026-12-19.md

| # | Mục | Kết quả | File |
|---|-----|---------|------|
| 1 | Po1 LACP, STP | Po1(SU) với Gi0/0(P), Gi0/1(P) trên cả DIST01 và DIST02. Root VLAN 10/20 là DIST01; DIST02 đi root qua Po1. ACC01/ACC02: Gi0/0 Root FWD, Gi0/1 Altn BLK, không loop. Trunk native 999, allowed 10,20,30,40,50,60,70,99,150. | `hq/t14_restore_state_before.txt` |
| 2 | HSRP/VRRP + traffic | Trước test: DIST01 Active cả 9 nhóm HSRP, DIST02 Standby; VRRPv3 IPv6 DIST01 MASTER, DIST02 BACKUP. Thử chuyển: ACC01 ping liên tục VIP 10.10.1.1 (30000 gói), tắt `interface Vlan99` trên DIST01 lúc 21:51:58 → DIST02 lên Active; bật lại 21:52:16 → DIST01 giành lại Active sau preempt delay 60 s. Ping 29986/30000 (99%), 14 gói mất trong hai lần chuyển. Sau test cả 9 nhóm về như cũ, Vlan99 không còn `shutdown`, không lưu cấu hình. | `hq/t14_restore_hsrp_failover.txt`, `hq/t14_restore_hsrp_after.txt` |
| 3 | PC10 DHCP + binding | Không làm được: SRV01 tắt, PC10 `ip dhcp` báo `Can't find dhcp server`, bảng binding trống. | `hq/t14_restore_pc10_tests.txt` |
| 4 | Chặn spoof, MAC policy | PC10 tự đặt 10.10.20.50 → ping gateway không được, DAI VLAN 10 trên ACC01 đếm Dropped 6 / DHCP Drops 6 (không có binding nên ARP bị bỏ). Port security Gi1/0: Secure-up, 1 MAC, violation 0, nên gói bị chặn là do DAI chứ không phải port security. | `hq/t14_restore_pc10_tests.txt` |
| 5 | Trả về baseline | HSRP về đúng như trước test, PC10 đã `clear ip`. Không `write memory` trên bản restore. | `hq/t14_restore_hsrp_after.txt` |

## Giới hạn

- Mục 3 chưa có: cần bật SRV01 trong cùng phiên để PC10 nhận lease rồi mới kiểm tra binding IP–MAC–VLAN 10–Gi1/0 và ARP hợp lệ.
- Phép thử chuyển dùng traffic từ ACC01 (SVI VLAN 99) tới VIP, chưa có traffic từ PC user vì không có DHCP.
- IPv6: chỉ ghi trạng thái MASTER/BACKUP, chưa đánh giá failover IPv6 (giới hạn image như T03).
