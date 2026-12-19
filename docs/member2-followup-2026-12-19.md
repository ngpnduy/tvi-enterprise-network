# Bàn giao bổ sung Người 2 — 19/12/2026

**T14 mới nhất:** [biên bản export/import và startup-config](t14-export-import-evidence-2026-12-19.md). Bản post-T12 lúc 16:27 đã được Mac xác thực 12/12. Bản chứa T09 mới là **`N2-T14-post-T12-T09-20261219-2002`**, đang đóng và chờ recheck. Ngoài hai ACC HN, bốn ACC HQ/DN cũng đổi statement security so với 16:27; cần owner kiểm tra phần thay đổi.

Base repo đã fast-forward tới `b42442b` trước khi thực hiện. Không sửa config hoặc dừng các node N2-dev khi Người 2 đang dùng; lab kiểm thử mới là project riêng. N2-dev được backup đầy đủ sau khi phiên đó đã đóng.

**Yêu cầu phiên mới 19/12:** owner yêu cầu giữ restore HQ tới 23:00 giờ Việt Nam. [Phiếu phiên và phản hồi T09](member2-session-2026-12-19.md) tách điều kiện chuyển khỏi bản gốc đang chạy, cách mở đủ HQ và các gate DHCP/static; không hiểu dòng này là đã bật một phiên mới.

## Kết quả

| Hạng mục | Kết quả và giới hạn |
|---|---|
| M4-H05 | Ghi nhận PASS từ lời xác nhận Người 2 trong ảnh + console evidence 14/12; không phải lượt remote test mới. B05 vẫn còn review access/route policy |
| Wireless | [Bản thiết kế](wireless-design.md) đã có SSID–role–VLAN, 12 subnet Corp/Guest, IoT zones, WLC/AP/local switching, 802.1X/RADIUS/CAPWAP; DRAFT chờ review |
| RA Guard trên IOSvL2 2020 | Global policy tạo được; gắn policy trên cổng đơn và lệnh legacy đều bị từ chối. IPv6 traffic-filter trên cổng L2 cũng bị từ chối; BLOCKED IMAGE-L2-IPv6-PORT |
| T09 bổ sung | Canary đạt 13 checks, gồm DHCPOFFER giả bị chặn và offer hợp lệ đi qua, binding DHCP, DAI, ngoại lệ static ARP và port security |
| Restore canary | Export/reimport UUID khác, boot lại, 5 kiểm tra config và 9 phép thử packet đạt |
| Backup N2-dev | Portable archive private 36.573.303 byte, CRC/hash đạt; reimport UUID riêng, khớp 32 node/47 link |
| Runtime HQ sau restore | Baseline có DIST01 + DIST02 + ACC01 + SRV01 + PC10: DHCP/DNS và ping SRV01 5/5; SSH listener IPv4 trên DIST01/ACC01 hoạt động. Chưa xác thực SSH/Netmiko từ Mac |

[Packet/config evidence](../tests/evidence/host/l2-acceptance-2026-12-19.json), [backup/import N2-dev](../tests/evidence/host/N2-backup-2026-12-19.json), [peer console](../tests/evidence/host/peer-console-confirmation-2026-12-19.md), [quy trình chạy lại](../tests/procedures/M4_l2_recovery.md).

[HQ runtime sau restore](../tests/evidence/host/N2-restored-HQ-2026-12-19.json) giữ cả lượt rút gọn một DIST chưa tới được gateway/DNS và lượt có hai DIST đã đạt. Không quy nguyên nhân cho VPCS/DNS: VPCS là 0.8.5, nguyên nhân lượt rút gọn chưa được chốt. Đây không phải test failover T03 mới hoặc IPv6 PASS. Một số lệnh counters bị giới hạn ở user EXEC, không suy thành tính năng không tồn tại.

Peak toàn GNS3 service trong hai lượt đạt: 972,2 MiB trước export và 1.095,1 MiB khi restore; đây là footprint canary, không phải full topology. Không có `oom_kill` trong các sample của hai lượt. Giới hạn service vẫn 4 GiB; chạy module theo lượt.

## Endpoint và project

