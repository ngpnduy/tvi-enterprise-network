# L2 canary, bàn giao truy cập và recovery — 19/12/2026

## Ranh giới

Không đổi cấu hình hoặc dừng node N2-dev của thành viên khác. Chạy canary riêng một IOSvL2 2020 và ba Cloud UDP có rhost loopback; không nối Cloud vào tvi-mgmt0/NIC vật lý và không advertise prefix thử nghiệm. Địa chỉ 192.0.2.0/24 và 2001:db8:dead::/64 ở đây chỉ nằm trong canary, không thay IP plan campus.

Script `lab/scripts/l2_acceptance_canary.py` chạy bằng Python trong Ubuntu WSL, đọc API credentials tại `/etc/tvi-gns3/server.conf` trong bộ nhớ. Không đưa file này hoặc raw console/archive vào Git. Script chỉ thay/bật/tắt bốn node có tên cố định trong project canary của nó; có guard RAM trước boot và trong lúc chạy.

```bash
sudo python3 lab/scripts/l2_acceptance_canary.py prepare
sudo python3 lab/scripts/l2_acceptance_canary.py test
sudo python3 lab/scripts/l2_acceptance_canary.py recover
```

Chạy từ repo đã mount trong WSL. `prepare` ghi backup topology/persisted config riêng trước khi tạo project; backup này **không** chứa active guest disks và không phải consistent full-VM snapshot. `test` lưu startup-config canary, rồi dừng các node canary. `recover` export project dừng, không kèm base images, import UUID mới và boot/kiểm tra lại. Base image đúng hash vẫn phải có trên compute đích.

## RA Guard

1. Gửi RA thử từ host-facing port, chứng minh receiver nhận được khi chưa có guard.
2. Probe CLI thật trên image. Nếu thiếu lệnh, ghi UNSUPPORTED_CLI với output; không suy thành có RA Guard từ một IPv6 ACL.
3. Nếu nhận policy, áp host role trên port client, router role trên port router thử. Gửi lại cùng rogue RA và một legitimate RA từ router port.
4. PASS dataplane chỉ khi rogue RA không tới receiver nhưng legitimate RA vẫn tới. CLI chấp nhận chưa đủ PASS.
5. Probe DHCPv6 Guard riêng. Đây không phải kiểm thử ND inspection/DHCPv6 đầy đủ và không đóng toàn bộ yêu cầu security IPv6.

Không dùng lỗi FHRP IPv6 T03 làm bằng chứng RA Guard chặn đúng. Không bật guard trên trunk/EtherChannel của campus khi chưa kiểm tra support, port role và nguồn RA hợp lệ.

## T09 canary và mở rộng từng VLAN

Canary kiểm tra gói thực qua switch:

- DHCPOFFER giả có đường đi khi chưa snooping; bị chặn từ untrusted sau snooping; DHCPOFFER hợp lệ từ trusted vẫn qua.
- DORA thử tạo binding có IP/MAC/VLAN/port đúng.
- ARP hợp lệ của DHCP client được chuyển; ARP giả không binding bị chặn sau DAI.
- Static host được permit bằng ARP ACL, đồng thời DHCP binding fallback vẫn hoạt động; không dùng từ khóa `static` nếu muốn fallback đó.
- Port security cho MAC hợp lệ, chặn MAC khác; xác nhận counters và trạng thái restrict.

Đây là bổ sung coverage trong lab riêng, không đổi phạm vi PASS hiện có của T09 trên ACC01 VLAN 10 ba site. Việc rollout VLAN khác/ACC02 vẫn do Người 2 sau các gate sau:

| Gate trước khi bật từng VLAN | Owner | Bằng chứng cần có |
|---|---|---|
| Canonical subnet, IP infrastructure/static và port map | Người 1 + Người 2 | Dòng IP/link map được review |
| DHCP scope/exclusion, relay và client DORA/refresh thực | Người 4 + owner gateway | Lease và binding đúng VLAN/port; không lấy PASS VLAN 10 áp cho VLAN khác |
| Danh sách static host và ARP policy | Người 2 + Người 4 | IP/MAC/port hợp lệ; không trust user port để né DAI |
| Trust/rate/MAC limit đúng từng link | Người 2 | Before/after config, positive/negative probes |
| Recovery sau mất dynamic bindings | Người 2 + Người 4/5 | Client xin lại DHCP; đường quản trị vẫn dùng được |

