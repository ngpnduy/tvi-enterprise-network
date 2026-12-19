# Phiên restore HQ cho Người 2 — 19/12/2026

**Phiên console cũ đã kết thúc:** Người 2 báo test lúc 21:49–21:54: Po1/STP, HSRP (mất 14/30000 gói) và DAI chặn IP giả đạt; DHCP binding PC10 chưa chạy vì SRV01 tắt. [Biên bản có attribution](../tests/evidence/lan/T14_HQ_old_restore_peer_2026-12-19.md). Project cũ đã đóng, RAM cap về 4 GiB. **Phiên DHCP sau phải bật thêm SRV01**, kiểm tra dịch vụ và binding thật trước khi chốt mục này.

**Lịch sử phiên:** bản post-T12 lúc 16:27 đã được Mac xác thực 12/12. Project mới chứa T09 là **`N2-T14-post-T12-T09-20261219-2002`**, theo [biên bản mới](t14-export-import-evidence-2026-12-19.md). Nội dung và wrapper bên dưới mô tả snapshot/phiên trước T12, không dùng để bật bản mới. Chưa mở phiên runtime post-T09.

## Project, thời gian và trạng thái chuẩn bị

- Project đúng: **N2-T14-restore-20261219**, UUID `434a9b6f-fd10-49ec-8551-50186fb0b628`.
- Server: **100.119.42.5:80**, GNS3 **2.2.61**, tailnet đang dùng. Credentials giữ riêng.
- Yêu cầu owner: giữ tới **23:00 ngày 19/12/2026, Asia/Ho_Chi_Minh**, tương ứng 16:00 UTC.
- Đã có backup/restore và HQ host checks trong [bàn giao](member2-followup-2026-12-19.md). Tài liệu này là kế hoạch mở phiên mới; trạng thái live lấy từ host/operator.
- Tại preflight 15:37 giờ Việt Nam, bản gốc N2-dev đang chạy HQ/DN/WAN, GNS3 gần cap 4 GiB và Windows còn khoảng 2 GiB free. Không bật thêm bản restore, không tự dừng phiên gốc khi chưa xác nhận cấu hình đang làm đã lưu.

Hai project trùng IP/MAC. Chỉ chuyển sau khi owner xác nhận đã lưu và được đóng N2-dev. Không mở lại N2-dev trong lúc dùng bản restore; guard sẽ ưu tiên tránh trùng bằng cách đóng bản restore, không dừng bản gốc.

## Node cho phiên HQ

`--full-hq` chọn MGMT-CLOUD, TVI-HQ-DIST01/02, TVI-HQ-ACC01/02, TVI-HQ-SRV01 và TVI-HQ-PC10/20/30. Đây là năm QEMU VM và ba VPCS; không bật HN/DN/WAN/DC cùng phiên này. Console lấy từ GUI/API sau khi project được mở vì port có thể thay đổi.

Owner dùng wrapper trên WSL bằng root:

```bash
python3 lab/scripts/run_hq_restore_window.py --check-only --full-hq
python3 lab/scripts/run_hq_restore_window.py --wait-for-source --full-hq --until 2026-12-19T23:00:00+07:00
```

Không chạy foreground trong một terminal sẽ đóng giữa chừng. Operator chạy dưới supervisor host, có deadline và cleanup. Wrapper kiểm tra RAM Windows, nâng cap lên 6 GiB tạm nếu cần, giữ guard nguồn/RAM và trả giới hạn cũ sau khi đóng bản copy. `--until` chỉ nhận thời điểm có UTC offset trong 24 giờ tới; không tính giờ Singapore của WSL thành giờ Việt Nam.

Progress/result phiên dài: `lab/runtime/l2-acceptance-2026-12-19/hq-peer-window-state-private.json` và `hq-peer-window-result-private.json`. Bằng chứng peer cần ghi riêng người chạy/thời điểm/project; không biến host SSH banner thành SSH/Netmiko từ Mac.

`--wait-for-source` chỉ chờ và ghi trạng thái khi N2-dev còn mở hoặc RAM chưa đủ, không đóng bản gốc. Khi các gate đạt mới mở restore. Supervisor host và cutoff riêng lúc 23:00 được operator kiểm tra trước khi bàn giao; không coi có file kế hoạch là một phiên đang chạy. Nếu còn dưới 5 phút tới deadline thì không bắt đầu boot một phiên mới.

## Member 2 kiểm tra LAN

1. Đúng project restore; Po1 LACP, member Gi0/0 và Gi0/1, STP/uplink đúng map và không loop.
2. HSRP IPv4/VRRPv3 state và traffic thực trước/trong/sau phép thử. T03 IPv6 đã có giới hạn image; state MASTER/BACKUP không đủ để đánh IPv6 failover PASS.
3. Sau restore cho PC10 xin lại DHCP rồi kiểm tra binding IP–MAC–VLAN 10–Gi1/0 và ARP hợp lệ. Binding động không được coi là persist qua reload.
4. Kiểm tra spoofed IP/ARP bị chặn, MAC policy và legitimate traffic. Phân biệt DAI drop với port-security drop.
5. Trả về baseline, lưu cấu hình cần giữ và thu evidence trước 23:00. Thay đổi trên bản copy không tự chuyển vào N2-dev; nếu muốn dùng tiếp phải xuất/review/sanitize cấu hình.

## Phản hồi phương án T09 và PC20

- **Đúng theo D10:** giữ .1 VIP, .2/.3 DIST, dành .4–.10 cho static; VLAN 70/99 giữ static và không bật snooping/DAI trong rollout user này.
- **Không whitelist cả dải .4–.10 với MAC bất kỳ.** Chỉ đưa IP đã thực sự cấp cùng MAC đúng vào ARP ACL/static binding phù hợp, đối chiếu port-map. Địa chỉ chưa dùng không cần ngoại lệ.
- Nếu VLAN trộn DHCP và static, không thêm `static` vào `ip arp inspection filter ... vlan ...` một cách máy móc: tùy chọn đó làm implicit deny thành deny và không fallback sang DHCP binding. Đây là quy tắc khác với việc một host dùng IP tĩnh. [Cisco DAI](https://www.cisco.com/c/en/us/td/docs/switches/lan/c9000/sec-crypto/fhs-sisf/fhs-and-sisf-configuration-guide/dynamic-arp-inspection.html)
- **PC20 HQ:** subnet canonical `10.10.4.0/22`, gateway `10.10.4.1`, cổng theo map ACC01 Gi1/1/VLAN 20. D10 xếp .11 vào phần dự kiến DHCP; chuyển PC20 sang DHCP là hợp lý sau khi Member 4 xác nhận scope/pool/exclusions và gateway owner xác nhận relay VLAN 20.
- Chưa có evidence trong phiên này chứng minh scope/relay VLAN 20 đã cấp lease; không dùng PASS của VLAN 10 để chấp thuận bật DAI VLAN 20. Giữ .11 tránh cấp trùng khi PC20 còn static; sau chuyển phải kiểm tra DORA, mask/gateway/DNS, binding đúng Gi1/1 và ping/DNS rồi mới bật DAI/lưu.

Không thay generator/IP plan hoặc tự phê duyệt canonical DRAFT chỉ vì đã có phương án T09. L2 feature và full T14 vẫn cần evidence tương ứng của Người 2/5.