- GNS3 server `http://100.119.42.5:80`, version **2.2.61**, qua tailnet đang dùng. API credentials chia sẻ riêng.
- IOSvL2 giữ image `vios_l2-adventerprisek9-m.ssa.high_iron_20200929.qcow2`, IOS Experimental 15.2(20200924:215240), template 16 e1000 / 1.024 MiB.
- Project canary `M4-L2-acceptance-20261219` và `M4-L2-acceptance-20261219-restored`; node `LAB-L2-CANARY01`, console ghi nhận `100.119.42.5:5063`. Hai project đóng sau khi thử, port có thể được cấp lại khi mở; lấy endpoint từ API/UI.
- Canary chỉ nối ba Cloud UDP loopback. Không có đường SSH từ Mac tới canary này; không dùng nó như management endpoint trong inventory.
- Bản reimport đầy đủ `N2-T14-restore-20261219`, UUID `434a9b6f-fd10-49ec-8551-50186fb0b628`, đang đóng sau thử HQ. **Trùng IP/MAC với N2-dev; không chạy hai project cùng lúc.** Phiên Mac tiếp theo vẫn cần Người 4 kiểm soát bản gốc dừng.
- Khung giờ owner đã chốt 24/7 khi có điện/mạng, Windows login và không sleep. Đây không phải cam kết laptop vẫn online khi sleep/shutdown.

## Phần tiếp theo theo owner

| Việc | Owner | Đầu vào cần có |
|---|---|---|
| Review Wireless để đóng phần SSID–VLAN | Người 2 + Người 1 | Kiểm tra VLAN/site, AP trunk/tagging, allowed list và MAC limits trong bản đã viết |
| Bảo vệ RA giả tại L2 | Người 2 + Người 4 | Image/platform có thể áp FHS trên cổng thật; probe + legitimate/rogue packet test trước rollout. Không thay image của lab đang dùng |
| T09 VLAN khác/ACC02 | Người 2 + Người 4 | DHCP scope/exclusions/relay và positive lease của VLAN đó, hoặc ARP policy cho static host đã review; canary không phải phép thử các VLAN này |
| T14 toàn phạm vi đã thống nhất | Người 4 vận hành, Người 5 điều phối, owners xác nhận | HQ IPv4 host đã đạt; còn SSH/Netmiko thật từ Mac và owners xác nhận phạm vi. HN/DN/WAN/DC chưa kiểm thử recovery runtime |
| B05 access/route review | Người 4 + team/tailnet admin | Quyền team/ports và ba prefix management được review; không advertise corporate/branch traffic |

Không cần gửi lại IP server D18 hoặc chờ toàn mạng để review Wireless/probe một image riêng. Không đánh PASS RA Guard, T14 hoặc rollout toàn T09 từ những kết quả canary ở trên.

## Chạy lại từ máy peer

Khi owner đã chuẩn bị node rảnh:

```bash
python3 lab/scripts/verify_remote_console.py --operator member2 --project N2-dev --node TVI-HN-ACC01 --output peer-console-member2.json
```

Script hỏi credential riêng và chỉ đọc version/console; không mở project, bật node hoặc sửa cấu hình. Peer kiểm tra output rồi đưa evidence cho Người 5 tổng hợp; không commit credential/raw backup.

## Phiên Mac kiểm tra bản restore

Người 4 chạy trên WSL, khi N2-dev đóng và có ít nhất 5 GiB RAM Windows trống:

```bash
sudo python3 lab/scripts/run_hq_restore_window.py --check-only
sudo python3 lab/scripts/run_hq_restore_window.py --hold-for-peer-seconds 600
```

Wrapper dùng giới hạn 6 GiB tạm trong `/run` nếu cap nhỏ hơn, kiểm tra giá trị có hiệu lực, chạy HQ có hai DIST, rồi trả cấu hình giới hạn cũ. Guard đóng bản restore nếu N2-dev được mở hoặc thiếu RAM; không dừng bản gốc. Hết cửa sổ thì project restore đóng.

Có thể dùng `--hold-for-peer-seconds 1200` cho 20 phút sau khi host checks hoàn tất. Với phiên dài, `--full-hq --until 2026-12-19T23:00:00+07:00` chọn cả hai ACC và PC10/20/30, yêu cầu ít nhất 6 GiB Windows free trước khi nâng cap. Bản gốc phải đã lưu cấu hình và đóng; kết quả/progress của phiên deadline ghi private, không ghi đè evidence đã review ở trên. Cần supervisor host để phiên tiếp tục sau khi chat kết thúc.

Trong cửa sổ đó, Member 5 dùng inventory hiện có trên Mac:

```bash
.venv/bin/python automation/backup_device.py --device TVI-HQ-DIST01 --read-timeout 240
```

Giữ kiểm tra host key; nếu mismatch thì dừng và đối chiếu console, không tắt strict checks. Evidence phải ghi là sau restore, timestamp/run-id và đủ kết quả read-only. Lượt host chỉ đọc SSH banner không thay được bước này.
