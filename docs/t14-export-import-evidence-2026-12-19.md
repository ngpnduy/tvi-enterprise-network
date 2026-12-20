# T14: biên bản export/import và các mốc cấu hình — 19/12/2026

**HN-ACC01 SSH Disabled trên bản 20:02:** [audit NVRAM sau boot](hn-acc01-ssh-restore-audit-2026-12-19.md) xác nhận nguồn/import khớp trước boot; startup vẫn khớp sau boot nhưng blob NVRAM khác 39 byte. Metadata member cung cấp không thấy khóa SSH được chỉ định. Member đã dừng riêng node; host lấy bản sao rồi để Stop, không sửa khóa hoặc tác động node khác. Nguyên nhân chưa chốt; T14 vẫn chờ xử lý và kiểm thử lại.

**Bổ sung phiên LAN bản cũ 21:49–21:54:** [CLI Người 2 xác nhận Po1/STP, HSRP và phép chặn DAI](../tests/evidence/lan/T14_restore_HQ_LAN_2026-12-19.md); DHCP binding PC10 chưa chạy vì SRV01 tắt. Bản cũ đã đóng và cap về 4 GiB. Lượt DHCP sau cần SRV01; kết quả này không thay recheck bản post-T09 bên dưới.

## 1. Bản sau T12 lúc 16:27: đã có host evidence và Mac evidence

| Mục | Giá trị |
|---|---|
| Nguồn | `N2-dev` · `ec551951-118e-4078-8f7e-3f4314302073` |
| Đích | `N2-T14-post-T12-20261219-1627` · `749b583a-93c2-4f34-a7f5-868c3a513d9c` |
| Lượt export/import | 2026-12-19 09:35:41–09:36:05 UTC; GNS3 2.2.61 |
| Archive riêng | `lab/runtime/t14-post-t12-20261219T092731Z/N2-dev-post-T12-private.gns3project` |
| Dung lượng | 36.574.106 byte; CRC đạt; không kèm base images |
| Topology | 32 node, 47 link; đối chiếu tên node và các đầu link khớp |
| Startup-config | 12/12 switch campus khớp byte-for-byte giữa backup nguồn và bản đọc lại từ disk import; tổng cộng 19 thiết bị Cisco đã đối chiếu |

SHA-256 của archive này:

```text
1df518bb240ded1143c97ba137bfd49451d967bc97292ae94f2f17bd39528d6a
```

[Manifest host](../tests/evidence/host/T14-t14-post-t12-20261219T092731Z.json) có tên từng switch, **SHA-256 startup nguồn và startup restore riêng**, kết quả exact-match, native NVRAM hash và baseline. Archive và các file startup được xác minh lại khi bổ sung biên bản. Hash 19 Cisco overlay gốc không đổi trong lượt export/import; không boot hoặc sửa cấu hình nguồn trong lượt đó.

[Evidence Người 5 đã merge](../tests/evidence/automation/T14_post_T12.md) xác nhận SSH/Netmiko 12/12, normalized running-config và VLAN khớp T12, PLAN_ONLY 0 lệnh trên từng switch; HQ DHCP/DNS và ping đạt. Giữ nguyên hai lần HN-DIST01 timeout trước khi retry đạt, không bỏ kiểm tra host key. Đây là kết quả thực hiện từ Mac của Người 5, không phải host tự chạy thay.

**Đủ bằng chứng cho mốc recovery sau T12 trong phạm vi campus/baseline và dịch vụ HQ đã đo.** Mốc này chưa có T09 Hà Nội mở rộng và không thay nghiệm thu failover IPv6, dịch vụ HA, ACL/NAT/QoS hoặc WAN/DC.

## 2. Bản mới chứa T09: đã export/import, chờ kiểm thử phần thay đổi

| Mục | Giá trị |
|---|---|
| Checkout dùng để đối chiếu | `adf202f476d02c7e7dbd7459308968cc37c11f05`, sau merge N5 và n2-t09-allvlans |
| Nguồn | Cùng `N2-dev`, đã đóng trước khi lấy snapshot; giữ nguyên bản gốc |
| Đích mới | **`N2-T14-post-T12-T09-20261219-2002`** |
| UUID đích | `f6f3a0ac-9ec1-4555-8372-2c86280f5703` |
| Archive riêng | `lab/runtime/t14-post-t09-20261219T130234Z/N2-dev-post-T12-private.gns3project` |
| Dung lượng | 36.891.521 byte; CRC đạt; không kèm base images |
| Topology/config | 32 node, 47 link; startup 12/12 campus và 19/19 Cisco khớp với nguồn mới |
| Baseline | Đủ NTP `.11/.12`, Syslog `.11/.12`, MOTD dự kiến trong startup của 12 switch |
| T09 HN-ACC01/02 | Mỗi switch có 22 statement security trong projection khớp file startup mới trên main |
| Trạng thái sau chuẩn bị | Bản gốc và bản mới đóng; chưa boot hoặc kiểm thử runtime bản mới |