Chỉ bật một VLAN/cổng có rollback cụ thể trước, giữ console mở, verify rồi mới lưu startup. Không paste toàn bộ file `*_l2_security.txt` lên các VLAN còn thiếu gate. Nếu chỉ thử port security, tách nó khỏi DAI để không kết luận sai nguồn drop.

## T14: restore có phạm vi rõ

Host canary:

1. Save startup-config; ghi topology, phiên bản/hash image, các kiểm tra trước export.
2. Dừng canary, export không kèm vendor/base images; giữ archive private và checksum.
3. Reimport UUID/project khác, giữ bản gốc. Không tạo link tới management/enterprise network khi duplicate MAC.
4. Boot bản restore; đối chiếu hostname, snooping, DAI, static ARP ACL và port-security.
5. Xin lại binding qua DORA vì binding động không được coi là đã persist; chạy lại positive/negative probes.

Đây chỉ là host/packet recovery của canary. Toàn T14 và M4-H07 còn cần Member 5 thử lại SSH/Netmiko từ Mac qua đường quản trị đã review, cùng owners xác nhận phạm vi lab đã thống nhất. Không đánh PASS toàn T14 từ một canary không có bằng chứng remote SSH.

### N2-dev và HQ runtime bổ sung

[Backup/import](../evidence/host/N2-backup-2026-12-19.json) giữ archive private và đối chiếu đủ 32 node/47 link. [HQ restore runtime](../evidence/host/N2-restored-HQ-2026-12-19.json) đã kiểm tra lại DHCP/DNS/ping IPv4 và SSH listener khi có hai DIST. Bản gốc và bản restore không được chạy đồng thời vì trùng IP/MAC.

`lab/scripts/run_hq_restore_window.py --check-only` là preflight read-only. Khi owner đã thống nhất cửa sổ, chạy bằng WSL root với `--hold-for-peer-seconds 600` để giữ module cho Member 5. Wrapper kiểm tra Windows free RAM trước khi nâng cap lên 6 GiB tạm, rồi trả về cap cũ sau khi project đóng. `verify_restored_hq.py --include-dist02` thực hiện host checks và dừng bản copy nếu bản gốc mở hoặc có áp lực RAM. Đây không tự xác nhận Mac SSH, IPv6 failover hoặc recovery các module còn lại.

## M4-H05 và phần còn lại của B05

Evidence peer cần ghi người thử, thời điểm, máy nguồn/Tailscale IP, server version, project, node/console và output read-only như `show version`. Historical console transcript của Người 2 có thể dùng làm bằng chứng lịch sử nếu xác định được nguồn; host loopback self-test không phải lượt thử mới từ máy họ.

Sau khi host owner đã bật một node rảnh, Member 2 có thể chạy từ repo trên Mac/PC:

```bash
python3 lab/scripts/verify_remote_console.py --operator member2 --project N2-dev --node TVI-HN-ACC01 --output peer-console-member2.json
```

Chỉ chọn node không có người đang dùng console. Script hỏi API username/password riêng, chỉ chạy `terminal length 0` và `show version`, không bật node hoặc sửa config. Nó ghi timestamp, client OS, source Tailscale IP (nếu CLI có), version, endpoint và output; gửi kết quả đã kiểm tra lại cho Người 4/5 để cập nhật acceptance. Không suy lượt chạy trên host thành lượt chạy từ Mac.

Giữ riêng review route/access policy: chỉ management prefixes, đúng team và ports cần thiết; không dùng Tailscale chuyển test traffic campus/WAN. Peer console PASS không tự đóng gate review này.

## Evidence

- Public JSON: `tests/evidence/host/l2-acceptance-2026-12-19.json`, ghi đúng PASS/FAIL/UNSUPPORTED/BLOCKED thực tế.
- Private: `lab/runtime/l2-acceptance-2026-12-19/`, gồm backup topology/config, raw console/config và portable archive.
- Teammate confirmation và Mac SSH sau restore: chờ kết quả thật, không tạo evidence giả thay người thử.
