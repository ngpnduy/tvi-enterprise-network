# T14 — Reload 12 switch campus (Người 2, 18–19/12/2026)

Phần này chỉ thử **reload**: tắt hẳn rồi bật lại các switch campus trong project `N2-dev` và xem chúng có tự lên đúng cấu hình đã lưu không. Tại thời điểm đo, Người 2 chưa kiểm tra bản restore. Sau đó Người 4 đã [sao lưu](../host/N2-backup-2026-12-19.json) và thử nhập lại project. T14 vẫn BLOCKED trong [ma trận chung](../../test-matrix.csv) cho tới khi xác nhận đủ phạm vi.

Cách làm: chạy lần lượt từng site cho đỡ RAM host. Mỗi site bật DIST01, DIST02, ACC01, ACC02 và PC10, PC20 (HQ bật thêm SRV01 làm DHCP/DNS). Lúc bắt đầu, mọi node của `N2-dev` đều đang tắt, nên switch khởi động từ NVRAM. Đã kiểm tra lại trạng thái và lấy `show running-config`, `show startup-config` bằng `tools-bao/t14_reload_check.py`. Bản config đầy đủ chỉ lưu ở máy Bảo, không đưa vào Git. Output đã che secret nằm ở `hq/`, `hanoi/`, `danang/` (`t14_reload_state.txt`, `t14_reload_diff.txt`).

| Kiểm tra | HQ (bật 23:44) | HN (bật 23:52) | ĐN (bật 00:00) |
|---|---|---|---|
| 4 switch lên lại, `System returned to ROM by reload` | Đạt | Đạt | Đạt |
| Running-config trùng startup-config | Đạt | Đạt (*) | Đạt |
| Startup-config trùng `configurations/<site>/*_startup.cfg` | Đạt (**) | Đạt (**) | Đạt (**) |
| Po1 DIST01–DIST02 `(SU)`, Gi0/0 và Gi0/1 `(P)` | Đạt | Đạt | Đạt |
| HSRP IPv4: DIST01 Active, DIST02 Standby, mọi VLAN | Đạt | Đạt | Đạt |
| VRRPv3 IPv6: DIST01 Master, DIST02 Backup | Đạt | Đạt | Đạt |
| ACC01/ACC02: Gi0/0 Root FWD, Gi0/1 Altn BLK (VLAN 10) | Đạt | Đạt | Đạt |
| ACC01: snooping bật, DAI VLAN 10 Active, port-security Gi1/0 max 2 | Đạt | Đạt | Đạt |
| PC20 ping gateway ảo của VLAN 20 | 5/5 | 5/5 | 5/5 |
| PC10 xin DHCP rồi ping gateway, SRV01, PC20 | 5/5, 5/5, 5/5 | Không thử được (***) | Không thử được (***) |

(*) Lần đọc đầu ở HN-DIST01 có một dòng bị log khởi động chen vào giữa (`preempt delay minimu`). Đọc lại sau khi switch ổn định thì trùng.

(**) Chỉ khác dòng `username duy ... secret`. File trong repo cố ý bỏ dòng này (xem đầu mỗi file cấu hình).

(***) HN và ĐN xin DHCP qua relay `10.10.2.11` ở HQ, phải đi qua WAN (EDGE, ISP, IPsec). Lần này không bật WAN nên PC10 báo `Can't find dhcp server`, đúng như dự kiến. Snooping và DAI ở hai site này mới được kiểm tra qua trạng thái cấu hình. Muốn thử đầy đủ thì phải bật cả WAN cùng lúc.

Ở HQ, sau reload PC10 nhận lại `10.10.20.21`. ACC01 ghi binding snooping trên Gi1/0 và DAI chuyển tiếp 16 gói ARP, drop 0. Port-security `Secure-up`, không có vi phạm.

Sau khi thử, mọi node của `N2-dev` đã tắt và project đã đóng. Không sửa cấu hình nào.