SHA-256 của **archive mới**:

```text
675d991baab6ddb42f9e535955097f41c136d188b1800ca906a89d491578c4df
```

[Manifest bản mới](../tests/evidence/host/T14-t14-post-t09-20261219T130234Z.json) ghi thời gian UTC, revision, checksum, 12 cặp startup hash, kết quả T09 projection và hash image cần cung cấp riêng. Projection chỉ so cấu hình saved của snooping/DAI/ARP ACL/port-security; không phải test packet hoặc remote SSH.

**Có sáu ACC thay đổi so với snapshot 16:27:** HQ-ACC01/02, HN-ACC01/02, DN-ACC01/02. Cả sáu khác về statement cấu hình thực, không chỉ comment/header. Các thay đổi thuộc snooping/port-security; ACC02 HQ/DN còn có ARP inspection. Sáu DIST không đổi sau khi bỏ comment/header. Nhóm cần đối chiếu và kiểm tra phần thay đổi trên cả sáu ACC, hoặc ghi rõ phạm vi chưa được nghiệm thu; không kế thừa PASS 12/12 cũ cho cấu hình mới.

[Kết quả LAN HQ của N2](../tests/evidence/lan/T14_restore_HQ_LAN_2026-12-19.md) thuộc N2-T14-restore-20261219, chưa có T09 mở rộng. Cần kiểm tra riêng bản 20:02.

## 3. Truy cập backup và hoàn tất T14

GNS3 **2.2.61**, remote **`100.119.42.5:80`**, qua Tailscale. Archive, startup-config, native NVRAM và disk overlays giữ riêng trong `lab/runtime/`; không đưa secret, image hoặc archive lên Git. Link tải archive/startup ZIP trong manifest dùng API có đăng nhập, đã xác minh payload khớp checksum từ host. Credential chia sẻ riêng.

Ví dụ tải **bản mới**, nhập password khi curl hỏi:

```bash
curl --fail --user GNS3_USERNAME --output N2-dev-post-T09-private.gns3project \
  'http://100.119.42.5:80/v2/projects/f6f3a0ac-9ec1-4555-8372-2c86280f5703/files/t14-artifacts/N2-dev-post-T12-private.gns3project'
```

- **Người 4:** đã đóng gói/đối chiếu hai snapshot. Khi mở phiên phải kiểm tra đúng UUID đích và tài nguyên, chỉ chạy một bản N2, từng site theo lượt. Wrapper HQ cũ vẫn trỏ snapshot cũ, không dùng để mở bản T09 này.
- **Người 2:** kiểm tra T09 sau restore trên các ACC đã thay đổi, gồm snooping, DAI đúng VLAN, trust ports, port-security và positive/negative traffic. HN chỉ bật DAI 10/20, snooping 9 VLAN user. PC20 có saved IP `10.20.8.4/23`, gateway `10.20.8.1`; script VPCS nguồn/restore khớp hash. Kiểm tra **MAC thực sau boot** trước khi kết luận ARP ACL `TVI-STATIC` hoạt động; MAC VPCS có thể thay đổi. Không tự whitelist cả dải `.4–.10`.
- **Người 5:** kiểm tra SSH/Netmiko và đối chiếu cấu hình mới trên các ACC thay đổi; PLAN_ONLY 0 lệnh chỉ chứng minh baseline/VLAN, không chứng minh DAI. Ghi project mới và run ID riêng.
- **Owners + Người 5:** cập nhật T14 sau khi nhận kết quả thật và chốt phạm vi lab cuối. Các phần N4/HA/WAN/DC chưa triển khai hoặc chưa nghiệm thu vẫn ghi giới hạn riêng; không chuyển các test đó sang PASS từ kết quả recovery.

**T14 bản lab mới vẫn BLOCKED bởi các lượt kiểm tra phần thay đổi và owner sign-off.** Biên bản này đóng phần evidence export/import và startup-config mà Người 4 còn thiếu; không tạo kết quả thử thay các thành viên.
